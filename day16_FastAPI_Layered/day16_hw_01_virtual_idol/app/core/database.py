import json
import sqlite3
from pathlib import Path
from typing import Annotated

from fastapi import Depends

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_DIR / "idol.db"


def initialize_database() -> None:
    with sqlite3.connect(DATABASE_PATH) as connection:
        has_tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'idols'"
        ).fetchone()
        if has_tables:
            return

        with (PROJECT_DIR / "data/idols.json").open(encoding="utf-8") as file:
            idols = json.load(file)
        with (PROJECT_DIR / "data/schedules.json").open(encoding="utf-8") as file:
            schedules = json.load(file)

        connection.execute("""
            CREATE TABLE idols (
                idol_number INTEGER PRIMARY KEY, name TEXT NOT NULL, image TEXT NOT NULL,
                age INTEGER NOT NULL, personality TEXT NOT NULL, speaking_style TEXT NOT NULL,
                world TEXT NOT NULL, look TEXT NOT NULL, likes TEXT NOT NULL, catchphrase TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE schedules (
                schedule_number INTEGER PRIMARY KEY, idol_number INTEGER NOT NULL,
                title TEXT NOT NULL, kind TEXT NOT NULL, starts_at TEXT NOT NULL,
                FOREIGN KEY (idol_number) REFERENCES idols (idol_number)
            )
        """)
        for idol in idols:
            connection.execute(
                "INSERT INTO idols VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (idol["idol_number"], idol["name"], idol["image"], idol["age"],
                 idol["personality"], idol["speaking_style"], idol["world"], idol["look"],
                 json.dumps(idol["likes"], ensure_ascii=False), idol["catchphrase"]),
            )
        for schedule in schedules:
            connection.execute(
                "INSERT INTO schedules VALUES (?, ?, ?, ?, ?)",
                (schedule["schedule_number"], schedule["idol_number"], schedule["title"],
                 schedule["kind"], schedule["starts_at"]),
            )


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()


ConnectionDep = Annotated[sqlite3.Connection, Depends(get_connection)]
