-- =============================================================================
-- VaaniRx GxP Database Migrations
-- PostgreSQL DDL — 21 CFR Part 11 / ALCOA+ Compliant
-- Run once against a fresh vaanirx_gxp database.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- 0. Extensions & sequences
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- gen_salt(), crypt()

-- Sequential ID generators for Tier-2 append-only tables
CREATE SEQUENCE IF NOT EXISTS seq_stock_movement  START 10001 INCREMENT 1 NO CYCLE;
CREATE SEQUENCE IF NOT EXISTS seq_audit_log        START  9001 INCREMENT 1 NO CYCLE;
CREATE SEQUENCE IF NOT EXISTS seq_admin_audit_log  START  1001 INCREMENT 1 NO CYCLE;
CREATE SEQUENCE IF NOT EXISTS seq_deviation        START   101 INCREMENT 1 NO CYCLE;
CREATE SEQUENCE IF NOT EXISTS seq_pv_case          START   101 INCREMENT 1 NO CYCLE;

-- ---------------------------------------------------------------------------
-- 1. Enums
-- ---------------------------------------------------------------------------
DO $$ BEGIN
    CREATE TYPE movement_type_enum AS ENUM ('HOLD','QA_RELEASE','DISPATCH','ADJUSTMENT');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE admin_action_enum AS ENUM (
        'USER_CREATE','PIN_RESET','ACCOUNT_LOCKOUT',
        'LOCATION_UPDATE','BATCH_CLOSE','ROLE_CHANGE'
    );
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE ticket_status_enum AS ENUM ('OPEN','UNDER_REVIEW','CLOSED');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE role_enum AS ENUM (
        'field_operator','medical_rep','qa_lead','safety_officer','admin'
    );
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ---------------------------------------------------------------------------
-- 2. Tier-1: Master & Operational tables (mutable via controlled workflows)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS system_config (
    config_key           VARCHAR(100) PRIMARY KEY,
    batch_prefix         VARCHAR(10)  NOT NULL DEFAULT 'B-',
    expiry_warning_days  INTEGER      NOT NULL DEFAULT 30
                            CONSTRAINT ck_expiry_warning_positive CHECK (expiry_warning_days > 0),
    allowed_units        TEXT[]       NOT NULL DEFAULT '{}',
    batch_creator_roles  TEXT[]       NOT NULL DEFAULT '{}',
    updated_at           TIMESTAMPTZ,
    updated_by           VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS role_prefixes (
    role_name        VARCHAR(50)  PRIMARY KEY,
    id_prefix        VARCHAR(10)  NOT NULL UNIQUE
                        CONSTRAINT ck_prefix_has_dash CHECK (id_prefix LIKE '%-%'),
    workspace_route  VARCHAR(200) NOT NULL
);

CREATE TABLE IF NOT EXISTS cities (
    city_code  VARCHAR(10)  PRIMARY KEY,
    city_name  VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS locations (
    location_id  VARCHAR(50)  PRIMARY KEY
                    CONSTRAINT ck_location_id_prefix CHECK (location_id LIKE 'LOC-%'),
    city_code    VARCHAR(10)  NOT NULL REFERENCES cities(city_code),
    display_name VARCHAR(200) NOT NULL,
    min_temp     NUMERIC(5,2) NOT NULL,
    max_temp     NUMERIC(5,2) NOT NULL,
    is_active    BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_temp_range_valid CHECK (min_temp < max_temp)
);
CREATE INDEX IF NOT EXISTS ix_locations_city_active ON locations(city_code, is_active);

CREATE TABLE IF NOT EXISTS products (
    product_id           VARCHAR(50)  PRIMARY KEY
                            CONSTRAINT ck_product_id_prefix CHECK (product_id LIKE 'PROD-%'),
    name                 VARCHAR(200) NOT NULL,
    default_min_temp     NUMERIC(5,2) NOT NULL,
    default_max_temp     NUMERIC(5,2) NOT NULL,
    unit                 VARCHAR(20)  NOT NULL,
    low_stock_threshold  INTEGER      NOT NULL DEFAULT 50
                            CONSTRAINT ck_low_stock_nonneg CHECK (low_stock_threshold >= 0),
    CONSTRAINT ck_product_temp_range CHECK (default_min_temp < default_max_temp)
);

CREATE TABLE IF NOT EXISTS users (
    user_id               VARCHAR(50)  PRIMARY KEY,
    full_name             VARCHAR(200) NOT NULL,
    role                  role_enum    NOT NULL,
    assigned_location_ids TEXT[]       NOT NULL DEFAULT '{}',
    preferred_language    VARCHAR(50)  NOT NULL DEFAULT 'English',
    -- PIN stored as PBKDF2-SHA256: 260 000 iterations, 32-byte random salt
    pin_salt              CHAR(64)     NOT NULL
                            CONSTRAINT ck_pin_salt_length CHECK (length(pin_salt) = 64),
    pin_hash              VARCHAR(128) NOT NULL
                            CONSTRAINT ck_pin_hash_length CHECK (length(pin_hash) >= 64),
    is_active             BOOLEAN      NOT NULL DEFAULT TRUE,
    failed_attempts       INTEGER      NOT NULL DEFAULT 0
                            CONSTRAINT ck_failed_attempts_nonneg CHECK (failed_attempts >= 0),
    lockout_until         TIMESTAMPTZ,
    created_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_users_role_active ON users(role, is_active);

-- Forward-reference: system_config.updated_by now that users table exists
ALTER TABLE system_config
    ADD CONSTRAINT fk_system_config_updated_by
    FOREIGN KEY (updated_by) REFERENCES users(user_id)
    ON DELETE SET NULL
    NOT VALID;  -- skip existing rows

CREATE TABLE IF NOT EXISTS inventory_batches (
    batch_id                    VARCHAR(30)  PRIMARY KEY
                                    CONSTRAINT ck_batch_id_prefix CHECK (batch_id LIKE 'B-%'),
    product_id                  VARCHAR(50)  NOT NULL REFERENCES products(product_id),
    location_id                 VARCHAR(50)  NOT NULL REFERENCES locations(location_id),
    mfg_date                    DATE         NOT NULL,
    expiry_date                 DATE         NOT NULL,
    req_min_temp                NUMERIC(5,2) NOT NULL,
    req_max_temp                NUMERIC(5,2) NOT NULL,
    total_qty                   INTEGER      NOT NULL
                                    CONSTRAINT ck_total_qty_positive CHECK (total_qty > 0),
    on_hold_qty                 INTEGER      NOT NULL DEFAULT 0
                                    CONSTRAINT ck_on_hold_nonneg CHECK (on_hold_qty >= 0),
    reserved_qty                INTEGER      NOT NULL DEFAULT 0
                                    CONSTRAINT ck_reserved_nonneg CHECK (reserved_qty >= 0),
    dispatched_qty              INTEGER      NOT NULL DEFAULT 0
                                    CONSTRAINT ck_dispatched_nonneg CHECK (dispatched_qty >= 0),
    excursion_exposure_minutes  INTEGER      NOT NULL DEFAULT 0
                                    CONSTRAINT ck_excursion_nonneg CHECK (excursion_exposure_minutes >= 0),
    has_movements               BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at                  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ,
    CONSTRAINT ck_batch_dates_valid   CHECK (mfg_date < expiry_date),
    CONSTRAINT ck_batch_temp_range    CHECK (req_min_temp < req_max_temp),
    CONSTRAINT ck_qty_sum_within_total
        CHECK (on_hold_qty + reserved_qty + dispatched_qty <= total_qty)
);
CREATE INDEX IF NOT EXISTS ix_inventory_product_location ON inventory_batches(product_id, location_id);
CREATE INDEX IF NOT EXISTS ix_inventory_expiry ON inventory_batches(expiry_date);

-- ---------------------------------------------------------------------------
-- 3. Tier-2: GxP & Audit tables (APPEND-ONLY — immutability enforced below)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS stock_movements (
    movement_id          VARCHAR(20)         PRIMARY KEY
                            CONSTRAINT ck_movement_id_prefix CHECK (movement_id LIKE 'MOV-%'),
    batch_id             VARCHAR(30)         NOT NULL REFERENCES inventory_batches(batch_id),
    movement_type        movement_type_enum  NOT NULL,
    qty_changed          INTEGER             NOT NULL
                            CONSTRAINT ck_qty_changed_nonzero CHECK (qty_changed != 0),
    before_qty_snapshot  JSONB               NOT NULL,
    after_qty_snapshot   JSONB               NOT NULL,
    mandatory_reason     TEXT                NOT NULL
                            CONSTRAINT ck_reason_min_length CHECK (length(mandatory_reason) > 10),
    performer_id         VARCHAR(50)         NOT NULL REFERENCES users(user_id),
    created_at           TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_movements_batch_created ON stock_movements(batch_id, created_at);
CREATE INDEX IF NOT EXISTS ix_movements_performer     ON stock_movements(performer_id);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id             VARCHAR(20)  PRIMARY KEY
                            CONSTRAINT ck_audit_id_prefix CHECK (audit_id LIKE 'AUD-%'),
    operator_id          VARCHAR(50)  NOT NULL REFERENCES users(user_id),
    action_reference_id  VARCHAR(100) NOT NULL,
    signature_meaning    VARCHAR(500) NOT NULL
                            CONSTRAINT ck_sig_meaning_nonempty CHECK (length(signature_meaning) > 5),
    step_up_pin_verified BOOLEAN      NOT NULL,
    created_at           TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_audit_operator_created ON audit_log(operator_id, created_at);
CREATE INDEX IF NOT EXISTS ix_audit_reference        ON audit_log(action_reference_id);

CREATE TABLE IF NOT EXISTS admin_audit_log (
    admin_log_id    VARCHAR(20)        PRIMARY KEY
                        CONSTRAINT ck_admin_log_id_prefix CHECK (admin_log_id LIKE 'ADM-LOG-%'),
    admin_id        VARCHAR(50)        NOT NULL REFERENCES users(user_id),
    action_type     admin_action_enum  NOT NULL,
    target_id       VARCHAR(100)       NOT NULL,
    change_summary  JSONB              NOT NULL,
    created_at      TIMESTAMPTZ        NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_admin_log_admin_created ON admin_audit_log(admin_id, created_at);
CREATE INDEX IF NOT EXISTS ix_admin_log_target        ON admin_audit_log(target_id);

CREATE TABLE IF NOT EXISTS deviations_qms (
    deviation_id      VARCHAR(30)        PRIMARY KEY
                        CONSTRAINT ck_deviation_id_prefix CHECK (deviation_id LIKE 'DEV-%'),
    batch_id          VARCHAR(30)        NOT NULL REFERENCES inventory_batches(batch_id),
    location_id       VARCHAR(50)        NOT NULL REFERENCES locations(location_id),
    excursion_details JSONB              NOT NULL,
    status            ticket_status_enum NOT NULL DEFAULT 'OPEN',
    created_at        TIMESTAMPTZ        NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_deviations_batch   ON deviations_qms(batch_id);
CREATE INDEX IF NOT EXISTS ix_deviations_status  ON deviations_qms(status);
CREATE INDEX IF NOT EXISTS ix_deviations_created ON deviations_qms(created_at);

CREATE TABLE IF NOT EXISTS pv_cases (
    pv_id                 VARCHAR(30)        PRIMARY KEY
                            CONSTRAINT ck_pv_id_prefix CHECK (pv_id LIKE 'PV-%'),
    product_id            VARCHAR(50)        NOT NULL REFERENCES products(product_id),
    adverse_event_summary TEXT               NOT NULL
                            CONSTRAINT ck_pv_summary_nonempty CHECK (length(adverse_event_summary) > 10),
    reporter_id           VARCHAR(50)        NOT NULL REFERENCES users(user_id),
    status                ticket_status_enum NOT NULL DEFAULT 'OPEN',
    created_at            TIMESTAMPTZ        NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_pv_product_created ON pv_cases(product_id, created_at);
CREATE INDEX IF NOT EXISTS ix_pv_status          ON pv_cases(status);

-- ---------------------------------------------------------------------------
-- 4. IMMUTABILITY ENFORCEMENT — PostgreSQL triggers on all Tier-2 tables
--    Both UPDATE and DELETE raise a hard error referencing the CFR regulation.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION gxp_block_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION
        'GxP VIOLATION [21 CFR Part 11 §11.10(e)]: % on table "%" is prohibited. '
        'All Tier-2 records are append-only. Contact Compliance Officer to investigate.',
        TG_OP, TG_TABLE_NAME
    USING ERRCODE = 'restrict_violation',
          HINT    = 'Tier-2 tables: stock_movements, audit_log, admin_audit_log, deviations_qms, pv_cases';
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Apply to every Tier-2 table
DO $triggers$ DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'stock_movements',
        'audit_log',
        'admin_audit_log',
        'deviations_qms',
        'pv_cases'
    ] LOOP
        EXECUTE format(
            'DROP TRIGGER IF EXISTS trg_immutable_%1$s ON %1$s; '
            'CREATE TRIGGER trg_immutable_%1$s '
            'BEFORE UPDATE OR DELETE ON %1$s '
            'FOR EACH ROW EXECUTE FUNCTION gxp_block_mutation();',
            t
        );
    END LOOP;
END $triggers$;

-- ---------------------------------------------------------------------------
-- 5. QUANTITY INTEGRITY — Trigger: auto-recompute available_qty guard
--    Prevents negative available stock via a BEFORE INSERT/UPDATE trigger.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION gxp_check_available_qty()
RETURNS TRIGGER AS $$
DECLARE
    avail INTEGER;
BEGIN
    avail := NEW.total_qty
             - NEW.on_hold_qty
             - NEW.reserved_qty
             - NEW.dispatched_qty;

    IF avail < 0 THEN
        RAISE EXCEPTION
            'QUANTITY INTEGRITY VIOLATION: available_qty would be % for batch %. '
            'total=%, on_hold=%, reserved=%, dispatched=%.',
            avail, NEW.batch_id,
            NEW.total_qty, NEW.on_hold_qty, NEW.reserved_qty, NEW.dispatched_qty
        USING ERRCODE = 'check_violation';
    END IF;

    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_qty_integrity ON inventory_batches;
CREATE TRIGGER trg_qty_integrity
BEFORE INSERT OR UPDATE ON inventory_batches
FOR EACH ROW EXECUTE FUNCTION gxp_check_available_qty();

-- ---------------------------------------------------------------------------
-- 6. BATCH LOCK — Block core edits after first stock movement
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION gxp_block_locked_batch_edit()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.has_movements = TRUE
       AND (
           NEW.total_qty     IS DISTINCT FROM OLD.total_qty     OR
           NEW.product_id    IS DISTINCT FROM OLD.product_id    OR
           NEW.location_id   IS DISTINCT FROM OLD.location_id   OR
           NEW.mfg_date      IS DISTINCT FROM OLD.mfg_date      OR
           NEW.expiry_date   IS DISTINCT FROM OLD.expiry_date
       )
    THEN
        RAISE EXCEPTION
            'BATCH LOCK VIOLATION: Core fields of batch "%" cannot be changed after '
            'stock movements have been recorded. Create a new batch or raise a deviation.',
            OLD.batch_id
        USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_batch_lock ON inventory_batches;
CREATE TRIGGER trg_batch_lock
BEFORE UPDATE ON inventory_batches
FOR EACH ROW EXECUTE FUNCTION gxp_block_locked_batch_edit();

-- ---------------------------------------------------------------------------
-- 7. Seed data — master tables
-- ---------------------------------------------------------------------------

INSERT INTO role_prefixes (role_name, id_prefix, workspace_route) VALUES
    ('field_operator', 'OP-',  '/workspace/operator'),
    ('qa_lead',        'QA-',  '/workspace/qa'),
    ('medical_rep',    'MR-',  '/workspace/mr'),
    ('admin',          'ADM-', '/workspace/admin'),
    ('safety_officer', 'SO-',  '/workspace/safety')
ON CONFLICT DO NOTHING;

INSERT INTO cities (city_code, city_name) VALUES
    ('HYD', 'Hyderabad'),
    ('LKO', 'Lucknow'),
    ('MAA', 'Chennai'),
    ('MDU', 'Madurai'),
    ('BOM', 'Mumbai'),
    ('DEL', 'Delhi'),
    ('BLR', 'Bangalore')
ON CONFLICT DO NOTHING;

INSERT INTO system_config (config_key, batch_prefix, expiry_warning_days, allowed_units, batch_creator_roles) VALUES
    ('DEFAULT', 'B-', 30,
     ARRAY['units','vials','pens','syringes','tablets','ml'],
     ARRAY['qa_lead','admin'])
ON CONFLICT DO NOTHING;
