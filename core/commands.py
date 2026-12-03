from core.llm import LocalLLM
import dateparser
import re
from datetime import datetime, timedelta
from core.app_manager import AppManager
NUMBER_WORDS = {
    "ноль": 0,
    "один": 1,
    "одна": 1,
    "одно": 1,
    "одну": 1,
    "два": 2,
    "две": 2,
    "три": 3,
    "четыре": 4,
    "пять": 5,
    "шесть": 6,
    "семь": 7,
    "восемь": 8,
    "девять": 9,
    "десять": 10,
    "одиннадцать": 11,
    "двенадцать": 12,
    "тринадцать": 13,
    "четырнадцать": 14,
    "пятнадцать": 15,
    "шестнадцать": 16,
    "семнадцать": 17,
    "восемнадцать": 18,
    "девятнадцать": 19,
    "двадцать": 20,
    "тридцать": 30,
    "сорок": 40,
    "пятьдесят": 50,
    "шестьдесят": 60,
}


def parse_number(value):
    """Преобразует цифры или русские числительные в число."""

    value = value.lower().strip()

    if value.isdigit():
        return int(value)

    if value in NUMBER_WORDS:
        return NUMBER_WORDS[value]

    parts = value.split()

    if len(parts) == 2:
        first = NUMBER_WORDS.get(parts[0])
        second = NUMBER_WORDS.get(parts[1])

        if first is not None and second is not None:
            return first + second

    return None


from core.apps import open_app
from core.utils import (
    get_current_time,
    open_website,
    
    show_help,
)


