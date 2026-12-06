from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
import os

OUT = os.path.dirname(os.path.abspath(__file__))

# ── Colour palette ─────────────────────────────────────────────────────────────
BRAND_DARK   = colors.HexColor("#0f172a")   # slate-900
BRAND_MID    = colors.HexColor("#1e293b")   # slate-800
BRAND_ACCENT = colors.HexColor("#06b6d4")   # cyan-500
BRAND_GREEN  = colors.HexColor("#10b981")   # emerald-500
BRAND_VIOLET = colors.HexColor("#8b5cf6")   # violet-500
BRAND_AMBER  = colors.HexColor("#f59e0b")   # amber-500
TEXT_MAIN    = colors.HexColor("#e2e8f0")   # slate-200
TEXT_MUTED   = colors.HexColor("#94a3b8")   # slate-400
WHITE        = colors.white
LIGHT_ROW    = colors.HexColor("#f8fafc")
ALT_ROW      = colors.HexColor("#f1f5f9")

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm


def build_styles():
    base = getSampleStyleSheet()

    def s(name, **kw):
        return ParagraphStyle(name, **kw)

    return {
        "cover_title": s("cover_title",
            fontName="Helvetica-Bold", fontSize=28, textColor=WHITE,
            leading=36, alignment=TA_CENTER, spaceAfter=4),
        "cover_sub": s("cover_sub",
            fontName="Helvetica", fontSize=13, textColor=BRAND_ACCENT,
            alignment=TA_CENTER, spaceAfter=2),
        "cover_meta": s("cover_meta",
            fontName="Helvetica", fontSize=10, textColor=TEXT_MUTED,
            alignment=TA_CENTER, spaceAfter=2),
        "h1": s("h1",
            fontName="Helvetica-Bold", fontSize=15, textColor=BRAND_ACCENT,
            spaceBefore=10, spaceAfter=4, leading=20),
        "h2": s("h2",
            fontName="Helvetica-Bold", fontSize=11, textColor=BRAND_DARK,
            spaceBefore=8, spaceAfter=3, leading=15),
        "h3": s("h3",
            fontName="Helvetica-Bold", fontSize=10, textColor=BRAND_MID,
            spaceBefore=6, spaceAfter=2, leading=13),
        "body": s("body",
            fontName="Helvetica", fontSize=9.5, textColor=colors.HexColor("#1e293b"),
            leading=14, spaceAfter=3),
        "body_muted": s("body_muted",
            fontName="Helvetica", fontSize=9, textColor=TEXT_MUTED,
            leading=13, spaceAfter=2),
        "bullet": s("bullet",
            fontName="Helvetica", fontSize=9.5, textColor=colors.HexColor("#1e293b"),
            leading=14, spaceAfter=2, leftIndent=12, bulletIndent=0),
        "bullet2": s("bullet2",
            fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#334155"),
            leading=13, spaceAfter=1, leftIndent=24, bulletIndent=12),
        "code": s("code",
            fontName="Courier", fontSize=9, textColor=BRAND_ACCENT,
            backColor=BRAND_DARK, leading=13, spaceAfter=2,
            leftIndent=8, rightIndent=8),
        "warn_box": s("warn_box",
            fontName="Helvetica-BoldOblique", fontSize=9.5,
            textColor=colors.HexColor("#92400e"),
            backColor=colors.HexColor("#fffbeb"),
            leading=13, spaceAfter=4, leftIndent=8),
        "footer": s("footer",
            fontName="Helvetica", fontSize=8, textColor=TEXT_MUTED,
            alignment=TA_CENTER),
        "th": s("th",
            fontName="Helvetica-Bold", fontSize=9, textColor=WHITE,
            leading=12, alignment=TA_CENTER),
        "td": s("td",
            fontName="Helvetica", fontSize=9, textColor=BRAND_DARK,
            leading=12),
        "td_mono": s("td_mono",
            fontName="Courier", fontSize=8.5, textColor=BRAND_DARK,
            leading=12),
        "step_num": s("step_num",
            fontName="Helvetica-Bold", fontSize=10, textColor=BRAND_ACCENT,
            leading=13),
    }


