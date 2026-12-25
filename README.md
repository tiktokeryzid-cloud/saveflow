# SaveFlow — Multi-Platform Video & Audio Downloader

Download video (up to 4K MP4, TikTok no-watermark when a clean stream exists)
and audio (MP3 320/256/192/128 kbps, M4A, OPUS, WAV) from 63 catalogued
platforms, powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp) + FFmpeg.
Arabic (RTL) / English UI, smart URL detection, clip trimmer, batch mode,
subtitles, local history, live progress over SSE.

> **Legal:** You are solely responsible for ensuring you have the right or
> permission to download content. DRM-protected streams are rejected.
> Downloaded files are temporary and auto-deleted after 15 minutes.

## Run locally (no Docker)

Requirements: Python 3.11+, FFmpeg on PATH.

```bash
cd saveflow
cp .env.example .env        # edit SECRET_KEY
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd backend
../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000 — API docs at http://localhost:8000/docs

## Run with Docker

```bash
cd saveflow
cp .env.example .env        # edit SECRET_KEY
docker compose up --build
```

Open http://localhost:8000

## Tests

```bash
cd saveflow/backend
../.venv/bin/pip install -r requirements-dev.txt
../.venv/bin/python -m pytest tests -q
```

## API

| Endpoint | Description |
|---|---|
| `POST /api/v1/extract` | `{url}` → title, thumbnail, video formats, audio presets, subtitles, playlist entries |
| `POST /api/v1/download` | `{url, mode, quality, container, trim, mute_video, subtitle_lang}` → `{job_id}` |
| `GET /api/v1/jobs/{id}/events` | SSE progress stream until `ready`/`error` |
| `GET /api/v1/files/{token}` | Signed, expiring file download |
| `POST /api/v1/batch` | Up to 10 URLs + preset |
| `GET /api/v1/platforms` | 63-platform catalog |
| `GET /api/v1/health` | yt-dlp/ffmpeg versions, active jobs, free disk |

## Architecture notes (honest scope)

This build implements the master prompt's Phase 1 + Phase 2 backend
(FastAPI, SSRF guard with DNS resolution checks, signed file tokens,
in-memory rate limiting and job manager with SSE, TTL cleanup) plus a
functional single-page frontend served by the backend.

Deliberate substitutions vs. the original Next.js/Redis blueprint:
- **Frontend:** one self-contained `frontend/index.html` (AR RTL/EN toggle,
  platform detection, format tabs, trim, batch, history in localStorage,
  platforms directory) instead of a Next.js app — no Node build step.
- **State:** in-memory jobs/rate-limit instead of Redis — fine for a single
  instance; swap `app/services/job_manager.py` for Redis to scale out.
- No SEO landing pages, PWA manifest, or Turnstile in this build.

## Limits you should know

- Platform support = whatever yt-dlp extractors support today; sites change
  often, so keep yt-dlp updated (`scripts/update-ytdlp.sh`).
- Some sites block datacenter IPs or require login cookies — set
  `YTDLP_COOKIES_PATH` (a Netscape cookies file you export from your own
  browser) and/or `YTDLP_PROXY` in `.env` when that happens.
- Private, geo-restricted, and DRM-protected content is rejected by design.
- This is not deployed anywhere; it runs on your machine/server only.
