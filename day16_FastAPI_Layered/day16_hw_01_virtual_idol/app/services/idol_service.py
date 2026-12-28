import json
import sqlite3

from app.db import idols as idol_db


def list_idols(connection: sqlite3.Connection) -> list[dict]:
    return [
        {
            "idol_id": row["idol_id"],
            "name": row["name"],
            "image_url": f"/profiles/{row['image']}",
        }
        for row in idol_db.list_idols(connection)
    ]


def get_idol(connection: sqlite3.Connection, idol_id: int) -> dict | None:
    row = idol_db.get_idol(connection, idol_id)
    if row is None:
        return None

    return {
        "idol_id": row["idol_id"],
        "name": row["name"],
        "age": row["age"],
        "personality": row["personality"],
        "speaking_style": row["speaking_style"],
        "world": row["world"],
        "look": row["look"],
        "likes": json.loads(row["likes"]),
        "catchphrase": row["catchphrase"],
        "image_url": f"/profiles/{row['image']}",
    }
