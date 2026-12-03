
from core.app_manager import AppManager


_manager = AppManager()


def open_app(app_name):
    if not app_name:
        print("Мишган: Укажи название приложения.")
        return False

    success, message = _manager.launch_app(app_name)
    print(f"Мишган: {message}")

    return success
