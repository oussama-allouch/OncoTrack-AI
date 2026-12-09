from os import getenv

import psycopg


def check_database() -> None:
    with psycopg.connect(
        host=getenv("POSTGRES_HOST", "127.0.0.1"),
        port=getenv("POSTGRES_PORT", "5432"),
        dbname=getenv("POSTGRES_DB", "oncotrack"),
        user=getenv("POSTGRES_USER", "oncotrack"),
        password=getenv("POSTGRES_PASSWORD"),
        connect_timeout=3,
        options="-c statement_timeout=2000",
        autocommit=True,
    ) as connection:
        connection.execute("SELECT 1")