def table(data, col_widths, header_color=BRAND_DARK, accent=BRAND_ACCENT, st=None):
    if st is None:
        st = build_styles()
    rows = []
    for i, row in enumerate(data):
        rows.append([Paragraph(str(c), st["th"] if i == 0 else st["td"]) for c in row])

    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0),  header_color),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [LIGHT_ROW, ALT_ROW]),
        ("GRID",         (0, 0), (-1, -1),  0.4, colors.HexColor("#cbd5e1")),
        ("LINEBELOW",    (0, 0), (-1, 0),   1.2, accent),
        ("TOPPADDING",   (0, 0), (-1, -1),  5),
        ("BOTTOMPADDING",(0, 0), (-1, -1),  5),
        ("LEFTPADDING",  (0, 0), (-1, -1),  7),
        ("RIGHTPADDING", (0, 0), (-1, -1),  7),
        ("VALIGN",       (0, 0), (-1, -1),  "MIDDLE"),
    ]))
    return tbl


def cover_banner(title, doc_no, version, date, accent=BRAND_ACCENT):
    st = build_styles()
    banner_data = [[
        Paragraph(title, st["cover_title"]),
    ]]
    banner = Table(banner_data, colWidths=[PAGE_W - 2 * MARGIN])
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), BRAND_DARK),
        ("TOPPADDING",    (0, 0), (-1, -1), 18),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 18),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("LINEBELOW",     (0, 0), (-1, -1), 3, accent),
    ]))
    meta = Table([[
        Paragraph(f"<b>{doc_no}</b>", st["cover_sub"]),
        Paragraph(f"Version {version}", st["cover_meta"]),
        Paragraph(f"Effective: {date}", st["cover_meta"]),
    ]], colWidths=[(PAGE_W - 2 * MARGIN) / 3] * 3)
    meta.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), BRAND_MID),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
    ]))
    return [banner, meta]


def section_header(text, accent=BRAND_ACCENT):
    st = build_styles()
    items = [
        HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceAfter=0),
        Paragraph(text, st["h1"]),
        HRFlowable(width=40 * mm, thickness=2, color=accent, spaceAfter=6),
    ]
    return items


def step_block(num, title, body_lines, st):
    num_cell = Paragraph(f"<b>{num}</b>", ParagraphStyle(
        "sn", fontName="Helvetica-Bold", fontSize=12, textColor=WHITE, alignment=TA_CENTER))
    title_cell = Paragraph(f"<b>{title}</b>", ParagraphStyle(
        "st", fontName="Helvetica-Bold", fontSize=10, textColor=BRAND_DARK, leading=14))
    body_paras = [Paragraph(f"• {l}", st["bullet"]) for l in body_lines]

    num_tbl = Table([[num_cell]], colWidths=[8 * mm])
    num_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), BRAND_ACCENT),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))

    content = [title_cell] + body_paras
    row = Table([[num_tbl, content]], colWidths=[10 * mm, PAGE_W - 2 * MARGIN - 10 * mm])
    row.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING",    (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 1), (-1, -1), 8),
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("BOX",           (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
        ("LINEAFTER",     (0, 0), (0, -1),  2,   BRAND_ACCENT),
    ]))
    return row


def warning_box(text, st, color=colors.HexColor("#dc2626"), bg=colors.HexColor("#fef2f2")):
    data = [[Paragraph(f"⚠  {text}", ParagraphStyle(
        "wb", fontName="Helvetica-BoldOblique", fontSize=9.5,
        textColor=color, leading=13))]]
    tbl = Table(data, colWidths=[PAGE_W - 2 * MARGIN])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("BOX",           (0, 0), (-1, -1), 1, color),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
    ]))
    return tbl


def info_box(text, st, color=BRAND_ACCENT, bg=colors.HexColor("#ecfeff")):
    data = [[Paragraph(f"ℹ  {text}", ParagraphStyle(
        "ib", fontName="Helvetica", fontSize=9.5, textColor=color, leading=13))]]
    tbl = Table(data, colWidths=[PAGE_W - 2 * MARGIN])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("BOX",           (0, 0), (-1, -1), 1, color),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
    ]))
    return tbl


def on_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(BRAND_DARK)
    canvas.rect(0, 0, w, 10 * mm, fill=1, stroke=0)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(TEXT_MUTED)
    canvas.drawString(MARGIN, 4 * mm, "VaaniRx — GxP Voice Intelligence Platform")
    canvas.drawRightString(w - MARGIN, 4 * mm, f"Page {doc.page}  |  CONFIDENTIAL — Internal Use Only")
    canvas.restoreState()


