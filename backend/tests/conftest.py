import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from os import getenv
from pathlib import Path
from threading import Thread
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from alembic import command
from alembic.config import Config
from app.core.database import postgres_url


@pytest.fixture
def postgres():
    database = getenv("ONCOTRACK_TEST_POSTGRES_DB")
    if not database:
        pytest.skip(
            "Set ONCOTRACK_TEST_POSTGRES_DB to run PostgreSQL integration tests"
        )
    url = postgres_url().set(database=database)
    schema = f"oncotrack_test_{uuid4().hex}"
    admin = create_engine(
        url, connect_args={"connect_timeout": 3}, hide_parameters=True
    )
    with admin.begin() as connection:
        connection.execute(CreateSchema(schema))
    engine = create_engine(
        url,
        connect_args={"options": f"-csearch_path={schema}", "connect_timeout": 3},
        hide_parameters=True,
    )
    try:
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        admin.dispose()


def migrate(engine, action=command.upgrade, revision="head"):
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    with engine.connect() as connection:
        config.attributes["connection"] = connection
        if action is command.check:
            action(config)
        else:
            action(config, revision)


@pytest.fixture
def migrated(postgres):
    migrate(postgres)
    return postgres


@pytest.fixture
def server():
    state = {"status": 200, "response": b"", "request": None}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            state["request"] = self.path, json.loads(body)
            self.send_response(state["status"])
            self.end_headers()
            self.wfile.write(state["response"])

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}/v1", state
        finally:
            http.shutdown()
            thread.join()
