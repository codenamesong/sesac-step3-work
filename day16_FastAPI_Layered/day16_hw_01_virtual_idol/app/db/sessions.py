import sqlite3


def create_session(
    connection: sqlite3.Connection, token_hash: str, user_id: int, expires_at: str
) -> None:
    connection.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
        (token_hash, user_id, expires_at),
    )
    connection.commit()


def get_active_session(
    connection: sqlite3.Connection, token_hash: str, now: str
) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT user_id
        FROM sessions
        WHERE token_hash = ? AND expires_at > ?
        """,
        (token_hash, now),
    ).fetchone()
