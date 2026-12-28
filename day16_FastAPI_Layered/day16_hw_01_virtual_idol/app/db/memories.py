import sqlite3


def list_for_user(connection: sqlite3.Connection, user_id: int):
    return connection.execute(
        "SELECT memory_id, idol_number, content, created_at FROM memories WHERE user_id = ? ORDER BY memory_id",
        (user_id,),
    ).fetchall()


def delete_for_user(connection: sqlite3.Connection, user_id: int, memory_id: int) -> bool:
    with connection:
        cursor = connection.execute("DELETE FROM memories WHERE memory_id = ? AND user_id = ?", (memory_id, user_id))
    return cursor.rowcount > 0
