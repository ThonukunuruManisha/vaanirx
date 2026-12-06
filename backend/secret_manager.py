"""Secret Manager wrapper — tries GCP Secret Manager, falls back to env vars."""

import os
from functools import lru_cache

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")

_client = None

def _get_client():
    global _client
    if _client is None:
        try:
            from google.cloud import secretmanager
            _client = secretmanager.SecretManagerServiceClient()
        except Exception:
            _client = False
    return _client


@lru_cache(maxsize=32)
def get_secret(secret_id: str, env_fallback: str = "") -> str:
    """
    Fetch a secret from GCP Secret Manager.
    Falls back to the env var named by env_fallback (or secret_id uppercased).
    """
    client = _get_client()
    if client:
        try:
            name = f"projects/{PROJECT_ID}/secrets/{secret_id}/versions/latest"
            response = client.access_secret_version(request={"name": name})
            value = response.payload.data.decode("utf-8").strip()
            print(f"[SecretManager] Loaded secret '{secret_id}' from GCP.", flush=True)
            return value
        except Exception as e:
            print(f"[SecretManager] Could not load '{secret_id}': {e} — using env fallback.", flush=True)

    fallback_key = env_fallback or secret_id.upper().replace("-", "_")
    return os.getenv(fallback_key, "")
