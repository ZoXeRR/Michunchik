import shutil

from core.paths import DATA_DIR, PROJECT_DIR, create_user_directories
import sqlite3
from datetime import datetime


class ReminderManager:
    """Управление напоминаниями через SQLite."""

    def __init__(self):
        create_user_directories()

        self.db_path = DATA_DIR / "reminders.db"

        old_db_path = PROJECT_DIR / "data" / "reminders.db"

        if not self.db_path.exists() and old_db_path.exists():
            shutil.copy2(old_db_path, self.db_path)

        self.db_path = str(self.db_path)

        self._create_table()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _create_table(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    remind_at TEXT NOT NULL,
                    completed INTEGER DEFAULT 0
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_reminders_due
                ON reminders (completed, remind_at)
            """)

    def add_reminder(self, text, remind_at):
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO reminders (text, remind_at)
                VALUES (?, ?)
                """,
                (text, remind_at.isoformat()),
            )

            return cursor.lastrowid

    def get_active_reminders(self):
        with self._connect() as connection:
            cursor = connection.execute("""
                SELECT id, text, remind_at
                FROM reminders
                WHERE completed = 0
                ORDER BY remind_at
            """)

            return cursor.fetchall()
    def get_due_reminders(self):
        """Возвращает только напоминания, время которых наступило."""

        now = datetime.now().isoformat()

        with self._connect() as connection:
            cursor = connection.execute(
                """
                SELECT id, text, remind_at
                FROM reminders
                WHERE completed = 0 AND remind_at <= ?
                ORDER BY remind_at
                """,
                (now,),
            )

            return cursor.fetchall()

    def get_reminder(self, reminder_id):
        with self._connect() as connection:
            cursor = connection.execute(
                """
                SELECT id, text, remind_at
                FROM reminders
                WHERE id = ? AND completed = 0
                """,
                (reminder_id,),
            )

            return cursor.fetchone()

    def complete_reminder(self, reminder_id):
        """Завершает напоминание, если оно ещё активно."""

        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE reminders
                SET completed = 1
                WHERE id = ? AND completed = 0
                """,
                (reminder_id,),
            )

            return cursor.rowcount > 0

    def delete_reminder(self, reminder_id):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM reminders WHERE id = ?",
                (reminder_id,),
            )

            return cursor.rowcount > 0
