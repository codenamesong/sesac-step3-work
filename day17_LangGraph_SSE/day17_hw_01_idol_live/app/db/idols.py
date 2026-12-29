import sqlite3


def list_idols(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT idol_number AS idol_id, name, image
        FROM idols
        ORDER BY idol_number
        """
    ).fetchall()


def get_idol(connection: sqlite3.Connection, idol_id: int) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT idol_number AS idol_id, name, image, age, personality,
               speaking_style, world, look, likes, catchphrase
        FROM idols
        WHERE idol_number = ?
        """,
        (idol_id,),
    ).fetchone()
