import glob
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_LOADED = False


def _ensure_env_loaded() -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    for candidate in (Path.cwd() / ".env", PROJECT_ROOT / ".env"):
        if candidate.is_file():
            load_dotenv(candidate, override=False)
            break
    else:
        load_dotenv(override=False)
    _ENV_LOADED = True


def _auto_detect_db_path() -> str | None:
    pattern = str(
        Path.home()
        / "Library/Group Containers/JLMPQHK86H.com.culturedcode.ThingsMac"
        / "ThingsData-*"
        / "Things Database.thingsdatabase"
        / "main.sqlite"
    )
    matches = sorted(glob.glob(pattern))
    return matches[-1] if matches else None


def get_db_path() -> str:
    _ensure_env_loaded()
    path = os.environ.get("THINGS_DB_PATH") or _auto_detect_db_path()
    if not path:
        raise ValueError(
            "Things database not found. Set THINGS_DB_PATH to main.sqlite location."
        )
    if not Path(path).is_file():
        raise ValueError(f"Things database not found at: {path}")
    return path


def get_auth_token() -> str | None:
    """Resolve Things URL auth token: .env → env var → Things SQLite."""
    _ensure_env_loaded()
    token = os.environ.get("THINGS_AUTH_TOKEN", "").strip()
    if token:
        return token
    try:
        import things

        db_token = things.token(filepath=get_db_path())
        if db_token:
            return db_token.strip()
    except (ValueError, OSError):
        pass
    return None


def require_auth_token() -> str:
    token = get_auth_token()
    if not token:
        raise ValueError(
            "THINGS_AUTH_TOKEN is required for update operations. "
            "Set it in .env (project root) or Things → Settings → General → "
            "Things URLs → Manage."
        )
    return token


def get_url_bridge() -> str:
    _ensure_env_loaded()
    return os.environ.get("THINGS_URL_BRIDGE", "http://127.0.0.1:9876").rstrip("/")
