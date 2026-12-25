import asyncio
import json
import os
import shutil
import subprocess

import yt_dlp
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse

from app.config import settings
from app.core.security import SecurityError, validate_url, verify_file_token
from app.models.schemas import BatchRequest, DownloadRequest, ExtractRequest
from app.services.extractor import ExtractError, extract
from app.services.job_manager import job_manager, rate_limiter
from app.services.platforms import PLATFORMS, detect_platform

router = APIRouter(prefix="/api/v1")


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _check_rate(request: Request, kind: str):
    if kind == "extract":
        ok = rate_limiter.allow(f"extract:{_client_ip(request)}",
                                settings.rate_limit_extract_per_min, 60)
    else:
        ok = rate_limiter.allow(f"download:{_client_ip(request)}",
                                settings.rate_limit_download_per_5min, 300)
    if not ok:
        raise HTTPException(429, {"error_code": "RATE_LIMITED",
                                  "error_message": "Too many requests, slow down."})


def _validate(url: str) -> str:
    try:
        return validate_url(url)
    except SecurityError as e:
        raise HTTPException(400, {"error_code": e.code, "error_message": e.message})


@router.get("/health")
async def health():
    try:
        ffmpeg_v = subprocess.run(["ffmpeg", "-version"], capture_output=True,
                                  text=True, timeout=5).stdout.splitlines()[0]
    except Exception:
        ffmpeg_v = "not found"
    free_gb = round(shutil.disk_usage(".").free / (1024 ** 3), 2)
    return {"status": "ok", "app": settings.app_name,
            "yt_dlp_version": yt_dlp.version.__version__,
            "ffmpeg": ffmpeg_v, "active_jobs": job_manager.active_count(),
            "free_disk_gb": free_gb, "platforms": len(PLATFORMS)}


@router.get("/platforms")
async def platforms():
    return {"count": len(PLATFORMS), "platforms": PLATFORMS}


@router.post("/extract")
async def extract_endpoint(body: ExtractRequest, request: Request):
    _check_rate(request, "extract")
    url = _validate(body.url)
    try:
        return await extract(url)
    except ExtractError as e:
        raise HTTPException(422, {"error_code": e.code, "error_message": e.message})


@router.post("/download")
async def download_endpoint(body: DownloadRequest, request: Request):
    _check_rate(request, "download")
    body.url = _validate(body.url)
    if body.trim and body.trim.end_seconds <= body.trim.start_seconds:
        raise HTTPException(400, {"error_code": "INVALID_URL",
                                  "error_message": "Trim end must be after start"})
    job = await job_manager.submit(body)
    return {"job_id": job.id, "status": "queued"}


@router.get("/jobs/{job_id}/events")
async def job_events(job_id: str):
    job = job_manager.jobs.get(job_id)
    if not job:
        raise HTTPException(404, {"error_code": "PROCESSING_FAILED",
                                  "error_message": "Unknown job"})

    async def stream():
        queue: asyncio.Queue = asyncio.Queue()
        job.listeners.append(queue)
        try:
            yield f"data: {json.dumps(job.state)}\n\n"
            if job.state.get("status") in ("ready", "error"):
                return
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                yield f"data: {json.dumps(event)}\n\n"
                if event.get("status") in ("ready", "error"):
                    return
        finally:
            if queue in job.listeners:
                job.listeners.remove(queue)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


@router.get("/files/{token}")
async def download_file(token: str):
    path = verify_file_token(token)
    if not path or not os.path.isfile(path):
        raise HTTPException(404, {"error_code": "PROCESSING_FAILED",
                                  "error_message": "File expired or not found"})
    return FileResponse(path, filename=os.path.basename(path),
                        media_type="application/octet-stream")


@router.post("/batch")
async def batch_endpoint(body: BatchRequest, request: Request):
    _check_rate(request, "download")
    presets = {
        "best_mp4": DownloadRequest(url="https://example.com", mode="video"),
        "1080p": DownloadRequest(url="https://example.com", mode="video", quality="1080"),
        "720p": DownloadRequest(url="https://example.com", mode="video", quality="720"),
        "mp3_320": DownloadRequest(url="https://example.com", mode="audio", quality="320", container="mp3"),
        "mp3_192": DownloadRequest(url="https://example.com", mode="audio", quality="192", container="mp3"),
    }
    results = []
    for url in body.urls:
        try:
            clean = _validate(url)
        except HTTPException as e:
            results.append({"url": url, "job_id": None, "error": e.detail})
            continue
        req = presets[body.preset].model_copy(update={"url": clean})
        job = await job_manager.submit(req)
        results.append({"url": url, "job_id": job.id, "error": None,
                        "platform": (detect_platform(clean) or {}).get("name")})
    return {"jobs": results}
