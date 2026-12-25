"""In-memory job manager + rate limiter (Redis-free fallback).
For multi-instance production, swap this module for Redis-backed state."""
import asyncio
import time
import uuid
from collections import defaultdict, deque

from app.config import settings
from app.core.security import sign_file_token
from app.services.processor import run_download
from app.services.extractor import ExtractError


class RateLimiter:
    def __init__(self):
        self._hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.time()
        q = self._hits[key]
        while q and q[0] < now - window_seconds:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


rate_limiter = RateLimiter()


class Job:
    def __init__(self):
        self.id = uuid.uuid4().hex
        self.state = {"status": "queued", "stage": "Queued", "percent": 0}
        self.listeners: list[asyncio.Queue] = []
        self.created = time.time()

    def publish(self, event: dict):
        self.state.update(event)
        for q in list(self.listeners):
            q.put_nowait(dict(self.state))


class JobManager:
    def __init__(self):
        self.jobs: dict[str, Job] = {}
        self.semaphore = asyncio.Semaphore(settings.max_concurrent_jobs)

    async def submit(self, req) -> Job:
        job = Job()
        self.jobs[job.id] = job
        asyncio.create_task(self._run(job, req))
        return job

    async def _run(self, job: Job, req):
        async with self.semaphore:
            job.publish({"status": "downloading", "stage": "Extracting", "percent": 1})
            try:
                result = await run_download(req, job.publish)
                token = sign_file_token(result["path"])
                job.publish({
                    "status": "ready", "stage": "Ready", "percent": 100,
                    "download_url": f"/api/v1/files/{token}",
                    "filename": result["filename"],
                    "filesize": result["filesize"],
                    "error_code": None, "error_message": None,
                })
            except ExtractError as e:
                job.publish({"status": "error", "stage": "Error", "percent": 0,
                             "error_code": e.code, "error_message": e.message})
            except Exception as e:  # noqa: BLE001
                job.publish({"status": "error", "stage": "Error", "percent": 0,
                             "error_code": "PROCESSING_FAILED",
                             "error_message": str(e)[:300]})

    def active_count(self) -> int:
        return sum(1 for j in self.jobs.values()
                   if j.state.get("status") in ("queued", "downloading", "processing"))


job_manager = JobManager()
