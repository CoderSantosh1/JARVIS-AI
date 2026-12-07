from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    jarvis_app_name: str = "JARVIS AI"
    jarvis_env: str = "development"
    jarvis_host: str = "127.0.0.1"
    jarvis_port: int = 8000

    jarvis_db_path: str = str(PROJECT_ROOT / "data" / "jarvis.db")

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b"
    ollama_timeout_seconds: int = 60

    jarvis_whisper_model: str = "small"
    jarvis_whisper_device: str = "cpu"
    jarvis_wake_word: str = "hey raj"
    jarvis_auto_wake_word: bool = False
    jarvis_stt_language: str = "auto"
    jarvis_tts_voice: str = "en_US-lessac-medium"
    jarvis_tts_speed: float = 1.0
    jarvis_tts_volume: float = 0.9

    jarvis_browser_headless: bool = False
    jarvis_browser_profile_dir: str = str(PROJECT_ROOT / "data" / "browser_profile")
    jarvis_screenshot_dir: str = str(PROJECT_ROOT / "data" / "screenshots")
    jarvis_confirm_sensitive_actions: bool = True

    @property
    def data_dir(self) -> Path:
        p = PROJECT_ROOT / "data"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def models_dir(self) -> Path:
        p = PROJECT_ROOT / "models"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def screenshot_dir_path(self) -> Path:
        p = Path(self.jarvis_screenshot_dir)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def browser_profile_path(self) -> Path:
        p = Path(self.jarvis_browser_profile_dir)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def database_url(self) -> str:
        p = Path(self.jarvis_db_path)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        p.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{p.as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