# ══════════════════════════════════════════════════════════════════════════════
# SOP-001  Voice-Activated GxP Stock Actions
# ══════════════════════════════════════════════════════════════════════════════
def build_sop001():
    st = build_styles()
    path = os.path.join(OUT, "VRX-SOP-001_Voice_GxP_Actions.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=16 * mm)
    story = []

    story += cover_banner(
        "VRX-SOP-001\nVoice-Activated GxP Stock Actions",
        "VRX-SOP-001", "1.0", "2026-12-05", BRAND_ACCENT)
    story.append(Spacer(1, 8 * mm))

    # Purpose
    story += section_header("1. Purpose")
    story.append(Paragraph(
        "This SOP describes how to use VaaniRx's real-time voice interface to perform "
        "GxP-regulated stock actions — Hold, Dispatch, Reserve, Release Hold, and Return "
        "Dispatch — using natural speech in any language, without touching a keyboard.",
        st["body"]))
    story.append(Spacer(1, 2 * mm))

    # Scope
    story += section_header("2. Scope &amp; Why This Exists")
    story.append(Paragraph(
        "Cold room environments require gloves, masks, and constant physical handling of "
        "stock. Keyboard input is slow and error-prone. VaaniRx allows operators to speak "
        "actions in any language and have them recorded with a full, immutable audit trail — "
        "the same as a supervisor verbally instructing a team member, but with cryptographic "
        "Voice PIN confirmation and automatic Firestore logging.",
        st["body"]))
    story.append(Spacer(1, 2 * mm))

    # Roles
    story += section_header("3. Roles &amp; Permissions")
    story.append(table([
        ["Role", "Display Name", "What They Can Do"],
        ["field_operator", "Cold Room Associate",
         "Initiate Hold, Dispatch, Reserve, Return Dispatch via voice or form"],
        ["qa_lead", "QA Shift Supervisor",
         "All of the above + Approve / Reject pending requests"],
        ["admin", "System Admin",
         "All of the above — no QA approval gate required"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.22, 0.28, 0.50]], st=st))
    story.append(Spacer(1, 4 * mm))

    # Procedure
    story += section_header("4. Step-by-Step Procedure")

    story.append(step_block("1", "Log In to VaaniRx", [
        "Open VaaniRx on your terminal or tablet.",
        "Enter your User ID and Login PIN on the login screen.",
        "You will land on the Live Session tab automatically.",
    ], st))
    story.append(Spacer(1, 3 * mm))

    story.append(step_block("2", "Start a Voice Session", [
        "Press the microphone button (the voice orb) on the Live Session tab.",
        "Wait for the orb to show it is listening — an animated ring appears.",
        "Speak clearly toward the microphone.",
        "VaaniRx responds in the same language you use (English, Hindi, Telugu, etc.).",
    ], st))
    story.append(Spacer(1, 3 * mm))

    story.append(step_block("3", "State Your Stock Action", [
        "Speak naturally — examples below:",
        '"Put 100 units of batch B-2345 on hold"  →  HOLD_REQUEST',
        '"Dispatch 60 units of B-3824 to Chennai"  →  DISPATCH to LOC-MAA-FZ1',
        '"Reserve 20 units from B-1001"  →  RESERVE',
        '"Release hold on B-2345, 50 units"  →  RELEASE_HOLD',
        '"Return 3 dispatched units of B-2138 back to stock"  →  RETURN_DISPATCH',
    ], st))
    story.append(Spacer(1, 3 * mm))

    story.append(step_block("4", "Confirm with Voice PIN", [
        'VaaniRx reads back the action: e.g. "I will dispatch 60 units... Please say your 4-digit Voice PIN to confirm."',
        "Say your 4-digit Voice PIN aloud.",
        "VaaniRx verifies the PIN. If correct, the action is submitted.",
        'If the PIN is wrong, it will only say: "PIN verification failed. Please try again."',
    ], st))
    story.append(Spacer(1, 3 * mm))

    story.append(warning_box(
        "CRITICAL: VaaniRx will NEVER repeat, confirm, or reveal your PIN digits aloud. "
        "Never share your Voice PIN with anyone.", st))
    story.append(Spacer(1, 3 * mm))

    story.append(step_block("5", "Wait for QA Approval (if required)", [
        "Admin role → action executes immediately.",
        "QA lead role → action executes immediately.",
        "Field operator role → action is submitted as PENDING and must be approved "
        "by a QA Shift Supervisor before stock quantities are updated.",
    ], st))
    story.append(Spacer(1, 3 * mm))

    story.append(step_block("6", "End the Session", [
        "Press the microphone button again to stop.",
        "VaaniRx automatically generates a Shift Summary (visible in the Shift Summary tab).",
        "Log out if you are handing over to the next shift.",
    ], st))
    story.append(Spacer(1, 4 * mm))

    # Voice command reference table
    story += section_header("5. Voice Command Quick Reference")
    story.append(table([
        ["Movement Type", "Example Voice Command", "Result"],
        ["HOLD_REQUEST",    "Put 100 units of B-2345 on hold",               "Moves qty to On Hold"],
        ["DISPATCH",        "Dispatch 60 units of B-3824 to Mumbai",          "Moves qty to Dispatched"],
        ["RESERVE",         "Reserve 20 units from B-1001",                   "Moves qty to Reserved"],
        ["RELEASE_HOLD",    "Release hold on B-2345, 50 units",               "Returns qty to Available"],
        ["RETURN_DISPATCH", "Return 3 dispatched units of B-2138 to stock",   "Returns qty to Available"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.22, 0.45, 0.33]], st=st))
    story.append(Spacer(1, 4 * mm))

    # City → Location mapping
    story += section_header("6. City to Location Mapping (Dispatch)")
    story.append(table([
        ["City Name (Say This)", "Location ID Used"],
        ["Mumbai",   "LOC-BOM-FZ1"],
        ["Delhi",    "LOC-DEL-FZ1"],
        ["Chennai",  "LOC-MAA-FZ1"],
        ["Bangalore","LOC-BLR-FZ1"],
        ["Hyderabad","LOC-HYD-FZ1"],
        ["Kolkata",  "LOC-CCU-FZ1"],
        ["Pune",     "LOC-PNQ-FZ1"],
        ["Ahmedabad","LOC-AMD-FZ1"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.5, 0.5]], st=st))
    story.append(Spacer(1, 4 * mm))

    story.append(info_box(
        "All GxP actions are permanently logged in the audit trail and cannot be edited or deleted. "
        "If you make an error, notify your QA Supervisor immediately.", st))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"  Generated: {path}")
    return path


