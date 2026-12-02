import json

from core.paths import (
    USER_DATA_DIR,
    MODELS_DIR,
    VOSK_MODELS_DIR,
    create_user_directories,
)


SETTINGS_FILE = USER_DATA_DIR / "settings.json"


DEFAULT_SETTINGS = {
    "whisper_model": "small",

    "ollama_model": "qwen2.5:3b",
    "ollama_host": "http://localhost:11434",

    "vosk_model_path": str(
        VOSK_MODELS_DIR / "vosk-model-small-ru"
    ),

    "models_dir": str(MODELS_DIR),
}


def load_settings():
    """Загружает настройки или создаёт настройки по умолчанию."""

    create_user_directories()

    if not SETTINGS_FILE.exists():
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()

    try:
        with SETTINGS_FILE.open("r", encoding="utf-8") as file:
            settings = json.load(file)

        if not isinstance(settings, dict):
            raise ValueError("Некорректный формат настроек.")

        result = DEFAULT_SETTINGS.copy()
        result.update(settings)

        return result

    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Мишган: Ошибка загрузки настроек: {error}")
        print("Мишган: Использую настройки по умолчанию.")

        return DEFAULT_SETTINGS.copy()


def save_settings(settings):
    """Сохраняет настройки в JSON."""

    create_user_directories()

    with SETTINGS_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            settings,
            file,
            ensure_ascii=False,
            indent=4,
        )