from collections.abc import Iterator
import sqlite3

from app.db.connection import connect_db


def get_db() -> Iterator[sqlite3.Connection]:
    connection = connect_db()
    try:
        yield connection
    finally:
        connection.close()
