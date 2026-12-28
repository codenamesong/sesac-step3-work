import sqlite3


def list_schedules(
    connection: sqlite3.Connection, idol_id: int, month: str | None
) -> list[sqlite3.Row]:
    if month is None:
        return connection.execute(
            """
            SELECT schedule_number AS schedule_id, idol_number AS idol_id,
                   title, kind, starts_at
            FROM schedules
            WHERE idol_number = ?
            ORDER BY starts_at
            """,
            (idol_id,),
        ).fetchall()

    return connection.execute(
        """
        SELECT schedule_number AS schedule_id, idol_number AS idol_id,
               title, kind, starts_at
        FROM schedules
        WHERE idol_number = ? AND substr(starts_at, 1, 7) = ?
        ORDER BY starts_at
        """,
        (idol_id, month),
    ).fetchall()


def create_schedule(
    connection: sqlite3.Connection,
    idol_id: int,
    title: str,
    kind: str,
    starts_at: str,
) -> sqlite3.Row:
    cursor = connection.execute(
        """
        INSERT INTO schedules (idol_number, title, kind, starts_at)
        VALUES (?, ?, ?, ?)
        """,
        (idol_id, title, kind, starts_at),
    )
    connection.commit()
    return connection.execute(
        """
        SELECT schedule_number AS schedule_id, idol_number AS idol_id,
               title, kind, starts_at
        FROM schedules
        WHERE schedule_number = ?
        """,
        (cursor.lastrowid,),
    ).fetchone()
