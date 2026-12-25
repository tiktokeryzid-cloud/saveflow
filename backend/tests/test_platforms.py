from app.services.platforms import PLATFORMS, detect_platform


def test_catalog_size_and_categories():
    assert len(PLATFORMS) >= 55
    cats = {p["category"] for p in PLATFORMS}
    assert {"social", "video", "audio", "news"} <= cats
    slugs = [p["slug"] for p in PLATFORMS]
    assert len(slugs) == len(set(slugs))


def test_detect_flagships():
    assert detect_platform("https://www.tiktok.com/@u/video/123")["slug"] == "tiktok"
    assert detect_platform("https://vm.tiktok.com/abc/")["slug"] == "tiktok"
    assert detect_platform("https://youtu.be/abc")["slug"] == "youtube"
    assert detect_platform("https://www.youtube.com/shorts/abc")["slug"] == "youtube"
    assert detect_platform("https://fb.watch/abc/")["slug"] == "facebook"
    assert detect_platform("https://www.instagram.com/reel/abc/")["slug"] == "instagram"
    assert detect_platform("https://x.com/u/status/1")["slug"] == "twitter"
    assert detect_platform("https://archive.org/details/x")["slug"] == "archive"
    assert detect_platform("https://unknown-example-site.com/v") is None
