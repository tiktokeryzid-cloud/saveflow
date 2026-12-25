import base64
import hashlib
import hmac
import ipaddress
import re
import socket
import time
from urllib.parse import urlparse

from app.config import settings

ALLOWED_PORTS = {None, 80, 443, 8080, 8443}


class SecurityError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message


def _is_private_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip.is_private or ip.is_loopback or ip.is_link_local
        or ip.is_multicast or ip.is_reserved or ip.is_unspecified
    )


def validate_url(url: str, resolve_dns: bool = True) -> str:
    """Validate a user-supplied URL. Raises SecurityError on any problem."""
    if not url or len(url) > 4096:
        raise SecurityError("INVALID_URL", "URL is empty or too long")
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise SecurityError("INVALID_URL", "Only http/https URLs are allowed")
    if parsed.username or parsed.password:
        raise SecurityError("SSRF_BLOCKED", "URLs with embedded credentials are rejected")
    if not parsed.hostname:
        raise SecurityError("INVALID_URL", "URL has no host")
    try:
        port = parsed.port
    except ValueError:
        raise SecurityError("INVALID_URL", "Invalid port")
    if port not in ALLOWED_PORTS:
        raise SecurityError("SSRF_BLOCKED", "Non-standard ports are rejected")
    host = parsed.hostname.lower()
    # Direct IP literal check
    try:
        ipaddress.ip_address(host)
        if _is_private_ip(host):
            raise SecurityError("SSRF_BLOCKED", "Private/reserved IP addresses are rejected")
        return url.strip()
    except ValueError:
        pass
    if host in ("localhost",) or host.endswith(".local") or host.endswith(".internal"):
        raise SecurityError("SSRF_BLOCKED", "Local hostnames are rejected")
    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, None)
        except socket.gaierror:
            raise SecurityError("INVALID_URL", "Host could not be resolved")
        for info in infos:
            ip = info[4][0]
            if _is_private_ip(ip):
                raise SecurityError("SSRF_BLOCKED", "Host resolves to a private/reserved IP")
    return url.strip()


def sanitize_filename(name: str, fallback: str = "download") -> str:
    name = re.sub(r"[\x00-\x1f\x7f/\\:*?\"<>|]", "_", name or "")
    name = name.replace("..", "_").strip(" .")
    if not name:
        name = fallback
    return name[:120]


def sign_file_token(path: str, ttl_seconds: int | None = None) -> str:
    ttl = ttl_seconds if ttl_seconds is not None else settings.temp_file_ttl_minutes * 60
    expiry = int(time.time()) + ttl
    payload = f"{path}|{expiry}"
    sig = hmac.new(settings.secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()
    raw = f"{payload}|{sig}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def verify_file_token(token: str) -> str | None:
    try:
        raw = base64.urlsafe_b64decode(token.encode()).decode()
        path, expiry, sig = raw.rsplit("|", 2)
        expected = hmac.new(
            settings.secret_key.encode(), f"{path}|{expiry}".encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        if int(expiry) < int(time.time()):
            return None
        return path
    except Exception:
        return None
