import sqlite3

from app.db import memories as memory_db


def list_memories(
    connection: sqlite3.Connection, user_id: int, idol_id: int
) -> list[dict]:
    return [
        dict(row) for row in memory_db.list_memories(connection, user_id, idol_id)
    ]


def delete_memory(
    connection: sqlite3.Connection, memory_id: int, user_id: int
) -> bool:
    return memory_db.delete_memory(connection, memory_id, user_id)
