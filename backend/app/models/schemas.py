from typing import Literal, Optional

from pydantic import BaseModel, Field


class ExtractRequest(BaseModel):
    url: str = Field(min_length=4, max_length=4096)


class TrimRange(BaseModel):
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)


class DownloadRequest(BaseModel):
    url: str = Field(min_length=4, max_length=4096)
    mode: Literal["video", "audio", "subtitle"] = "video"
    format_id: Optional[str] = None
    quality: Optional[str] = None  # e.g. "1080", "720", "320"
    container: Optional[str] = None  # mp4/webm/mp3/m4a/opus/wav
    embed_metadata: bool = True
    mute_video: bool = False
    subtitle_lang: Optional[str] = None
    trim: Optional[TrimRange] = None


class BatchRequest(BaseModel):
    urls: list[str] = Field(min_length=1, max_length=10)
    preset: Literal["best_mp4", "1080p", "720p", "mp3_320", "mp3_192"] = "best_mp4"