class CommandHandler:
    """Сопоставляет команды пользователя с действиями помощника."""

    TOOLS = [
        {
            "type": "function",
            "function": {
                "name": "open_app",
                "description": (
                    "Открывает приложение из белого списка Мишгана. "
                    "Используй, когда пользователь хочет запустить, включить "
                    "или открыть установленную программу. "
                    "Например: открой браузер, запусти Telegram, "
                    "мне нужен калькулятор."
),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Название приложения."
                        }
                    },
                    "required": ["name"]
                }
            }
        },
        {
    "type": "function",
    "function": {
        "name": "create_reminder",
        "description": (
            "Создаёт напоминание на указанную дату и время. "
            "Используй, когда пользователь просит напомнить "
            "о чём-либо или не забыть выполнить задачу. "
            "Извлеки время из фразы пользователя и передай "
            "его в параметр date_time. "
            "Поддерживаются относительные даты и конкретные даты. "
            "Например: «завтра в 18:00», «через два дня», "
            "«в пятницу в 9 утра», «через 30 минут». "
            "Не придумывай дату или время, которых пользователь "
            "не указывал."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "date_time": {
                    "type": "string",
                    "description": (
                        "Дата и время напоминания на русском языке. "
                        "Например: завтра в 18:00."
                    )
                },
                "text": {
                    "type": "string",
                    "description": "Текст напоминания."
                }
            },
            "required": ["date_time", "text"]
        }
    }
},
        {
            "type": "function",
            "function": {
                "name": "list_reminders",
                "description": (
    "Показывает все активные напоминания пользователя. "
    "Используй, когда пользователь спрашивает, что ему нужно сделать, "
    "что запланировано или какие напоминания у него есть."
),
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_current_time",
                "description": (
    "Возвращает текущие дату и время. "
    "Используй, когда пользователь спрашивает, который час, "
    "сколько сейчас времени или какая сегодня дата."
),
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "list_apps",
                "description": (
    "Показывает список приложений, добавленных в Мишгана. "
    "Используй, когда пользователь спрашивает, какие программы "
    "ему доступны для запуска."
),
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        },
                {
            "type": "function",
            "function": {
                "name": "open_website",
                "description": (
                    "Открывает сайт в браузере пользователя. "
                    "Используй, когда пользователь просит зайти "
                    "на сайт, открыть страницу или перейти в интернет. "
                    "Например: открой YouTube, зайди на GitHub, "
                    "перейди на сайт Google."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "Адрес сайта или его домен."
                        }
                    },
                    "required": ["url"]
                }
            }
        },
            {
            "type": "function",
            "function": {
                "name": "delete_reminder",
                "description": (
                    "Удаляет активное напоминание. "
                    "Если пользователь называет напоминание по содержанию, "
                    "сначала вызови list_reminders, найди подходящий номер "
                    "и только после этого вызови delete_reminder. "
                    "Если подходящих напоминаний несколько, "
                    "попроси пользователя уточнить."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "reminder_id": {
                            "type": "integer",
                            "description": "Номер напоминания."
                        }
                    },
                    "required": ["reminder_id"]
                }
            }
        }
    ]
    


    def __init__(self, reminder_manager):
        self.reminder_manager = reminder_manager
        
        self.app_manager = AppManager()
        self.llm = LocalLLM()

    def handle(self, raw_command):
        command = raw_command.strip()
        normalized = command.lower()

        if normalized in {"привет", "здравствуй", "здравствуйте"}:
            return "Привет! Чем могу помочь?", True

        elif normalized in {
            "найди приложения",
            "найди установленные приложения",
            "покажи найденные приложения",
            "найди приложение",
            "найди установленные приложение",
            "покажи найденные приложение",
        }:
            return self._find_apps(), True

        elif normalized.startswith("добавь найденное приложение "):
            name = command[len("добавь найденное приложение "):].strip()

            success, message = (
                self.app_manager.add_app_from_start_menu(name)
            )

            return message, True

        elif normalized in {"время", "сколько времени", "который час"}:
            return f"Сейчас {get_current_time()}.", True

        elif normalized in {"помощь", "команды", "help"}:
            show_help()
            return "Список доступных команд выведен на экран.", True

        elif normalized in {
            "выход",
            "выйти",
            "стоп",
            "завершить работу",
            "exit",
            "хватит",
            "мишаня хватит",
        }:
            return "До встречи!", False

        
        elif normalized.startswith("сайт "):
            website = command[5:].strip()
            open_website(website)
            return f"Открываю сайт {website}.", True

        elif normalized.startswith("открой сайт "):
            website = command[len("открой сайт "):].strip()
            open_website(website)
            return f"Открываю сайт {website}.", True

        elif normalized.startswith("открой приложение "):
            app = command[len("открой приложение "):].strip()
            open_app(app)
            return f"Пытаюсь открыть приложение {app}.", True

        

        

        elif normalized in {
            "напоминания",
            "покажи напоминания",
            "список напоминаний",
        }:
            return self._list_reminders(), True

        elif normalized.startswith("удали напоминание "):
            return self._delete_reminder(command), True
        
        elif normalized in {
            "покажи мои приложения",
            "список приложений",
            "мои приложения",
        }:
            return self._list_apps(), True

        elif normalized == "добавь приложение":
            success, message = self.app_manager.add_app_interactive()
            return message, True

        elif normalized.startswith("добавь приложение "):
            return self._add_app(command), True

        elif normalized.startswith("удали приложение "):
                return self._remove_app(command), True


        else:
            return self.llm.ask(
                command,
                tools=self.TOOLS,
                tool_handler=self.execute_tool,
            ), True


    def _list_apps(self):
        """Возвращает список доступных приложений."""

        try:
            apps = self.app_manager.list_apps()

            if not apps:
                return "УСПЕХ: Белый список приложений пуст."

            names = [name for name in apps]

            return "УСПЕХ: В белом списке: " + ", ".join(names)

        except Exception as error:
            return f"ОШИБКА: Не удалось получить список приложений: {error}"

    
    def _find_apps(self):
        apps = self.app_manager.find_start_menu_apps()

        if not apps:
            print("Мишган: Приложения в меню Пуск не найдены.")
            return "Поиск завершён. Приложения не найдены."

        names = [app["name"] for app in apps]

        print("\n========== НАЙДЕННЫЕ ПРИЛОЖЕНИЯ ==========")

        for index, name in enumerate(names, start=1):
            print(f"{index}. {name}")

        print("==========================================\n")

        return (
            f"Поиск завершён. Найдено приложений: {len(names)}. "
            "Полный список выведен на экран."
        )


    def _add_app(self, command):
        prefix = "добавь приложение "
        content = command[len(prefix):].strip()

        separator = " по пути "

        if separator not in content.lower():
            success, message = (
                self.app_manager.add_app_interactive(
                    default_name=content
                )
            )
            return message

        position = content.lower().find(separator)

        name = content[:position].strip()
        path = content[position + len(separator):].strip()

        if not name or not path:
            return "Необходимо указать название приложения и путь."

        success, message = self.app_manager.add_app(name, path)

        return message


    def _remove_app(self, command):
        prefix = "удали приложение "
        name = command[len(prefix):].strip()

        if not name:
            return "Укажи название приложения."

        if self.app_manager.remove_app(name):
            return f"Приложение «{name}» удалено из белого списка."

        return "Такого приложения нет в белом списке."

        
    def _create_reminder(self, date_time_text, reminder_text):
    #"""Создаёт напоминание по текстовому описанию даты и времени."""

        now = datetime.now()

        remind_at = dateparser.parse(
            date_time_text,
            languages=["ru"],
            settings={
                "RELATIVE_BASE": now,
                "PREFER_DATES_FROM": "future",
                "DATE_ORDER": "DMY",
            },
        )

        if remind_at is None:
            return "Не удалось определить дату и время напоминания."

        if remind_at <= now:
            return "Указанное время уже прошло. Выбери будущее время."

        return self._save_reminder(remind_at, reminder_text)


    def _save_reminder(self, remind_at, reminder_text):
        """Сохраняет напоминание в базе данных."""

        try:
            reminder_id = self.reminder_manager.add_reminder(
                reminder_text,
                remind_at,
            )

            if not reminder_id:
                return "ОШИБКА: Не удалось сохранить напоминание."

            return (
                f"УСПЕХ: Напоминание номер {reminder_id} создано. "
                f"Я напомню: {reminder_text}. "
                f"Дата и время: {remind_at.strftime('%d.%m.%Y %H:%M')}."
            )

        except Exception as error:
            return f"ОШИБКА: Не удалось сохранить напоминание: {error}"


    def _list_reminders(self):
        """Возвращает список активных напоминаний."""

        try:
            reminders = self.reminder_manager.get_active_reminders()

            if not reminders:
                return "УСПЕХ: Активных напоминаний нет."

            result = ["Твои напоминания:"]

            for reminder_id, text, remind_at in reminders:
                date = datetime.fromisoformat(remind_at)

                result.append(
                    f"Номер {reminder_id}: {text}. "
                    f"Время: {date.strftime('%d.%m.%Y %H:%M')}."
                )

            return "УСПЕХ: " + " ".join(result)

        except Exception as error:
            return f"ОШИБКА: Не удалось получить напоминания: {error}"

    def _delete_reminder(self, command):
        match = re.search(r"удали напоминание\s+(\d+)", command, re.IGNORECASE)

        if not match:
            return "Укажи номер напоминания."

        reminder_id = int(match.group(1))

        deleted = self.reminder_manager.delete_reminder(reminder_id)

        if not deleted:
            return "Напоминание с таким номером не найдено."

        

        return f"Напоминание номер {reminder_id} удалено."
    
    def execute_tool(self, name, arguments):
        """Выполняет только разрешённые функции."""

        if not isinstance(arguments, dict):
            return "Некорректные параметры функции."

        if name == "open_app":
            app_name = arguments.get("name")

            if not isinstance(app_name, str) or not app_name.strip():
                return "Не указано название приложения."

            success, message = self.app_manager.launch_app(app_name)

            if success:
                return f"УСПЕХ: {message}"

            return f"ОШИБКА: {message}. Приложение не запущено."

        elif name == "create_reminder":
            date_time_text = arguments.get("date_time")
            reminder_text = arguments.get("text")

            if (
                not isinstance(reminder_text, str)
                or not reminder_text.strip()
            ):
                return "Не указан текст напоминания."

            reminder_text = reminder_text.strip()

            # Новый формат: конкретная дата или относительное время
            if isinstance(date_time_text, str) and date_time_text.strip():
                return self._create_reminder(
                    date_time_text.strip(),
                    reminder_text,
                )

            # Поддержка старого формата для совместимости
            minutes = arguments.get("minutes")

            if (
                isinstance(minutes, int)
                and not isinstance(minutes, bool)
                and 1 <= minutes <= 10080
            ):
                remind_at = datetime.now() + timedelta(minutes=minutes)

                return self._save_reminder(
                    remind_at,
                    reminder_text,
                )

            return "Не удалось определить дату и время напоминания."

        elif name == "list_reminders":
            return self._list_reminders()

        elif name == "get_current_time":
            try:
                return f"УСПЕХ: Сейчас {get_current_time()}."
            except Exception as error:
                return f"ОШИБКА: Не удалось получить время: {error}"

        elif name == "list_apps":
            return self._list_apps()
        elif name == "open_website":
            url = arguments.get("url")

            if not isinstance(url, str) or not url.strip():
                return "ОШИБКА: Не указан адрес сайта."

            try:
                open_website(url.strip())
                return f"УСПЕХ: Сайт {url.strip()} открыт в браузере."
            except Exception as error:
                return f"ОШИБКА: Не удалось открыть сайт: {error}"

        elif name == "delete_reminder":
            reminder_id = arguments.get("reminder_id")

            if (
                isinstance(reminder_id, bool)
                or not isinstance(reminder_id, int)
                or reminder_id <= 0
            ):
                return "ОШИБКА: Некорректный номер напоминания."

            try:
                deleted = self.reminder_manager.delete_reminder(
                    reminder_id
                )

                if deleted:
                    return (
                        f"УСПЕХ: Напоминание номер "
                        f"{reminder_id} удалено."
                    )

                return (
                    f"ОШИБКА: Напоминание номер "
                    f"{reminder_id} не найдено."
                )

            except Exception as error:
                return f"ОШИБКА: Не удалось удалить напоминание: {error}"
        return "Эта функция не разрешена."

