from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "SaveFlow"
    secret_key: str = "change-me-in-production"
    max_duration_seconds: int = 7200
    max_filesize_mb: int = 2048
    max_concurrent_jobs: int = 4
    temp_file_ttl_minutes: int = 15
    min_free_disk_gb: float = 2.0
    max_playlist_items: int = 25
    rate_limit_extract_per_min: int = 20
    rate_limit_download_per_5min: int = 10
    ytdlp_proxy: str = ""
    ytdlp_cookies_path: str = ""
    download_dir: str = "downloads"

    model_config = ConfigDict(env_file=".env", extra="ignore")


settings = Settings()
