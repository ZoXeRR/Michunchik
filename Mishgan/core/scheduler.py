from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler


class ReminderScheduler:
    """Постоянно проверяет SQLite и отправляет уведомления."""

    def __init__(
        self,
        reminder_manager,
        notify_callback,
        check_interval=1,
    ):
        self.reminder_manager = reminder_manager
        self.notify_callback = notify_callback
        self.check_interval = check_interval

        self.scheduler = BackgroundScheduler()

    def start(self):
        """Запускает периодическую проверку напоминаний."""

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
            next_run_time=datetime.now(),
        )

        print("Wake Word: Планировщик напоминаний запущен.")

    def check_due_reminders(self):
        """Находит напоминания, время которых уже наступило."""

        reminders = self.reminder_manager.get_active_reminders()
        now = datetime.now()

        for reminder_id, text, remind_at in reminders:
            try:
                remind_at = datetime.fromisoformat(remind_at)
            except ValueError:
                print(
                    f"Ошибка даты напоминания №{reminder_id}."
                )
                continue

            if remind_at <= now:
                # Завершаем напоминание только один раз.
                completed = self.reminder_manager.complete_reminder(
                    reminder_id
                )

                if not completed:
                    continue

                try:
                    self.notify_callback(
                        f"Напоминание! {text}"
                    )
                except Exception as error:
                    print(
                        f"Ошибка уведомления №{reminder_id}: {error}"
                    )

    def shutdown(self):
        """Останавливает планировщик."""

        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            print("Wake Word: Планировщик остановлен.")