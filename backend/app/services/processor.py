"""Download/convert pipeline. yt_dlp Python API only; ffmpeg via
asyncio.create_subprocess_exec with argument lists (never shell=True)."""
import asyncio
import os
import shutil
import uuid

import yt_dlp

from app.config import settings
from app.core.security import sanitize_filename
from app.services.extractor import base_opts, _classify_error, ExtractError


def _download_sync(req, out_dir: str, progress_cb) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    opts = base_opts()
    opts["noplaylist"] = True
    opts["outtmpl"] = os.path.join(out_dir, "%(title).100s.%(ext)s")
    opts["restrictfilenames"] = False
    opts["windowsfilenames"] = True
    opts["max_filesize"] = settings.max_filesize_mb * 1024 * 1024

    def hook(d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            pct = round(done * 100 / total, 1) if total else 0
            progress_cb({"status": "downloading", "stage": "Downloading streams",
                         "percent": pct, "speed": d.get("speed"), "eta": d.get("eta")})
        elif d.get("status") == "finished":
            progress_cb({"status": "processing", "stage": "FFmpeg processing", "percent": 95})

    opts["progress_hooks"] = [hook]
    postprocessors = []
    ffmpeg_args = []

    if req.mode == "audio":
        quality = str(req.quality or "320")
        container = (req.container or "mp3").lower()
        opts["format"] = "bestaudio/best"
        postprocessors.append({
            "key": "FFmpegExtractAudio",
            "preferredcodec": container,
            "preferredquality": quality if container == "mp3" else "0",
        })
        if req.embed_metadata:
            postprocessors.append({"key": "FFmpegMetadata"})
            if container in ("mp3", "m4a", "opus"):
                postprocessors.append({"key": "EmbedThumbnail"})
                opts["writethumbnail"] = True
    elif req.mode == "subtitle":
        opts["skip_download"] = True
        opts["writesubtitles"] = True
        opts["writeautomaticsub"] = True
        opts["subtitleslangs"] = [req.subtitle_lang or "en"]
        opts["subtitlesformat"] = "srt/best"
    else:  # video
        height = req.quality
        if req.format_id:
            opts["format"] = f"{req.format_id}+bestaudio/best" if not req.mute_video else req.format_id
        elif height and str(height).isdigit():
            h = int(height)
            if req.mute_video:
                opts["format"] = f"bestvideo[height<={h}]/best[height<={h}]"
            else:
                opts["format"] = (
                    f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/"
                    f"bestvideo[height<={h}]+bestaudio/best[height<={h}]/best"
                )
        else:
            opts["format"] = "bestvideo+bestaudio/best" if not req.mute_video else "bestvideo/best"
        opts["merge_output_format"] = (req.container or "mp4").lower()
        ffmpeg_args += ["-movflags", "+faststart"]
        if req.embed_metadata:
            postprocessors.append({"key": "FFmpegMetadata"})

    if req.trim:
        # yt-dlp download_ranges with keyframe-accurate cuts
        from yt_dlp.utils import download_range_func
        opts["download_ranges"] = download_range_func(
            None, [(req.trim.start_seconds, req.trim.end_seconds)]
        )
        opts["force_keyframes_at_cuts"] = True

    if postprocessors:
        opts["postprocessors"] = postprocessors
    if ffmpeg_args:
        opts["postprocessor_args"] = {"merger": ffmpeg_args}

    # Free-disk pre-check
    free_gb = shutil.disk_usage(out_dir).free / (1024 ** 3)
    if free_gb < settings.min_free_disk_gb:
        raise ExtractError("PROCESSING_FAILED", "Not enough free disk space on server")

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(req.url, download=True)
            if info.get("is_drm"):
                raise ExtractError("DRM_PROTECTED", "DRM-protected content is rejected.")
            path = None
            for rd in info.get("requested_downloads") or []:
                if rd.get("filepath") and os.path.exists(rd["filepath"]):
                    path = rd["filepath"]
                    break
            if not path:
                # subtitle mode / fallback: newest file in out_dir
                files = [os.path.join(out_dir, f) for f in os.listdir(out_dir)]
                files = [f for f in files if os.path.isfile(f)]
                if not files:
                    raise ExtractError("PROCESSING_FAILED", "Download produced no file")
                path = max(files, key=os.path.getmtime)
    except yt_dlp.utils.DownloadError as e:
        raise _classify_error(str(e))

    filename = sanitize_filename(os.path.basename(path))
    final = os.path.join(out_dir, filename)
    if final != path:
        os.replace(path, final)
        path = final
    return {"path": path, "filename": filename, "filesize": os.path.getsize(path)}


async def run_download(req, progress_cb) -> dict:
    job_dir = os.path.join(settings.download_dir, uuid.uuid4().hex)
    loop = asyncio.get_running_loop()

    def cb(event):
        loop.call_soon_threadsafe(progress_cb, event)

    return await asyncio.to_thread(_download_sync, req, job_dir, cb)
