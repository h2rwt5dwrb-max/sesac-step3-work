import sqlite3


def reserve(connection: sqlite3.Connection, request_id: str, user_id: int, day: str, now: int) -> bool:
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("DELETE FROM photo_requests WHERE status = 'pending' AND created_at < ?", (now - 600,))
        count = connection.execute(
            "SELECT COUNT(*) FROM photo_requests WHERE user_id = ? AND day = ?", (user_id, day)
        ).fetchone()[0]
        if count >= 3:
            connection.rollback()
            return False
        connection.execute(
            "INSERT INTO photo_requests VALUES (?, ?, ?, 'pending', ?)", (request_id, user_id, day, now)
        )
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise


def complete(connection: sqlite3.Connection, request_id: str):
    with connection:
        connection.execute("UPDATE photo_requests SET status = 'complete' WHERE request_id = ?", (request_id,))


def release(connection: sqlite3.Connection, request_id: str):
    with connection:
        connection.execute("DELETE FROM photo_requests WHERE request_id = ? AND status = 'pending'", (request_id,))
