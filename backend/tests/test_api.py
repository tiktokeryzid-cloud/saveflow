from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["platforms"] >= 55
    assert data["yt_dlp_version"]


def test_platforms():
    r = client.get("/api/v1/platforms")
    assert r.status_code == 200
    assert r.json()["count"] >= 55


def test_extract_rejects_ssrf():
    r = client.post("/api/v1/extract", json={"url": "http://127.0.0.1/admin"})
    assert r.status_code == 400
    assert r.json()["detail"]["error_code"] == "SSRF_BLOCKED"


def test_extract_rejects_bad_scheme():
    r = client.post("/api/v1/extract", json={"url": "file:///etc/passwd"})
    assert r.status_code == 400


def test_download_validation():
    r = client.post("/api/v1/download",
                    json={"url": "https://example.com/v", "mode": "bogus"})
    assert r.status_code == 422


def test_unknown_job_404():
    assert client.get("/api/v1/jobs/nope/events").status_code == 404


def test_index_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "SaveFlow" in r.text
