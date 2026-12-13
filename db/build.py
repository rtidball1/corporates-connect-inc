"""Build the Corporates Connect database from the files in db/data."""

import csv
from pathlib import Path
import subprocess
import sys

import duckdb


DB_DIR = Path(__file__).resolve().parent
DATA_DIR = DB_DIR / "data"
DATABASE = DB_DIR / "database.duckdb"


def load_rows(connection, table_name, csv_name, columns):
    csv_path = DATA_DIR / csv_name
    column_list = ", ".join(columns)
    connection.execute(
        f"""
        INSERT INTO {table_name} ({column_list})
        SELECT {column_list}
        FROM read_csv_auto('{csv_path.as_posix()}')
        """
    )


def refresh_holidays():
    """Download the latest public holidays, or keep the committed copy.

    get_holidays.py only writes public_holidays.csv after both countries
    download, so if the Nager.Date API is down or slow, the CSV already in
    db/data is still complete. Falling back to it keeps a Render deploy from
    failing just because the API had a bad moment.
    """
    try:
        subprocess.run(
            [sys.executable, str(DB_DIR / "get_holidays.py")],
            check=True,
            timeout=90,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        print(
            "Could not download public holidays; "
            "using the committed db/data/public_holidays.csv instead."
        )


def build_database():
    refresh_holidays()

    if DATABASE.exists():
        DATABASE.unlink()

    with duckdb.connect(DATABASE) as connection:
        connection.execute(
            """
            CREATE TABLE people (
                person_id INTEGER PRIMARY KEY,
                first_name VARCHAR NOT NULL,
                last_name VARCHAR NOT NULL,
                work_email VARCHAR NOT NULL UNIQUE,
                role VARCHAR NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE projects (
                project_id INTEGER PRIMARY KEY,
                name VARCHAR NOT NULL,
                category VARCHAR NOT NULL,
                status VARCHAR NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE project_members (
                person_id INTEGER NOT NULL REFERENCES people(person_id),
                project_id INTEGER NOT NULL REFERENCES projects(project_id),
                role VARCHAR NOT NULL,
                PRIMARY KEY (person_id, project_id)
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE tasks (
                task_id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL REFERENCES projects(project_id),
                description VARCHAR NOT NULL,
                assigned_to INTEGER REFERENCES people(person_id),
                due_date DATE NOT NULL,
                completed_date DATE
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE events (
                event_id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL REFERENCES projects(project_id),
                name VARCHAR NOT NULL,
                city VARCHAR NOT NULL,
                province_or_state VARCHAR NOT NULL,
                country VARCHAR NOT NULL,
                event_date DATE NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE public_holidays (
                holiday_date DATE NOT NULL,
                name VARCHAR NOT NULL,
                country VARCHAR NOT NULL,
                province_or_state VARCHAR
            )
            """
        )

        with open(DATA_DIR / "people.csv", newline="") as file:
            rows = sorted(csv.DictReader(file), key=lambda row: int(row["person_id"]))
        for row in rows:
            connection.execute(
                "INSERT INTO people VALUES (?, ?, ?, ?, ?)",
                [
                    int(row["person_id"]),
                    row["first_name"],
                    row["last_name"],
                    row["work_email"],
                    row["role"],
                ],
            )

        load_rows(
            connection,
            "projects",
            "projects.csv",
            ["project_id", "name", "category", "status"],
        )
        load_rows(
            connection,
            "project_members",
            "project_members.csv",
            ["person_id", "project_id", "role"],
        )
        load_rows(
            connection,
            "tasks",
            "tasks.csv",
            ["task_id", "project_id", "description", "assigned_to", "due_date", "completed_date"],
        )
        load_rows(
            connection,
            "events",
            "events.csv",
            ["event_id", "project_id", "name", "city", "province_or_state", "country", "event_date"],
        )
        load_rows(
            connection,
            "public_holidays",
            "public_holidays.csv",
            ["holiday_date", "name", "country", "province_or_state"],
        )


if __name__ == "__main__":
    build_database()
    print("Built db/database.duckdb")
