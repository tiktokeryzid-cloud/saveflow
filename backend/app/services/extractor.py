import asyncio

import yt_dlp

from app.config import settings
from app.services.platforms import detect_platform


class ExtractError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message


def base_opts() -> dict:
    opts = {"quiet": True, "no_warnings": True, "noplaylist": False,
            "socket_timeout": 30, "retries": 2}
    if settings.ytdlp_proxy:
        opts["proxy"] = settings.ytdlp_proxy
    if settings.ytdlp_cookies_path:
        opts["cookiefile"] = settings.ytdlp_cookies_path
    return opts


def _classify_error(msg: str) -> ExtractError:
    low = msg.lower()
    if "drm" in low:
        return ExtractError("DRM_PROTECTED", "This content is DRM-protected and cannot be downloaded.")
    if "private" in low or "login" in low or "sign in" in low or "cookies" in low:
        return ExtractError("PRIVATE_OR_DELETED", "Content is private or requires login/cookies.")
    if "not available in your country" in low or "geo" in low:
        return ExtractError("GEO_RESTRICTED", "Content is not available in this region.")
    if "unsupported url" in low:
        return ExtractError("UNSUPPORTED_PLATFORM", "This URL/platform is not supported by yt-dlp.")
    return ExtractError("PROCESSING_FAILED", msg[:300])


def _summarize_formats(info: dict) -> list[dict]:
    by_height: dict[int, dict] = {}
    for f in info.get("formats") or []:
        height = f.get("height")
        if not height or f.get("vcodec") in (None, "none"):
            continue
        entry = {
            "format_id": f.get("format_id"),
            "height": height,
            "label": f"{height}p" + ("60" if (f.get("fps") or 0) > 30 else ""),
            "ext": f.get("ext"),
            "fps": f.get("fps"),
            "vcodec": f.get("vcodec"),
            "filesize": f.get("filesize") or f.get("filesize_approx"),
            "needs_mux": f.get("acodec") in (None, "none"),
            "watermark_free": "watermark" not in str(f.get("format_id", "")).lower()
            and "watermark" not in str(f.get("format_note", "")).lower(),
        }
        current = by_height.get(height)
        if current is None or (entry["filesize"] or 0) > (current["filesize"] or 0):
            by_height[height] = entry
    return [by_height[h] for h in sorted(by_height, reverse=True)]


def _extract_sync(url: str) -> dict:
    opts = base_opts()
    opts["extract_flat"] = "in_playlist"
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as e:
        raise _classify_error(str(e))
    if info is None:
        raise ExtractError("PROCESSING_FAILED", "No metadata returned")
    if info.get("is_drm") or any(
        f.get("has_drm") for f in (info.get("formats") or [])
    ):
        raise ExtractError("DRM_PROTECTED", "This content is DRM-protected and cannot be downloaded.")
    platform = detect_platform(url)
    duration = info.get("duration")
    if duration and duration > settings.max_duration_seconds:
        raise ExtractError("DURATION_EXCEEDED", f"Duration exceeds limit of {settings.max_duration_seconds}s")
    result = {
        "id": info.get("id"),
        "title": info.get("title"),
        "uploader": info.get("uploader") or info.get("channel"),
        "duration": duration,
        "thumbnail": info.get("thumbnail"),
        "view_count": info.get("view_count"),
        "platform": platform["name"] if platform else (info.get("extractor_key") or "Unknown"),
        "platform_slug": platform["slug"] if platform else None,
        "webpage_url": info.get("webpage_url") or url,
        "is_playlist": info.get("_type") == "playlist",
        "video_formats": _summarize_formats(info),
        "audio_presets": [
            {"quality": q, "label": f"MP3 {q} kbps" + (" • Studio Quality" if q == 320 else "")}
            for q in (320, 256, 192, 128)
        ],
        "subtitles": sorted(
            set((info.get("subtitles") or {}).keys())
            | set((info.get("automatic_captions") or {}).keys())
        ),
    }
    if result["is_playlist"]:
        entries = info.get("entries") or []
        result["playlist_count"] = len(entries)
        result["playlist_entries"] = [
            {"title": e.get("title"), "url": e.get("url") or e.get("webpage_url"),
             "duration": e.get("duration")}
            for e in entries[: settings.max_playlist_items] if e
        ]
    return result


async def extract(url: str) -> dict:
    return await asyncio.to_thread(_extract_sync, url)
