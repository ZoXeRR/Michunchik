import os
import json
import platform
import shutil
from core.paths import CONFIG_DIR, PROJECT_DIR, create_user_directories
import subprocess
from pathlib import Path


APPS_CONFIG = CONFIG_DIR / "apps.json"


class AppManager:
    """Управление белым списком приложений."""

    def __init__(self):
        self.system = platform.system().lower()
        self._ensure_config()

    
    def find_start_menu_apps(self):
        """Ищет ярлыки приложений в меню Пуск Windows."""

        if self.system != "windows":
            return []

        folders = [
            Path(os.environ.get("APPDATA", ""))
            / "Microsoft/Windows/Start Menu/Programs",

            Path(os.environ.get("PROGRAMDATA", ""))
            / "Microsoft/Windows/Start Menu/Programs",
        ]

        found = []

        for folder in folders:
            if not folder.is_dir():
                continue

            for shortcut in folder.rglob("*.lnk"):
                found.append({
                    "name": shortcut.stem,
                    "path": str(shortcut.resolve()),
                })

        # Убираем дубликаты по пути.
        unique = {
            item["path"].lower(): item
            for item in found
        }

        return sorted(
            unique.values(),
            key=lambda item: item["name"].lower(),
        )

    def add_app_from_start_menu(self, name):
        """Добавляет приложение по названию ярлыка из меню Пуск."""

        apps = self.find_start_menu_apps()
        query = name.strip().lower()

        if not query:
            return False, "Не указано название приложения."

        matches = [
            app for app in apps
            if app["name"].lower() == query
        ]

        if not matches:
            matches = [
                app for app in apps
                if query in app["name"].lower()
            ]

        if not matches:
            return False, (
                f"Приложение «{name}» не найдено в меню Пуск."
            )

        if len(matches) > 1:
            names = ", ".join(
                app["name"] for app in matches[:10]
            )
            return False, (
                f"Найдено несколько совпадений: {names}. "
                "Уточни название."
            )

        selected = matches[0]

        data = self._load()

        if self.system not in data:
            data[self.system] = {}

        data[self.system][selected["name"].lower()] = [
            selected["path"]
        ]

        self._save(data)

        return True, (
            f"Приложение «{selected['name']}» "
            "добавлено из меню Пуск."
        )

    def add_app_interactive(self, default_name=None):
        """Добавляет приложение через окно выбора файла Windows."""

        import tkinter as tk
        from tkinter import filedialog, simpledialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

        try:
            file_path = filedialog.askopenfilename(
                title="Выбери приложение для Мишган",
                filetypes=[
                    ("Исполняемые файлы", "*.exe *.com"),
                    ("Все файлы", "*.*"),
                ],
            )

            if not file_path:
                return False, "Добавление приложения отменено."

            name = simpledialog.askstring(
                "Название приложения",
                "Как назвать это приложение в Мишган?",
                initialvalue=default_name or Path(file_path).stem,
                parent=root,
            )

            if not name or not name.strip():
                return False, "Название приложения не указано."

            return self.add_app(name, file_path)

        finally:
            root.destroy()


    def _ensure_config(self):
        create_user_directories()

        if not APPS_CONFIG.exists():
            old_config = PROJECT_DIR / "config" / "apps.json"

            if old_config.exists():
                shutil.copy2(old_config, APPS_CONFIG)
            else:
                APPS_CONFIG.write_text(
                    json.dumps({}, ensure_ascii=False, indent=4),
                    encoding="utf-8",
                )

    def _load(self):
        try:
            with APPS_CONFIG.open("r", encoding="utf-8") as file:
                data = json.load(file)

            return data if isinstance(data, dict) else {}

        except (OSError, json.JSONDecodeError):
            return {}

    def _save(self, data):
        with APPS_CONFIG.open("w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=4,
            )

    def _get_executable(self, path):
        """Проверяет путь и возвращает исполняемый файл."""

        path = path.strip().strip('"').strip("'")

        if not path:
            return None

        candidate = Path(path).expanduser()

        if candidate.is_absolute() and candidate.is_file():
            if candidate.suffix.lower() in {".exe", ".com"}:
                return str(candidate.resolve())

        # Позволяет добавлять программы, доступные через PATH.
        found = shutil.which(path)

        if found:
            return found

        return None

    def add_app(self, name, path):
        """Добавляет приложение в белый список."""

        name = name.strip()
        executable = self._get_executable(path)

        if not name:
            return False, "Не указано название приложения."

        if not executable:
            return False, (
                "Не удалось найти исполняемый файл. "
                "Проверь путь к EXE-файлу."
            )

        data = self._load()

        if self.system not in data:
            data[self.system] = {}

        apps = data[self.system]

        if not isinstance(apps, dict):
            apps = {}
            data[self.system] = apps

        apps[name.lower()] = [executable]

        self._save(data)

        return True, f"Приложение «{name}» добавлено."

    def remove_app(self, name):
        """Удаляет приложение из белого списка."""

        data = self._load()
        apps = data.get(self.system, {})

        if not isinstance(apps, dict):
            return False

        key = name.strip().lower()

        if key not in apps:
            return False

        del apps[key]
        self._save(data)

        return True

    def list_apps(self):
        """Возвращает список приложений."""

        data = self._load()
        apps = data.get(self.system, {})

        if not isinstance(apps, dict):
            return {}

        return apps.copy()

        
    def launch_app(self, name):
        """Запускает приложение из белого списка."""

        apps = self.list_apps()
        command = apps.get(name.strip().lower())

        if (
            not isinstance(command, list)
            or not command
            or not all(isinstance(part, str) for part in command)
        ):
            return False, "Приложение отсутствует в белом списке."

        try:
            executable = command[0]

            if (
                self.system == "windows"
                and executable.lower().endswith(".lnk")
            ):
                shortcut = Path(executable)

                if not shortcut.is_file():
                    return False, "Ярлык приложения больше не существует."

                os.startfile(str(shortcut))

            else:
                subprocess.Popen(command)

            return True, f"Запускаю приложение «{name}»."

        except OSError as error:
            return False, f"Не удалось запустить приложение: {error}"

