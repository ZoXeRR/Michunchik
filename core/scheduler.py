from concurrent.futures import ThreadPoolExecutor

from apscheduler.schedulers.background import BackgroundScheduler


class ReminderScheduler:
    """Проверяет напоминания и отдельно отправляет уведомления."""

    def __init__(
        self,
        reminder_manager,
        notify_callback,
        check_interval=2,
    ):
        self.reminder_manager = reminder_manager
        self.notify_callback = notify_callback
        self.check_interval = check_interval

        self.scheduler = BackgroundScheduler()

        # Отдельный поток для последовательного озвучивания.
        self.notification_executor = ThreadPoolExecutor(
            max_workers=1
        )

    def start(self):
        """Запускает периодическую проверку."""

        if self.scheduler.running:
            return

        self.scheduler.start()

        self.scheduler.add_job(
            self.check_due_reminders,
            trigger="interval",
            seconds=self.check_interval,
            id="reminder_monitor",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        print("Wake Word: Планировщик напоминаний запущен.")

    def _send_notification(self, text):
        """Озвучивает уведомление в отдельном потоке."""

        try:
            self.notify_callback(text)

        except Exception as error:
            print(f"Wake Word: Ошибка уведомления: {error}")

    def check_due_reminders(self):
        """Проверяет наступившие напоминания."""

        try:
            reminders = self.reminder_manager.get_due_reminders()

            for reminder_id, text, remind_at in reminders:

                completed = self.reminder_manager.complete_reminder(
                    reminder_id
                )

                if not completed:
                    continue

                self.notification_executor.submit(
                    self._send_notification,
                    f"Напоминание! {text}",
                )

        except Exception as error:
            print(
                f"Wake Word: Ошибка проверки напоминаний: {error}"
            )

    def shutdown(self):
        """Останавливает планировщик."""

        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

        self.notification_executor.shutdown(wait=False)

        print("Wake Word: Планировщик остановлен.")