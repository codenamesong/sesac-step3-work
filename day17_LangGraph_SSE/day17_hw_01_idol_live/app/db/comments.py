import sqlite3


def list_comments(connection: sqlite3.Connection, post_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT c.comment_id, c.post_id, c.author_type,
               CASE WHEN c.author_type = 'idol' THEN i.name ELSE u.nickname END AS author_name,
               c.content, c.photo_url, c.parent_comment_id
        FROM comments AS c
        JOIN posts AS p ON p.post_id = c.post_id
        JOIN idols AS i ON i.idol_number = p.idol_number
        LEFT JOIN users AS u ON u.user_id = c.user_id
        WHERE c.post_id = ?
        ORDER BY c.comment_id
        """,
        (post_id,),
    ).fetchall()


def get_comment(connection: sqlite3.Connection, comment_id: int) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT comment_id, post_id FROM comments WHERE comment_id = ?",
        (comment_id,),
    ).fetchone()


def count_idol_comments(connection: sqlite3.Connection, post_id: int) -> int:
    return connection.execute(
        "SELECT COUNT(*) FROM comments WHERE post_id = ? AND author_type = 'idol'",
        (post_id,),
    ).fetchone()[0]


def count_daily_photos(connection: sqlite3.Connection, user_id: int, day: str) -> int:
    return connection.execute(
        """
        SELECT COUNT(*) FROM comments
        WHERE recipient_user_id = ? AND photo_url IS NOT NULL
          AND substr(created_at, 1, 10) = ?
        """,
        (user_id, day),
    ).fetchone()[0]


def create_comment(
    connection: sqlite3.Connection, post_id: int, author_type: str,
    user_id: int | None, recipient_user_id: int | None, content: str,
    photo_url: str | None, parent_comment_id: int | None, created_at: str,
) -> int:
    return connection.execute(
        """
        INSERT INTO comments (
            post_id, author_type, user_id, recipient_user_id, content,
            photo_url, parent_comment_id, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (post_id, author_type, user_id, recipient_user_id, content,
         photo_url, parent_comment_id, created_at),
    ).lastrowid
