import sqlite3
from datetime import datetime

from app.db import idols as idol_db
from app.db import schedules as schedule_db


class IdolNotFoundError(Exception):
    pass


class InvalidScheduleTimeError(Exception):
    pass


class DuplicateScheduleTimeError(Exception):
    pass


def list_schedules(
    connection: sqlite3.Connection, idol_id: int, month: str | None
) -> list[dict]:
    return [dict(row) for row in schedule_db.list_schedules(connection, idol_id, month)]


def create_schedule(
    connection: sqlite3.Connection,
    idol_id: int,
    title: str,
    kind: str,
    starts_at: str,
) -> dict:
    if idol_db.get_idol(connection, idol_id) is None:
        raise IdolNotFoundError

    try:
        parsed_time = datetime.strptime(starts_at, "%Y-%m-%dT%H:%M")
    except ValueError as error:
        raise InvalidScheduleTimeError from error
    if parsed_time.strftime("%Y-%m-%dT%H:%M") != starts_at:
        raise InvalidScheduleTimeError

    try:
        schedule = schedule_db.create_schedule(
            connection, idol_id, title, kind, starts_at
        )
    except sqlite3.IntegrityError as error:
        raise DuplicateScheduleTimeError from error
    return dict(schedule)
