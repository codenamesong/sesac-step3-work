import json
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "idol.db"
DATA_PATH = PROJECT_ROOT / "data"


def connect_db() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    connection = connect_db()
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS idols (
                idol_number INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                image TEXT NOT NULL,
                age INTEGER NOT NULL,
                personality TEXT NOT NULL,
                speaking_style TEXT NOT NULL,
                world TEXT NOT NULL,
                look TEXT NOT NULL,
                likes TEXT NOT NULL,
                catchphrase TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS schedules (
                schedule_number INTEGER PRIMARY KEY,
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                title TEXT NOT NULL,
                kind TEXT NOT NULL,
                starts_at TEXT NOT NULL,
                UNIQUE (idol_number, starts_at)
            );

            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                nickname TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('fan', 'manager'))
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(user_id),
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS memories (
                memory_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(user_id),
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS posts (
                post_id INTEGER PRIMARY KEY AUTOINCREMENT,
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                user_id INTEGER NOT NULL REFERENCES users(user_id),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS comments (
                comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL REFERENCES posts(post_id),
                author_type TEXT NOT NULL CHECK (author_type IN ('fan', 'idol')),
                user_id INTEGER REFERENCES users(user_id),
                recipient_user_id INTEGER REFERENCES users(user_id),
                content TEXT NOT NULL,
                photo_url TEXT,
                parent_comment_id INTEGER REFERENCES comments(comment_id),
                created_at TEXT NOT NULL
            );
            """
        )

        if connection.execute("SELECT COUNT(*) FROM idols").fetchone()[0] == 0:
            idols = json.loads((DATA_PATH / "idols.json").read_text(encoding="utf-8"))
            connection.executemany(
                """
                INSERT INTO idols (
                    idol_number, name, image, age, personality, speaking_style,
                    world, look, likes, catchphrase
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        idol["idol_number"],
                        idol["name"],
                        idol["image"],
                        idol["age"],
                        idol["personality"],
                        idol["speaking_style"],
                        idol["world"],
                        idol["look"],
                        json.dumps(idol["likes"], ensure_ascii=False),
                        idol["catchphrase"],
                    )
                    for idol in idols
                ],
            )

        if connection.execute("SELECT COUNT(*) FROM schedules").fetchone()[0] == 0:
            schedules = json.loads((DATA_PATH / "schedules.json").read_text(encoding="utf-8"))
            connection.executemany(
                """
                INSERT INTO schedules (
                    schedule_number, idol_number, title, kind, starts_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        schedule["schedule_number"],
                        schedule["idol_number"],
                        schedule["title"],
                        schedule["kind"],
                        schedule["starts_at"],
                    )
                    for schedule in schedules
                ],
            )

        connection.commit()
    finally:
        connection.close()
