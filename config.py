"""Environment and Streamlit-secret configuration."""
import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DOTENV_PATH = PROJECT_ROOT / ".env"

try:
    from dotenv import load_dotenv
    DOTENV_INSTALLED = True
    # Streamlit may start with a different working directory. Resolve .env
    # against this module's project root, never the caller's current directory.
    load_dotenv(dotenv_path=DOTENV_PATH, override=False)
except ImportError:
    DOTENV_INSTALLED = False

try:
    import streamlit as st
except ImportError:  # CLI and test use
    st = None


def _secret(name: str, default: str = "") -> str:
    value = os.getenv(name, "")
    if value:
        return value
    if st is not None:
        try:
            return str(st.secrets.get(name, default))
        except Exception:
            pass
    return default


@dataclass(frozen=True)
class Settings:
    adzuna_app_id: str = _secret("ADZUNA_APP_ID")
    adzuna_app_key: str = _secret("ADZUNA_APP_KEY")
    google_api_key: str = _secret("GOOGLE_API_KEY")
    gemini_model: str = _secret("GEMINI_MODEL", "gemini-2.5-flash")

    @property
    def has_adzuna(self) -> bool:
        return bool(self.adzuna_app_id and self.adzuna_app_key)

    @property
    def has_llm(self) -> bool:
        return bool(self.google_api_key)


settings = Settings()


def credential_status() -> dict[str, object]:
    """Safe diagnostics only: paths and presence flags, never credential values."""
    return {
        "project_root": str(PROJECT_ROOT),
        "dotenv_path": str(DOTENV_PATH),
        "dotenv_exists": DOTENV_PATH.is_file(),
        "dotenv_bytes": DOTENV_PATH.stat().st_size if DOTENV_PATH.is_file() else 0,
        "python_dotenv_installed": DOTENV_INSTALLED,
        "app_id_loaded": bool(settings.adzuna_app_id),
        "app_key_loaded": bool(settings.adzuna_app_key),
        "adzuna_ready": settings.has_adzuna,
    }
