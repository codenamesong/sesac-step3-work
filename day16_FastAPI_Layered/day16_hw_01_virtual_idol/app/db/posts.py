import sqlite3


def list_posts(connection: sqlite3.Connection, idol_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT p.post_id, p.idol_number AS idol_id, p.user_id AS author_user_id,
               u.nickname AS author_nickname,
               p.content, p.created_at, c.comment_id, c.content AS idol_content,
               c.photo_url
        FROM posts AS p
        JOIN users AS u ON u.user_id = p.user_id
        LEFT JOIN comments AS c ON c.comment_id = (
            SELECT comment_id FROM comments
            WHERE post_id = p.post_id AND author_type = 'idol'
              AND parent_comment_id IS NULL
            ORDER BY comment_id LIMIT 1
        )
        WHERE p.idol_number = ?
        ORDER BY p.created_at DESC, p.post_id DESC
        """,
        (idol_id,),
    ).fetchall()


def get_post(connection: sqlite3.Connection, post_id: int) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT p.post_id, p.idol_number AS idol_id, p.user_id,
               p.content, u.nickname AS author_nickname
        FROM posts AS p JOIN users AS u ON u.user_id = p.user_id
        WHERE p.post_id = ?
        """,
        (post_id,),
    ).fetchone()


def create_post(
    connection: sqlite3.Connection, idol_id: int, user_id: int,
    content: str, created_at: str,
) -> int:
    return connection.execute(
        "INSERT INTO posts (idol_number, user_id, content, created_at) VALUES (?, ?, ?, ?)",
        (idol_id, user_id, content, created_at),
    ).lastrowid


def delete_post(connection: sqlite3.Connection, post_id: int) -> None:
    connection.execute("DELETE FROM comments WHERE post_id = ?", (post_id,))
    connection.execute("DELETE FROM posts WHERE post_id = ?", (post_id,))
