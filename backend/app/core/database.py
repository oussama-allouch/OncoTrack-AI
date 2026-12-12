from os import getenv

import psycopg
from sqlalchemy import URL, Engine, create_engine


def connection_settings() -> dict[str, str | None]:
    return {
        "host": getenv("POSTGRES_HOST", "127.0.0.1"),
        "port": getenv("POSTGRES_PORT", "5432"),
        "dbname": getenv("POSTGRES_DB", "oncotrack"),
        "user": getenv("POSTGRES_USER", "oncotrack"),
        "password": getenv("POSTGRES_PASSWORD"),
    }


def postgres_url() -> URL:
    settings = connection_settings()
    port = settings["port"]
    return URL.create(
        "postgresql+psycopg",
        username=settings["user"],
        password=settings["password"],
        host=settings["host"],
        port=int(port) if port else None,
        database=settings["dbname"],
    )


def database_engine() -> Engine:
    return create_engine(
        postgres_url(), connect_args={"connect_timeout": 3}, hide_parameters=True
    )


def check_database() -> None:
    with psycopg.connect(
        **connection_settings(),
        connect_timeout=3,
        options="-c statement_timeout=2000",
        autocommit=True,
    ) as connection:
        connection.execute("SELECT 1")
