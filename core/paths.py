import os
import sys
from pathlib import Path


def get_project_dir():
    """Возвращает расположение программы."""

    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parent.parent


def get_user_data_dir():
    """Возвращает директорию пользовательских данных."""

    local_app_data = os.getenv("LOCALAPPDATA")

    if local_app_data:
        base_dir = Path(local_app_data)
    else:
        base_dir = Path.home() / "AppData" / "Local"

    return base_dir / "Mishgan"


PROJECT_DIR = get_project_dir()
USER_DATA_DIR = get_user_data_dir()

CONFIG_DIR = USER_DATA_DIR / "config"
DATA_DIR = USER_DATA_DIR / "data"
MODELS_DIR = USER_DATA_DIR / "models"

WHISPER_MODELS_DIR = MODELS_DIR / "whisper"
VOSK_MODELS_DIR = (
    Path(os.getenv("LOCALAPPDATA", "C:/MishganData"))
    / "Mishgan"
    / "models"
    / "vosk"
)


def create_user_directories():
    """Создаёт необходимые пользовательские директории."""

    directories = [
        CONFIG_DIR,
        DATA_DIR,
        MODELS_DIR,
        WHISPER_MODELS_DIR,
        VOSK_MODELS_DIR,
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)