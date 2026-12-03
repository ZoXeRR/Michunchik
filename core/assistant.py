
from threading import Lock

from core.commands import CommandHandler
from core.speech import SpeechRecognizer
from core.speech_output import SpeechOutput
from core.reminders import ReminderManager



class Assistant:
    """Голосовой и текстовый помощник."""

    def __init__(self):
        self.handler = None
        
        self.recognizer = SpeechRecognizer()
        self.speaker = SpeechOutput()
        
        self.speech_lock = Lock()

        self.reminder_manager = ReminderManager()

        self.handler = CommandHandler(
            self.reminder_manager
        )

    
    def respond(self, text):
        """Выводит полный ответ и озвучивает только короткие сообщения."""

        print(f"\nМишган: {text}")

        max_speech_length = 70

        if len(text) > max_speech_length:
            speech_text = (
                "Ответ получен. Полный текст выведен на экран."
            )
        else:
            speech_text = text

        try:
            with self.speech_lock:
                self.speaker.speak(speech_text)

        except Exception as error:
            print(f"Мишган: Ошибка озвучивания: {error}")


    def notify(self, text):
        """Обрабатывает уведомления планировщика."""

        self.respond(text)

    def run(self):
        print("Мишган запускается...")


        print("Мишган запущен.")
        print("Говори команды. Для завершения скажи «выход».")

        try:
            while True:

                # Распознаём обычную голосовую команду
                command = self.recognizer.listen_and_recognize()

                if not command:
                    print(
                        "\nМишган: Три секунды тишины. "
                        "Возвращаюсь в режим ожидания."
                    )
                    break

                print(f"Ты: {command}")

                # Передаём команду обработчику
                response, should_continue = self.handler.handle(command)

                self.respond(response)

                # Завершаем основной процесс
                if not should_continue:
                    break

        except KeyboardInterrupt:
            print("\nМишган: Завершаю работу.")

        finally:
            
            print("Мишган завершил работу.")