# ══════════════════════════════════════════════════════════════════════════════
# SOP-002  Inventory Stock Movement Workflow
# ══════════════════════════════════════════════════════════════════════════════
def build_sop002():
    st = build_styles()
    path = os.path.join(OUT, "VRX-SOP-002_Stock_Movement_Workflow.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=16 * mm)
    story = []

    story += cover_banner(
        "VRX-SOP-002\nInventory Stock Movement Workflow",
        "VRX-SOP-002", "1.0", "2026-12-05", BRAND_GREEN)
    story.append(Spacer(1, 8 * mm))

    story += section_header("1. Purpose")
    story.append(Paragraph(
        "This SOP describes the end-to-end lifecycle of a stock movement request in VaaniRx — "
        "from initiation by an operator, through QA review, to final execution, quantity update, "
        "and notification. It covers both voice-initiated and form-based requests.",
        st["body"]))

    story += section_header("2. Scope &amp; Why This Exists")
    story.append(Paragraph(
        "GxP regulations require that every movement of pharmaceutical stock be reviewed by a "
        "qualified person before it affects inventory records. VaaniRx enforces this two-person "
        "rule automatically — operators request, QA approves, the system executes atomically and "
        "records an immutable audit entry. No single person can both request and approve the same movement.",
        st["body"]))

    story += section_header("3. Roles")
    story.append(table([
        ["Role", "Responsibility in This Workflow"],
        ["Field Operator",       "Initiates the request via voice (SOP-001) or the Inventory tab form"],
        ["QA Shift Supervisor",  "Reviews and approves or rejects via the Approvals tab"],
        ["System Admin",         "Can execute movements directly — no QA approval gate"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.3, 0.7]], header_color=BRAND_GREEN, accent=BRAND_GREEN, st=st))
    story.append(Spacer(1, 4 * mm))

    story += section_header("4. Stage-by-Stage Procedure")

    # Stage 1
    story.append(Paragraph("<b>Stage 1 — Operator Initiates a Request</b>", st["h2"]))
    story.append(Paragraph("<b>Via Voice (preferred):</b>", st["body"]))
    story.append(Paragraph("Follow SOP-001. The request is submitted after Voice PIN confirmation.", st["bullet"]))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph("<b>Via Inventory Tab (manual form):</b>", st["body"]))
    for i, line in enumerate([
        "Go to the Inventory tab.",
        "Select the batch from the batch list.",
        "Click Request Movement.",
        "Choose movement type: Hold / Dispatch / Reserve / Release Hold / Return Dispatch.",
        "Enter quantity and reason.",
        "For Dispatch, also enter the destination location (city or location ID).",
        "Click Submit Request.",
    ], 1):
        story.append(Paragraph(f"{i}. {line}", st["bullet"]))
    story.append(info_box("The request is now in PENDING status. Stock quantities are NOT changed yet.", st, BRAND_GREEN, colors.HexColor("#f0fdf4")))
    story.append(Spacer(1, 4 * mm))

    # Stage 2
    story.append(Paragraph("<b>Stage 2 — QA Supervisor Reviews</b>", st["h2"]))
    for i, line in enumerate([
        "The QA Supervisor sees the pending count badge on the Approvals tab.",
        "They open the Approvals tab to view all PENDING requests.",
        "For each request they verify: product name, batch ID, quantity, movement type, operator, reason.",
        "They click Approve or Reject (a rejection reason is required).",
    ], 1):
        story.append(Paragraph(f"{i}. {line}", st["bullet"]))
    story.append(Spacer(1, 4 * mm))

    # Stage 3
    story.append(Paragraph("<b>Stage 3 — System Executes and Records</b>", st["h2"]))
    story.append(Paragraph("On approval, VaaniRx performs the following atomically:", st["body"]))
    for line in [
        "Runs a Firestore transaction to update batch quantities — cannot be partially applied.",
        "Updates available_qty, qty_on_hold, qty_dispatched, qty_reserved as appropriate.",
        "Changes batch status (e.g. AVAILABLE → ON_HOLD, or DISPATCHED → RELEASED).",
        "Writes an immutable record to the stock_movements audit collection.",
        "Sends a Notification to all users (visible in Notifications tab).",
        "Credits destination batch quantity on DISPATCH movements.",
    ]:
        story.append(Paragraph(f"• {line}", st["bullet"]))
    story.append(Spacer(1, 4 * mm))

    # Stage 4
    story.append(Paragraph("<b>Stage 4 — View the Result</b>", st["h2"]))
    for line in [
        "Updated quantities are immediately visible in the Inventory tab.",
        "The movement appears in the Notifications tab with full detail.",
        "The audit record is permanently visible in the Governance tab (Admin only).",
    ]:
        story.append(Paragraph(f"• {line}", st["bullet"]))
    story.append(Spacer(1, 4 * mm))

    story += section_header("5. Quantity Rules Reference")
    story.append(table([
        ["Movement Type", "Deducts From", "Adds To", "QA Gate for Field Op?"],
        ["HOLD_REQUEST",    "available_qty", "qty_on_hold",    "Yes"],
        ["DISPATCH",        "available_qty", "qty_dispatched", "Yes"],
        ["RESERVE",         "available_qty", "qty_reserved",   "Yes"],
        ["RELEASE_HOLD",    "qty_on_hold",   "available_qty",  "Yes"],
        ["RETURN_DISPATCH", "qty_dispatched","available_qty",  "Yes"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.28, 0.24, 0.24, 0.24]],
        header_color=BRAND_GREEN, accent=BRAND_GREEN, st=st))
    story.append(Spacer(1, 4 * mm))

    story += section_header("6. What Cannot Happen (System-Enforced)")
    for line in [
        "You cannot dispatch more units than are currently available.",
        "You cannot release more units from hold than are recorded as on hold.",
        "You cannot return more dispatched units than are recorded as dispatched.",
        "Once approved, the stock_movements record cannot be edited, deleted, or reversed by any user.",
        "A field operator cannot approve their own movement request.",
    ]:
        story.append(Paragraph(f"• {line}", st["bullet"]))
    story.append(Spacer(1, 3 * mm))
    story.append(warning_box(
        "If a quantity mismatch is detected at approval time (race condition guard), the system will "
        "return a 409 error and the approval will not proceed. The QA Supervisor must re-verify stock "
        "levels and re-submit.", st))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"  Generated: {path}")
    return path


