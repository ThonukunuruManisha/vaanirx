import ipaddress
import os
import re
import socket
import time
from collections import defaultdict
from urllib.parse import urlparse
from fastapi import HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

# 1. In-memory rate limiter & PIN lockout tracker
_REQUEST_BUCKETS: dict[str, list[float]] = defaultdict(list)
_PIN_FAILURES: dict[str, list[float]] = defaultdict(list)

MAX_REQUESTS_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "180"))
PIN_MAX_ATTEMPTS = 5
PIN_LOCKOUT_SECONDS = 300

ALLOWED_UPLOAD_MIMES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
    "text/plain",
}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


def check_rate_limit(client_ip: str) -> bool:
    now = time.time()
    window_start = now - 60.0
    bucket = [t for t in _REQUEST_BUCKETS[client_ip] if t > window_start]
    if len(bucket) >= MAX_REQUESTS_PER_MIN:
        _REQUEST_BUCKETS[client_ip] = bucket
        return False
    bucket.append(now)
    _REQUEST_BUCKETS[client_ip] = bucket
    return True


def check_pin_lockout(key: str) -> None:
    now = time.time()
    recent = [t for t in _PIN_FAILURES[key] if t > now - PIN_LOCKOUT_SECONDS]
    _PIN_FAILURES[key] = recent
    if len(recent) >= PIN_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Too many invalid PIN attempts. Locked for 5 minutes.",
        )


def record_pin_failure(key: str) -> None:
    _PIN_FAILURES[key].append(time.time())


def clear_pin_failures(key: str) -> None:
    _PIN_FAILURES.pop(key, None)


def validate_external_url(raw_url: str) -> str:
    """Blocks SSRF targets including localhost, private RFC1918 ranges, and GCP metadata."""
    parsed = urlparse((raw_url or "").strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=400, detail="Invalid external URL scheme.")

    host = parsed.hostname.lower()
    if host in ("localhost", "metadata.google.internal", "0.0.0.0"):
        raise HTTPException(status_code=400, detail="Internal host blocked (SSRF protection).")

    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        raise HTTPException(status_code=400, detail="Unable to resolve external host.")

    for info in infos:
        ip_str = info[4][0]
        ip_obj = ipaddress.ip_address(ip_str)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
        ):
            raise HTTPException(status_code=400, detail="Private/metadata IP blocked (SSRF protection).")
    return raw_url


async def validate_upload(file: UploadFile) -> bytes:
    if file.content_type not in ALLOWED_UPLOAD_MIMES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit.")
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(file.filename or "upload.bin"))
    file.filename = safe_name
    await file.seek(0)
    return data


async def security_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    if request.url.path.startswith("/api/") and not check_rate_limit(client_ip):
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded. Try again shortly."})
    try:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    except Exception:
        return JSONResponse(status_code=500, content={"detail": "Internal server error."})
