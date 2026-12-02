import json
import shutil
from core.settings import load_settings, save_settings
from core.paths import PROJECT_DIR, VOSK_MODELS_DIR
from core.assistant import Assistant
from pathlib import Path
from core.reminders import ReminderManager
from core.scheduler import ReminderScheduler
from core.speech_output import SpeechOutput
import sounddevice as sd
from vosk import Model, KaldiRecognizer


class WakeWordListener:
    """Постоянно ожидает ключевую фразу и запускает Мишган."""

    def __init__(
        self,
        model_path=None,
        sample_rate=16000,
        wake_words=None,
    ):
        self.sample_rate = sample_rate

        self.wake_words = wake_words or {
            "Мишган",
            "Мижган",
            "мишган",
            "мижган",
            "Миша",
            "Миш",
            "Мишаня"
        }
        # Независимая система напоминаний
        self.reminder_manager = ReminderManager()

        self.speaker = SpeechOutput()

        self.reminder_scheduler = ReminderScheduler(
            self.reminder_manager,
            self.notify,
        )
        self.project_dir = PROJECT_DIR
        self.main_path = self.project_dir / "main.py"

        if model_path is None:
            settings = load_settings()

            model_path = Path(settings["vosk_model_path"])

            # Проверяем старое расположение модели.
            if not model_path.exists():
                old_model_path = (
                    PROJECT_DIR
                    / "models"
                    / "vosk-model-small-ru"
                )

                if old_model_path.exists():
                    new_model_path = (
                        VOSK_MODELS_DIR
                        / "vosk-model-small-ru"
                    )

                    try:
                        if not new_model_path.exists():
                            shutil.copytree(
                                old_model_path,
                                new_model_path,
                            )

                        model_path = new_model_path

                        settings["vosk_model_path"] = str(model_path)
                        save_settings(settings)

                    except OSError as error:
                        print(
                            "Мишган: Не удалось перенести модель Vosk: "
                            f"{error}"
                        )

                        model_path = old_model_path

        self.model_path = Path(model_path)

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Не найдена модель Vosk: {self.model_path}"
            )

        

        print("Мишган: Загружаю модель активации...")

        self.model = Model(str(self.model_path))

        print("Мишган: Модуль активации готов.")
        print("Мишган: Подготавливаю основной помощник...")

        self.assistant = Assistant()

        print("Мишган: Основной помощник готов.")

    def notify(self, text):
        """Озвучивает уведомления планировщика."""

        print(f"\n{text}")

        try:
            self.speaker.speak(text)

        except Exception as error:
            print(
                f"Wake Word: Ошибка озвучивания уведомления: {error}"
            )

    def wait_for_activation(self):
        """Ожидает обнаружения команды активации или завершения."""

        recognizer = KaldiRecognizer(
            self.model,
            self.sample_rate,
        )

        print("\nWake Word: Ожидаю слово «Мишган»...")

        try:
            with sd.RawInputStream(
                samplerate=self.sample_rate,
                blocksize=4000,
                dtype="int16",
                channels=1,
            ) as stream:

                while True:
                    audio_data, overflowed = stream.read(4000)

                    if recognizer.AcceptWaveform(bytes(audio_data)):
                        result = json.loads(recognizer.Result())

                        recognized_text = (
                            result.get("text", "").lower()
                        )

                        if not recognized_text:
                            continue

                        words = recognized_text.split()

                        # Команда полного завершения
                        if (
                            "стоп" in words
                            
                        ):
                            print("Wake Word: Получена команда завершения.")
                            return "shutdown"

                        # Команда активации
                        if any(
                            word in self.wake_words
                            for word in words
                        ):
                            print(
                                "Wake Word: Команда активации обнаружена."
                            )
                            return "activate"

        except Exception as error:
            raise RuntimeError(
                f"Ошибка распознавания ключевой фразы: {error}"
            ) from error
        
    def launch_assistant(self):
    #"Активирует уже загруженный основной помощник."""

        print("Wake Word: Активирую Мишган...")

        try:
            self.assistant.run()

            print(
                "Wake Word: Мишган вернулся в режим ожидания."
            )

        except KeyboardInterrupt:
            print("\nWake Word: Завершаю работу.")
            raise

    def run_forever(self):
        """Запускает постоянное ожидание и планировщик."""

        print("\nWake Word запущен.")
        print("Скажи «Мишган» для активации.")
        print("Скажи «останови ожидание» для завершения.")

        # Запускаем планировщик независимо от основного Мишган
        self.reminder_scheduler.start()

        try:
            while True:

                result = self.wait_for_activation()

                if result == "shutdown":
                    print("Wake Word: Завершаю работу.")
                    break

                if result == "activate":
                    self.launch_assistant()

        except KeyboardInterrupt:
            print("\nWake Word: Работа завершена.")

        finally:
            self.reminder_scheduler.shutdown()

if __name__ == "__main__":
    listener = WakeWordListener()
    listener.run_forever()