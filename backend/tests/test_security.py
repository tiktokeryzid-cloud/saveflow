import pytest

from app.core.security import (SecurityError, sanitize_filename,
                               sign_file_token, validate_url,
                               verify_file_token)


def test_rejects_non_http_scheme():
    with pytest.raises(SecurityError):
        validate_url("file:///etc/passwd", resolve_dns=False)
    with pytest.raises(SecurityError):
        validate_url("ftp://example.com/x", resolve_dns=False)


def test_rejects_credentials_and_ports():
    with pytest.raises(SecurityError):
        validate_url("https://user:pass@example.com/v", resolve_dns=False)
    with pytest.raises(SecurityError):
        validate_url("https://example.com:22/v", resolve_dns=False)


def test_rejects_private_ips_and_localhost():
    for url in ("http://127.0.0.1/x", "http://10.0.0.5/x",
                "http://192.168.1.1/x", "http://172.16.0.1/x",
                "http://[::1]/x", "http://localhost/x"):
        with pytest.raises(SecurityError):
            validate_url(url, resolve_dns=False)


def test_accepts_public_https():
    assert validate_url("https://www.youtube.com/watch?v=abc",
                        resolve_dns=False).startswith("https://")


def test_sanitize_filename():
    assert "/" not in sanitize_filename("../../etc/passwd")
    assert sanitize_filename("") == "download"
    assert len(sanitize_filename("a" * 300)) <= 120
    assert "عنوان" in sanitize_filename("عنوان الفيديو.mp4")


def test_signed_token_roundtrip_and_tamper():
    token = sign_file_token("/tmp/x/file.mp4")
    assert verify_file_token(token) == "/tmp/x/file.mp4"
    assert verify_file_token(token[:-2] + "aa") is None
    expired = sign_file_token("/tmp/x/file.mp4", ttl_seconds=-10)
    assert verify_file_token(expired) is None
