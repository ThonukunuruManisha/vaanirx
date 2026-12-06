"""
Cloud Storage helper for VaaniRx.

Handles:
  - Uploading scanned PDFs / images to GCS for Document AI processing
  - Downloading processed text back
  - Listing documents in the pharma-docs bucket

Env vars:
  GCS_BUCKET  — bucket name (default: vaanirx-pharma-docs)
  GOOGLE_CLOUD_PROJECT — GCP project ID
"""

import os
import io
from typing import Optional
from functools import lru_cache

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
BUCKET_NAME = os.getenv("GCS_BUCKET", "vaanirx-pharma-docs")


@lru_cache(maxsize=1)
def _get_client():
    from google.cloud import storage
    return storage.Client(project=PROJECT_ID)


def upload_bytes(data: bytes, destination_blob: str, content_type: str = "application/pdf") -> str:
    """
    Upload raw bytes to GCS. Returns the gs:// URI.
    destination_blob: e.g. 'scanned-sops/SOP-QA-017.pdf'
    """
    try:
        client = _get_client()
        bucket = client.bucket(BUCKET_NAME)
        blob = bucket.blob(destination_blob)
        blob.upload_from_file(io.BytesIO(data), content_type=content_type)
        uri = f"gs://{BUCKET_NAME}/{destination_blob}"
        print(f"[GCS] Uploaded {len(data)} bytes → {uri}", flush=True)
        return uri
    except Exception as e:
        print(f"[GCS] Upload failed ({destination_blob}): {e}", flush=True)
        raise


def upload_file(local_path: str, destination_blob: Optional[str] = None) -> str:
    """Upload a local file to GCS. Returns gs:// URI."""
    blob_name = destination_blob or os.path.basename(local_path)
    with open(local_path, "rb") as f:
        return upload_bytes(f.read(), blob_name)


def download_text(blob_name: str) -> str:
    """Download a text blob from GCS as a string."""
    try:
        client = _get_client()
        blob = client.bucket(BUCKET_NAME).blob(blob_name)
        return blob.download_as_text()
    except Exception as e:
        print(f"[GCS] Download failed ({blob_name}): {e}", flush=True)
        return ""


def list_blobs(prefix: str = "") -> list:
    """List all blob names in the bucket under a prefix."""
    try:
        client = _get_client()
        return [b.name for b in client.list_blobs(BUCKET_NAME, prefix=prefix)]
    except Exception as e:
        print(f"[GCS] List failed: {e}", flush=True)
        return []


def bucket_exists() -> bool:
    """Check if the GCS bucket exists and is accessible."""
    try:
        client = _get_client()
        client.get_bucket(BUCKET_NAME)
        return True
    except Exception:
        return False
