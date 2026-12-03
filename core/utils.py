from datetime import datetime
from urllib.parse import urlparse
import webbrowser


def get_current_time():
    return datetime.now().strftime("%d.%m.%Y, %H:%M:%S")


def open_website(address):
    if not address:
        print("Мишган: Укажи адрес сайта.")
        return

    url = address.strip()
    if "://" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        print("Мишган: Некорректный адрес сайта.")
        return

    try:
        if webbrowser.open(url):
            print(f"Мишган: Открываю {url}")
        else:
            print("Мишган: Не удалось передать адрес браузеру.")
    except Exception as error:
        print(f"Мишган: Ошибка открытия сайта: {error}")




def show_help():
    print("""
Доступные голосовые или текстовые команды:
  привет
  время
  покажи мои приложения
  добавь приложение Discord по пути C:\путь\к\Discord.exe
  удали приложение Discord
  напомни через 5 минут проверить почту
  напоминания
  удали напоминание 1
  открой браузер
  сайт wikipedia.org
  открой сайт github.com
  открой приложение калькулятор
  помощь
  выход
""")
