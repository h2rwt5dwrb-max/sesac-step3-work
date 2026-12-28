import sqlite3


def list_schedules(connection: sqlite3.Connection, idol_number: int | None, month: str | None):
    return connection.execute(
        """SELECT schedule_number AS schedule_id, idol_number, title, starts_at
           FROM schedules
           WHERE (? IS NULL OR idol_number = ?) AND (? IS NULL OR substr(starts_at, 1, 7) = ?)
           ORDER BY starts_at, schedule_number""",
        (idol_number, idol_number, month, month),
    ).fetchall()
