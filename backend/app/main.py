import asyncio
import os
import shutil
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.routes import router
from app.config import settings

_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "..", "..", "frontend"),
    os.path.join(os.path.dirname(__file__), "..", "frontend"),
    "frontend",
]
FRONTEND_DIR = next((os.path.abspath(p) for p in _CANDIDATES
                     if os.path.isfile(os.path.join(p, "index.html"))),
                    os.path.abspath(_CANDIDATES[0]))


async def _cleanup_loop():
    while True:
        await asyncio.sleep(300)
        cutoff = time.time() - settings.temp_file_ttl_minutes * 60
        base = settings.download_dir
        if os.path.isdir(base):
            for name in os.listdir(base):
                path = os.path.join(base, name)
                try:
                    if os.path.getmtime(path) < cutoff:
                        shutil.rmtree(path, ignore_errors=True)
                except OSError:
                    pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.download_dir, exist_ok=True)
    task = asyncio.create_task(_cleanup_loop())
    yield
    task.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"])
app.include_router(router)


@app.get("/")
async def index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
