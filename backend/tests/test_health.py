from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from psycopg import OperationalError

from app.api import health
from app.main import app

client = TestClient(app)


def test_liveness_is_independent_of_database(monkeypatch: pytest.MonkeyPatch) -> None:
    database = Mock(side_effect=OperationalError)
    monkeypatch.setattr(health, "check_database", database)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    database.assert_not_called()


def test_readiness_reports_available_database(monkeypatch: pytest.MonkeyPatch) -> None:
    database = Mock()
    monkeypatch.setattr(health, "check_database", database)

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}
    database.assert_called_once_with()


def test_readiness_reports_unavailable_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database = Mock(side_effect=OperationalError("private connection details"))
    monkeypatch.setattr(health, "check_database", database)

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}