# ══════════════════════════════════════════════════════════════════════════════
# SOP-003  QA Approval and Deviation Management
# ══════════════════════════════════════════════════════════════════════════════
def build_sop003():
    st = build_styles()
    path = os.path.join(OUT, "VRX-SOP-003_QA_Approvals_Deviations.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=16 * mm)
    story = []

    story += cover_banner(
        "VRX-SOP-003\nQA Approval and Deviation Management",
        "VRX-SOP-003", "1.0", "2026-12-05", BRAND_VIOLET)
    story.append(Spacer(1, 8 * mm))

    story += section_header("1. Purpose")
    story.append(Paragraph(
        "This SOP describes the responsibilities of the QA Shift Supervisor role in VaaniRx — "
        "reviewing pending stock movements, managing GxP deviations, ensuring two-person rule "
        "compliance, and conducting end-of-shift handover.",
        st["body"]))

    story += section_header("2. Scope &amp; Why This Exists")
    story.append(Paragraph(
        "Under pharmaceutical GxP regulations (GDP, GMP), no single person should both request and "
        "approve a stock movement. VaaniRx enforces this by design — field operators can request but "
        "cannot approve their own movements. The QA Shift Supervisor provides the mandatory second-person "
        "check. The Approvals tab is accessible only to qa_lead and admin roles.",
        st["body"]))

    story += section_header("3. Tab Access by Role")
    story.append(table([
        ["Tab", "field_operator", "qa_lead", "admin"],
        ["Live Session",   "Yes", "Yes", "Yes"],
        ["Inventory",      "Yes", "Yes", "Yes"],
        ["Approvals",      "No",  "Yes", "Yes"],
        ["Notifications",  "Yes", "Yes", "Yes"],
        ["Knowledge",      "Yes", "Yes", "Yes"],
        ["Shift Summary",  "Yes", "Yes", "Yes"],
        ["Documents",      "Yes", "Yes", "Yes"],
        ["Governance",     "No",  "No",  "Yes"],
        ["Cloud Logs",     "No",  "No",  "Yes"],
        ["Cost &amp; ROI", "No",  "No",  "Yes"],
        ["Demo Script",    "No",  "No",  "Yes"],
        ["Enterprise",     "Yes", "Yes", "Yes"],
        ["Admin",          "No",  "No",  "Yes"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.40, 0.20, 0.20, 0.20]],
        header_color=BRAND_VIOLET, accent=BRAND_VIOLET, st=st))
    story.append(Spacer(1, 4 * mm))

    story += section_header("4. Reviewing Pending Movement Requests")
    for i, (title, detail) in enumerate([
        ("Open Approvals Tab",
         "Log in as qa_lead. The badge on the Approvals tab shows the count of pending items."),
        ("Check 1 — Quantity Sanity",
         "Is the requested quantity reasonable for this product and batch size?"),
        ("Check 2 — Batch Status",
         "Is the batch in the correct status for this movement? "
         "You cannot dispatch a batch that is ON_HOLD."),
        ("Check 3 — Reason Provided",
         "Has the operator given a valid reason? Reasons like 'Voice hold request' "
         "from voice sessions are acceptable."),
        ("Check 4 — Destination (for DISPATCH)",
         "Is the destination location correct and valid for the product?"),
        ("Approve or Reject",
         "Click Approve to execute immediately. Click Reject with a written rejection reason. "
         "On rejection, the request is closed and the operator is notified."),
    ], 1):
        story.append(step_block(str(i), title, [detail], st))
        story.append(Spacer(1, 2 * mm))

    story += section_header("5. Managing Deviations")
    story.append(Paragraph(
        "A GxP deviation is any unplanned event that may affect product quality or regulatory compliance — "
        "temperature excursions, damaged batches, incorrect quantities received, etc.",
        st["body"]))
    story.append(Spacer(1, 2 * mm))
    for i, line in enumerate([
        "VaaniRx may automatically flag a deviation via voice interaction (operator says 'raise deviation').",
        "Deviations are visible under Approvals → Deviations section.",
        "QA Supervisor must review and add a QA addendum — a formal comment or corrective action note.",
        "Addenda are stored permanently and cannot be edited after submission.",
        "Escalate to System Admin if the deviation affects multiple batches or requires recall.",
    ], 1):
        story.append(Paragraph(f"{i}. {line}", st["bullet"]))
    story.append(Spacer(1, 4 * mm))

    story += section_header("6. Responding to QA Notifications")
    story.append(table([
        ["Notification Type", "Colour", "What to Do"],
        ["Hold Released",      "Green",  "Verify release was authorised — cross-check with Approvals tab"],
        ["Dispatch Credited",  "Blue",   "Confirm destination location received the stock physically"],
        ["Dispatch Returned",  "Violet", "Verify reason for return; assess if deviation report is needed"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.33, 0.17, 0.50]],
        header_color=BRAND_VIOLET, accent=BRAND_VIOLET, st=st))
    story.append(Spacer(1, 4 * mm))

    story += section_header("7. Shift Handover Procedure (QA)")
    for i, line in enumerate([
        "Ensure all PENDING movement requests in the Approvals tab are resolved (approved or rejected).",
        "Open the Shift Summary tab and click Generate Now.",
        "Review the AI-generated summary for completeness and accuracy.",
        "Brief the incoming QA Supervisor verbally using the summary.",
        "Mark all Notifications as read.",
        "Log out of VaaniRx.",
    ], 1):
        story.append(Paragraph(f"{i}. {line}", st["bullet"]))
    story.append(Spacer(1, 4 * mm))

    story += section_header("8. Escalation Rules")
    for line in [
        "If a movement request appears suspicious or the quantity is unusually large — Reject with reason and escalate to System Admin.",
        "If a batch shows repeated hold/release cycles — raise a deviation report immediately.",
        "Never approve a request you do not fully understand — VaaniRx does not time out pending requests.",
        "In case of system unavailability, follow the manual paper-based fallback procedure and log the gap in the Knowledge tab once the system is restored.",
    ]:
        story.append(Paragraph(f"• {line}", st["bullet"]))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"  Generated: {path}")
    return path


