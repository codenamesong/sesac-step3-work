import sqlite3

from app.db import schedules as schedule_db


def list_schedules(
    connection: sqlite3.Connection, idol_id: int, month: str | None
) -> list[dict]:
    return [dict(row) for row in schedule_db.list_schedules(connection, idol_id, month)]