# ══════════════════════════════════════════════════════════════════════════════
# SOP-004  Notifications, Shift Summary and End-of-Shift Handover
# ══════════════════════════════════════════════════════════════════════════════
def build_sop004():
    st = build_styles()
    path = os.path.join(OUT, "VRX-SOP-004_Notifications_ShiftHandover.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=16 * mm)
    story = []

    story += cover_banner(
        "VRX-SOP-004\nNotifications, Shift Summary &amp; Handover",
        "VRX-SOP-004", "1.0", "2026-12-05", BRAND_AMBER)
    story.append(Spacer(1, 8 * mm))

    story += section_header("1. Purpose")
    story.append(Paragraph(
        "This SOP describes how to use the Notifications tab and Shift Summary tab in VaaniRx to stay "
        "informed about stock events in real time, ensure nothing is missed at the end of a shift, and "
        "hand over cleanly to the incoming team.",
        st["body"]))

    story += section_header("2. Scope &amp; Why This Exists")
    story.append(Paragraph(
        "In a pharmaceutical cold room, shifts change every 8 hours. Any stock movement that happened "
        "during a shift must be communicated to the incoming team. VaaniRx automates this by: "
        "(1) notifying all users instantly when stock is moved, and (2) generating a plain-language "
        "AI summary of everything that happened during the voice session, persisted to the database "
        "so it survives browser refresh and session end.",
        st["body"]))

    story += section_header("3. Notifications Tab")
    story.append(Paragraph("<b>Who Can See It:</b> All roles — field_operator, qa_lead, admin.", st["body"]))
    story.append(Spacer(1, 2 * mm))

    story.append(Paragraph("<b>What Appears Here:</b>", st["h3"]))
    story.append(table([
        ["Notification Type", "Colour", "Triggered When"],
        ["Hold Released",      "Green",  "A batch is released from hold status"],
        ["Dispatch Credited",  "Blue",   "A batch is dispatched and credited to a destination location"],
        ["Dispatch Returned",  "Violet", "Dispatched units are returned back to available stock"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.28, 0.14, 0.58]],
        header_color=BRAND_AMBER, accent=BRAND_AMBER, st=st))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("<b>How to Use the Notifications Tab:</b>", st["h3"]))
    for i, line in enumerate([
        "Click the Notifications tab. The badge shows the count of unread items.",
        "Toggle Unread only to filter to unseen notifications.",
        "Click the checkmark icon on any item to mark it as read.",
        "Click Mark all read to clear the full unread count.",
        "The list auto-refreshes every 20 seconds. Use the refresh icon for immediate reload.",
    ], 1):
        story.append(Paragraph(f"{i}. {line}", st["bullet"]))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("<b>What Each Notification Shows:</b>", st["h3"]))
    story.append(table([
        ["Field", "Description"],
        ["Type badge",         "Hold Released / Dispatch Credited / Dispatch Returned"],
        ["Title",              "One-line summary of the event"],
        ["Detail",             "Full description with quantity and product name"],
        ["Batch ID",           "The batch involved — cross-reference with Inventory tab"],
        ["Location",           "Where the movement occurred"],
        ["Quantity",           "How many units were moved"],
        ["Destination",        "Where stock was sent (Dispatch only)"],
        ["Actor",              "Which operator triggered the action"],
        ["Time ago",           "How long ago the event occurred"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.3, 0.7]],
        header_color=BRAND_AMBER, accent=BRAND_AMBER, st=st))
    story.append(Spacer(1, 4 * mm))

    story.append(info_box(
        "Starting a shift? Check unread Notifications first. It tells you exactly what the previous "
        "shift did to stock without reading the full audit log.", st, BRAND_AMBER, colors.HexColor("#fffbeb")))
    story.append(Spacer(1, 4 * mm))

    story += section_header("4. Shift Summary Tab")
    story.append(Paragraph("<b>Who Can See It:</b> All roles.", st["body"]))
    story.append(Spacer(1, 2 * mm))

    story.append(Paragraph("<b>What It Is:</b>", st["h3"]))
    story.append(Paragraph(
        "An AI-generated (Gemini Flash) plain-language summary of the voice session, including: "
        "number of conversation turns, number of GxP actions taken, language used, and a "
        "narrative of key events. Cost per summary is approximately ₹0.05.",
        st["body"]))
    story.append(Spacer(1, 2 * mm))

    story.append(Paragraph("<b>When It Is Generated Automatically:</b>", st["h3"]))
    story.append(Paragraph(
        "VaaniRx generates and saves a summary to the database when a voice session ends. "
        "It persists across browser refresh and can be viewed by any user including the incoming shift.",
        st["bullet"]))
    story.append(Spacer(1, 2 * mm))

    story.append(Paragraph("<b>How to Generate Manually:</b>", st["h3"]))
    for i, line in enumerate([
        "Go to the Shift Summary tab.",
        "Click Generate Now.",
        "VaaniRx fetches recent audit log entries and builds a context-rich prompt.",
        "Gemini Flash generates the summary and saves it. It appears on screen within a few seconds.",
    ], 1):
        story.append(Paragraph(f"{i}. {line}", st["bullet"]))
    story.append(Spacer(1, 2 * mm))

    story.append(Paragraph("<b>Reading the Summary Panel:</b>", st["h3"]))
    story.append(table([
        ["Element", "What It Shows"],
        ["Language badge",    "Language the voice session was conducted in"],
        ["Turns count",       "Number of voice exchanges in the session"],
        ["GxP actions count", "Number of stock movements confirmed by Voice PIN"],
        ["Summary text",      "Full narrative of session events in plain language"],
        ["Timestamp",         "When this summary was generated and how long ago"],
        ["Refresh icon",      "Reloads the latest saved summary from the database"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.35, 0.65]],
        header_color=BRAND_AMBER, accent=BRAND_AMBER, st=st))
    story.append(Spacer(1, 4 * mm))

    story += section_header("5. End-of-Shift Checklist (All Roles)")
    story.append(table([
        ["Step", "Action", "Where in VaaniRx"],
        ["1", "Resolve all pending movement requests",          "Approvals tab (QA / Admin only)"],
        ["2", "Mark all notifications as read",                 "Notifications tab"],
        ["3", "Generate or refresh the Shift Summary",          "Shift Summary tab"],
        ["4", "Review summary for completeness",                "Shift Summary tab"],
        ["5", "Brief incoming operator using the summary",      "In-person verbal handover"],
        ["6", "Log out of VaaniRx",                            "Login page"],
    ], [(PAGE_W - 2 * MARGIN) * x for x in [0.08, 0.52, 0.40]],
        header_color=BRAND_AMBER, accent=BRAND_AMBER, st=st))
    story.append(Spacer(1, 4 * mm))

    story += section_header("6. Data Retention Notes")
    for line in [
        "Notifications: stored until explicitly read; persist across all sessions.",
        "Shift summaries: only the latest is stored in the database. If a new one is generated, the previous is overwritten. Keep external notes if historical summaries are required.",
        "Audit log (Governance tab): permanent and immutable — every action ever taken is permanently recorded.",
        "Voice sessions: transcripts are held in memory for the session duration and summarised at end. They are not stored in full after the session ends.",
    ]:
        story.append(Paragraph(f"• {line}", st["bullet"]))
    story.append(Spacer(1, 3 * mm))

    story.append(warning_box(
        "If VaaniRx is unavailable at shift handover, follow the manual paper-based fallback and "
        "log the gap in the Knowledge tab once the system is restored.", st,
        colors.HexColor("#92400e"), colors.HexColor("#fffbeb")))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"  Generated: {path}")
    return path


# ══════════════════════════════════════════════════════════════════════════════
# Run all
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("Generating VaaniRx SOPs...")
    p1 = build_sop001()
    p2 = build_sop002()
    p3 = build_sop003()
    p4 = build_sop004()
    print("\nAll 4 SOPs generated:")
    for p in [p1, p2, p3, p4]:
        print(f"  {p}")
