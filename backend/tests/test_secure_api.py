import json
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe

import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.auth import LoginThrottle
from app.api import limits
from app.core.security import hash_password, token_hash, verify_password
from app.data.session import get_session
from app.main import app
from app.models import (
    AuditLog,
    AuthSession,
    ExtractionRun,
    MedicalDocument,
    RecistAssessment,
    User,
)
from app.users import create_user


ROOT = Path(__file__).resolve().parents[2]
API = "/api/v1"


def test_password_hash_is_salted_and_verifies():
    password = token_urlsafe(24)
    first, second = hash_password(password), hash_password(password)
    assert first != second and password not in first
    assert verify_password(password, first)
    assert not verify_password(password + "x", first)
    assert not verify_password(password, None)
    assert not verify_password(password, "legacy-placeholder")
    with pytest.raises(ValueError):
        hash_password("short")


def test_patient_search_is_case_insensitive_paginated_and_literal(client, accounts):
    admin = login(client, accounts)
    reviewer = login(client, accounts, "reviewer")
    first = post(client, "/patients", admin, {"code": "P001", "cancer_context": "Lung"})
    second = post(
        client, "/patients", admin, {"code": "P002", "cancer_context": "Liver"}
    )
    third = post(
        client, "/patients", admin, {"code": "P003", "cancer_context": "100% synthetic"}
    )
    response = client.get(
        f"{API}/patients",
        headers=reviewer,
        params={"q": "p00", "limit": 1, "offset": 1},
    )
    assert response.status_code == 200 and response.json() == [second]
    assert client.get(
        f"{API}/patients", headers=reviewer, params={"q": "lung"}
    ).json() == [first]
    assert client.get(
        f"{API}/patients", headers=reviewer, params={"q": "%"}
    ).json() == [third]
    assert len(client.get(f"{API}/patients", headers=reviewer).json()) == 3


def test_pdf_preview_is_authenticated_bounded_and_source_verified(
    client, accounts, migrated, monkeypatch
):
    admin = login(client, accounts)
    reviewer = login(client, accounts, "reviewer")
    examination = exam(client, admin, patient(client, admin)["id"])
    with pymupdf.open() as pdf:
        pdf.new_page(width=200, height=300).insert_text((20, 30), "Synthetic page 1")
        pdf.new_page(width=5000, height=5000).insert_text((50, 60), "Synthetic page 2")
        content = pdf.tobytes()
    imported = upload(
        client, reviewer, examination["id"], content, "preview.pdf", "application/pdf"
    )
    assert imported.status_code == 201
    doc = imported.json()
    path = f"{API}/documents/{doc['id']}/preview"
    assert client.get(f"{path}/1").status_code == 401
    first = client.get(f"{path}/1", headers=reviewer)
    second = client.get(f"{path}/2", headers=reviewer)
    for response in (first, second):
        assert (
            response.status_code == 200
            and response.headers["Content-Type"] == "image/png"
        )
        assert response.headers["Cache-Control"] == "no-store"
        assert response.content.startswith(b"\x89PNG\r\n\x1a\n")
        assert 0 < int.from_bytes(response.content[16:20], "big") <= 1602
        assert 0 < int.from_bytes(response.content[20:24], "big") <= 1602
    assert first.content != second.content
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from time import sleep
    from app.services import documents as document_service

    holding = Event()
    reading_source = Event()
    original_source = document_service.source_bytes

    def source_bytes(row):
        content = original_source(row)
        reading_source.set()
        return content

    monkeypatch.setattr(document_service, "source_bytes", source_bytes)

    def short_render():
        with document_service.processing_lock:
            holding.set()
            assert reading_source.wait(timeout=2)
            sleep(0.15)

    with ThreadPoolExecutor(max_workers=1) as executor:
        pending = executor.submit(short_render)
        assert holding.wait(timeout=2)
        assert client.get(f"{path}/1", headers=reviewer).status_code == 200
        pending.result()
    assert client.get(f"{path}/3", headers=reviewer).status_code == 404
    assert client.get(f"{path}/0", headers=reviewer).status_code == 422
    txt = upload(client, reviewer, examination["id"], b"Fictional report.").json()
    assert (
        client.get(
            f"{API}/documents/{txt['id']}/preview/1", headers=reviewer
        ).status_code
        == 415
    )
    with Session(migrated) as db:
        db.get(MedicalDocument, doc["id"]).file_content = b"changed source"
        db.commit()
    assert client.get(f"{path}/1", headers=reviewer).status_code == 409


def test_revision_0002_preserves_existing_records(postgres):
    from sqlalchemy import text
    from conftest import migrate

    migrate(postgres, revision="0001")
    with postgres.begin() as connection:
        patient_id = connection.scalar(
            text(
                "INSERT INTO patients (code, is_synthetic) VALUES ('LEGACY', true) RETURNING id"
            )
        )
        exam_id = connection.scalar(
            text(
                "INSERT INTO examinations (code, patient_id, exam_date, modality) VALUES ('LEGACY-E1', :patient, '2024-01-01', 'CT') RETURNING id"
            ),
            {"patient": patient_id},
        )
        document_id = connection.scalar(
            text(
                "INSERT INTO medical_documents (code, examination_id, filename, storage_key, format, size_bytes, sha256) VALUES ('LEGACY-D1', :exam, 'report.txt', 'report.txt', 'txt', 1, :digest) RETURNING id"
            ),
            {"exam": exam_id, "digest": "a" * 64},
        )
    migrate(postgres)
    with Session(postgres) as db:
        document = db.get(MedicalDocument, document_id)
        assert document.code == "LEGACY-D1"
        assert document.file_content is document.processed_payload is None
        assert document.processing_status == "pending"


def test_llm_and_rag_routes_use_grounded_local_services(
    client, accounts, server, monkeypatch, tmp_path
):
    # LLM transport uses a prepared local HTTP response. The actual FAISS
    # index and citation validation run with deterministic test vectors.
    import numpy as np
    from app.knowledge.corpus import load_chunks
    from app.knowledge.retrieval import KnowledgeIndex
    from app.services import analysis

    url, state = server
    monkeypatch.setenv("ONCOTRACK_LLM_MODEL", "synthetic-test-model")
    monkeypatch.setenv("ONCOTRACK_LLM_URL", url)
    monkeypatch.setenv("ONCOTRACK_RAG_MODEL", str(tmp_path))
    index = KnowledgeIndex(load_chunks(), lambda texts: np.ones((len(texts), 2)))
    monkeypatch.setattr(analysis, "knowledge_model", lambda _: index)
    headers = login(client, accounts)
    examination = exam(client, headers, patient(client, headers)["id"])
    mention = "Nodule pulmonaire mesurant 12 mm."
    doc = upload(client, headers, examination["id"], mention.encode("utf-8")).json()
    draft = {
        "lesions": [
            {
                "organ": "lung",
                "presence": "present",
                "current_size_mm": 12,
                "source_evidence": {
                    "mention": {"page": None, "text": mention},
                    "organ": {"page": None, "text": "pulmonaire"},
                    "presence": {"page": None, "text": "Nodule pulmonaire"},
                    "current_size_mm": {"page": None, "text": "12 mm"},
                },
            }
        ],
        "source_evidence": {},
    }
    state["response"] = json.dumps(
        {
            "choices": [
                {"message": {"content": json.dumps(draft)}, "finish_reason": "stop"}
            ]
        }
    ).encode()
    for method in ("llm", "llm_rag"):
        result = post(
            client, f"/documents/{doc['id']}/extractions", headers, {"method": method}
        )
        assert result["status"] == "succeeded"
        assert result["result"]["extraction"]["lesions"][0]["current_size_mm"] == 12
        assert result["result"]["validation"]["status"] != "invalid"
        assert result["result"]["document_context"] == {
            "patient_id_match": None,
            "exam_date_match": None,
        }
        assert state["request"][0] == "/v1/chat/completions"
        if method == "llm_rag":
            assert len(result["result"]["knowledge_citations"]) == 3
    response = post(
        client, "/knowledge/search", headers, {"query": "RECIST", "limit": 2}, 200
    )
    assert len(response["citations"]) == 2
    # The stored result cannot be associated with an exam until its missing
    # report identity and date have been reconciled.
    invalid = client.post(
        f"{API}/patients/{examination['patient_id']}/timeline",
        headers=headers,
        json={"run_ids": [result["id"]]},
    )
    assert invalid.status_code == 409


@pytest.fixture
def client(migrated):
    def session():
        with Session(migrated, expire_on_commit=False) as db:
            yield db

    original_throttle = app.state.login_throttle
    app.state.login_throttle = LoginThrottle()
    app.dependency_overrides[get_session] = session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.state.login_throttle = original_throttle


@pytest.fixture
def accounts(migrated):
    passwords = {role: token_urlsafe(24) for role in ("admin", "reviewer")}
    with Session(migrated) as db:
        for role, password in passwords.items():
            create_user(db, role, password, role)
    return passwords


def login(client, accounts, role="admin"):
    result = client.post(
        f"{API}/auth/login", json={"username": role, "password": accounts[role]}
    )
    assert result.status_code == 200, result.text
    assert result.json()["user"]["role"] == role
    return {"Authorization": "Bearer " + result.json()["access_token"]}


def post(client, path, headers, data, expected=201):
    response = client.post(API + path, headers=headers, json=data)
    assert response.status_code == expected, response.text
    return response.json()


def patient(client, headers, code="P001"):
    return post(client, "/patients", headers, {"code": code, "cancer_context": "lung"})


def exam(client, headers, patient_id, code="E001", day="2024-01-12"):
    return post(
        client,
        f"/patients/{patient_id}/examinations",
        headers,
        {"code": code, "exam_date": day, "modality": "CT", "slice_thickness_mm": "5.0"},
    )


def upload(
    client,
    headers,
    examination_id,
    text,
    filename="report.txt",
    media_type="text/plain",
):
    return client.post(
        f"{API}/examinations/{examination_id}/documents",
        headers={**headers, "X-Filename": filename, "Content-Type": media_type},
        content=text,
    )


def test_unauthenticated_routes_and_validation_redaction():
    with TestClient(app) as client:
        assert client.get(f"{API}/health").status_code == 200
        for path in (
            "/patients",
            "/stats",
            "/documents/1/content",
            "/extractions/1",
            "/auth/me",
        ):
            response = client.get(API + path)
            assert response.status_code == 401
            assert response.headers["WWW-Authenticate"] == "Bearer"
            assert response.headers["Cache-Control"] == "no-store"
        secret_value = token_urlsafe(160)
        response = client.post(
            f"{API}/auth/login", json={"username": "reviewer", "password": secret_value}
        )
        assert response.status_code == 422
        assert secret_value not in response.text
        assert client.post(f"{API}/analysis/recist", json={}).status_code == 401


def test_session_login_logout_expiry_and_deactivation(client, accounts, migrated):
    wrong = client.post(
        f"{API}/auth/login", json={"username": "admin", "password": "incorrect"}
    )
    absent = client.post(
        f"{API}/auth/login", json={"username": "missing", "password": "incorrect"}
    )
    assert (
        wrong.status_code == absent.status_code == 401 and wrong.json() == absent.json()
    )
    headers = login(client, accounts)
    token = headers["Authorization"].split()[1]
    with Session(migrated) as db:
        stored = db.scalar(select(AuthSession))
        assert stored.token_hash == token_hash(token) and stored.token_hash != token
        assert stored.expires_at > datetime.now(timezone.utc)
    me = client.get(f"{API}/auth/me", headers=headers)
    assert me.status_code == 200
    assert set(me.json()) == {"id", "username", "role"}
    assert client.post(f"{API}/auth/logout", headers=headers).status_code == 204
    assert client.get(f"{API}/auth/me", headers=headers).status_code == 401
    headers = login(client, accounts)
    with Session(migrated) as db:
        db.scalar(select(AuthSession)).expires_at = datetime.now(
            timezone.utc
        ) - timedelta(seconds=1)
        db.commit()
    assert client.get(f"{API}/auth/me", headers=headers).status_code == 401
    headers = login(client, accounts)
    with Session(migrated) as db:
        db.scalar(select(User).where(User.username == "admin")).is_active = False
        db.commit()
    assert client.get(f"{API}/auth/me", headers=headers).status_code == 401
    assert (
        client.post(
            f"{API}/auth/login",
            json={"username": "admin", "password": accounts["admin"]},
        ).status_code
        == 401
    )


def test_login_rate_limit(client, accounts):
    app.state.login_throttle = LoginThrottle(maximum=1)
    login(client, accounts)
    response = client.post(
        f"{API}/auth/login",
        json={"username": "reviewer", "password": accounts["reviewer"]},
    )
    assert response.status_code == 429 and response.headers["Retry-After"] == "60"


def test_patient_permissions_constraints_and_pagination(client, accounts):
    admin, reviewer = login(client, accounts), login(client, accounts, "reviewer")
    assert (
        client.post(
            f"{API}/patients", headers=reviewer, json={"code": "P001"}
        ).status_code
        == 403
    )
    first = patient(client, admin)
    second = patient(client, admin, "P002")
    assert first["is_synthetic"] is True
    assert (
        client.post(f"{API}/patients", headers=admin, json={"code": "P001"}).status_code
        == 409
    )
    assert (
        client.post(
            f"{API}/patients",
            headers=admin,
            json={"code": "P003", "is_synthetic": False},
        ).status_code
        == 422
    )
    assert client.get(f"{API}/patients?offset=1&limit=1", headers=reviewer).json() == [
        second
    ]
    assert client.get(f"{API}/patients?limit=101", headers=admin).status_code == 422
    assert client.get(f"{API}/patients/99999", headers=admin).status_code == 404
    assert (
        client.patch(
            f"{API}/patients/{first['id']}",
            headers=reviewer,
            json={"cancer_context": "liver"},
        ).status_code
        == 403
    )
    updated = client.patch(
        f"{API}/patients/{first['id']}", headers=admin, json={"cancer_context": "liver"}
    )
    assert updated.json()["cancer_context"] == "liver"
    response = client.post(
        f"{API}/patients/{first['id']}/examinations",
        headers=admin,
        json={"code": "Ebad", "exam_date": "2024-02-30"},
    )
    assert response.status_code == 422
    one = exam(client, admin, first["id"])
    assert client.get(f"{API}/examinations/{one['id']}", headers=reviewer).json() == one
    assert client.get(
        f"{API}/patients/{first['id']}/examinations", headers=reviewer
    ).json() == [one]
    assert client.get(f"{API}/stats", headers=reviewer).json() == {
        "patients": 2,
        "examinations": 1,
        "documents": 0,
        "extractions": 0,
    }


def test_body_bounds_without_content_length(monkeypatch):
    monkeypatch.setattr(limits, "MAX_JSON_BYTES", 16)
    with TestClient(app) as client:
        response = client.post(
            f"{API}/patients",
            content=iter([b"a" * 12, b"b" * 12]),
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 413
        response = client.post(
            f"{API}/patients", content=b"", headers={"Content-Length": "100000000"}
        )
        assert response.status_code == 413
        assert response.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize(
    "filename,media,content,expected",
    [
        ("../report.txt", "text/plain", b"text", 422),
        ("report.exe", "application/octet-stream", b"text", 415),
        ("report.pdf", "text/plain", b"text", 415),
        ("report.pdf", "application/pdf", b"not a pdf", 422),
        ("report.txt", "text/plain", b"\x00\x01", 422),
        ("report.txt", "text/plain", b"%PDF-1.7", 422),
    ],
)
def test_invalid_upload_is_not_persisted(
    client, accounts, migrated, filename, media, content, expected
):
    headers = login(client, accounts)
    row = exam(client, headers, patient(client, headers)["id"])
    response = upload(client, headers, row["id"], content, filename, media)
    assert response.status_code == expected, response.text
    with Session(migrated) as db:
        assert db.scalar(select(func.count(MedicalDocument.id))) == 0


def report_text(day, size, previous=None):
    earlier = f", contre {previous} mm (grand axe)" if previous is not None else ""
    return (
        f"DOCUMENT FICTIF - DONNÉES SYNTHÉTIQUES\nTDM de surveillance\nPatient P001 - examen du {day}\n\n"
        f"Résultat : nodule pulmonaire, siège lobe supérieur droit [repère R1].\n"
        f"Actuellement : {size} mm (grand axe){earlier}.\n\nAucune nouvelle lésion identifiée.\n"
    ).encode("utf-8")


def test_upload_extract_validate_tracking_and_recist(client, accounts, migrated):
    admin, reviewer = login(client, accounts), login(client, accounts, "reviewer")
    p = patient(client, admin)
    first = exam(client, admin, p["id"])
    second = exam(client, admin, p["id"], "E002", "2024-03-12")
    run_ids = []
    for examination, body in (
        (first, report_text("12/01/2024", 20)),
        (second, report_text("12/03/2024", 15, 20)),
    ):
        result = upload(client, reviewer, examination["id"], body)
        assert result.status_code == 201, result.text
        document = result.json()
        assert document["sha256"] == sha256(body).hexdigest()
        assert document["processing_status"] == "processed"
        assert "storage_key" not in document and "file_content" not in document
        assert client.get(
            f"{API}/examinations/{examination['id']}/documents", headers=reviewer
        ).json() == [document]
        download = client.get(
            f"{API}/documents/{document['id']}/content", headers=reviewer
        )
        assert (
            download.content == body
            and "attachment" in download.headers["Content-Disposition"]
        )
        text = client.get(
            f"{API}/documents/{document['id']}/text", headers=reviewer
        ).json()
        assert text["sha256"] == document["sha256"] and text["pages"][0]["lines"]
        run = post(
            client,
            f"/documents/{document['id']}/extractions",
            reviewer,
            {"method": "regex"},
        )
        assert run["status"] == "succeeded"
        assert run["result"]["document_context"] == {
            "patient_id_match": True,
            "exam_date_match": True,
        }
        assert run["result"]["extraction"]["validation_status"] == "pending"
        assert run["result"]["validation"]["status"] in {"pending", "review_required"}
        readback = client.get(f"{API}/extractions/{run['id']}", headers=reviewer).json()
        assert readback == run
        assert (
            client.get(
                f"{API}/documents/{document['id']}/extractions", headers=reviewer
            ).json()[0]["id"]
            == run["id"]
        )
        run_ids.append(run["id"])
    timeline = post(
        client,
        f"/patients/{p['id']}/timeline",
        reviewer,
        {"run_ids": run_ids[::-1]},
        200,
    )
    assert timeline["review_status"] == "pending" and len(timeline["tracks"]) == 1
    observation = timeline["timeline"][1]["observations"][0]
    assert (
        observation["status"] == "matched"
        and float(observation["change"]["delta_percent"]) == -25
    )
    other = patient(client, admin, "P002")
    assert (
        client.post(
            f"{API}/patients/{other['id']}/timeline",
            headers=reviewer,
            json={"run_ids": run_ids},
        ).status_code
        == 404
    )
    case = json.loads(
        (ROOT / "data/synthetic/examples/recist-assessment.json").read_text(
            encoding="utf-8"
        )
    )
    assessment = post(client, "/analysis/recist", reviewer, case, 200)
    assert assessment["category"] == "PD" and assessment["review_status"] == "pending"
    assert assessment["current_sum_mm"] == "60"
    with Session(migrated) as db:
        events = db.scalars(
            select(AuditLog).where(AuditLog.action == "validate_extraction")
        ).all()
        assert len(events) == 2 and all(
            event.actor_user_id is not None for event in events
        )
        assert all("P001" not in json.dumps(event.details) for event in events)
        assert db.scalar(select(func.count(RecistAssessment.id))) == 0


def test_pdf_upload_and_optional_model_errors(client, accounts, migrated, monkeypatch):
    headers = login(client, accounts)
    examination = exam(client, headers, patient(client, headers)["id"])
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((50, 50), "Synthetic report: lung nodule 12 mm.")
        data = pdf.tobytes()
    response = upload(
        client, headers, examination["id"], data, "scan.pdf", "application/pdf"
    )
    assert response.status_code == 201, response.text
    document = response.json()
    assert document["format"] == "digital_pdf"
    assert (
        client.get(f"{API}/documents/{document['id']}/text", headers=headers).json()[
            "pages"
        ][0]["source"]
        == "pdf_text"
    )
    monkeypatch.delenv("ONCOTRACK_NER_MODEL", raising=False)
    monkeypatch.delenv("ONCOTRACK_RAG_MODEL", raising=False)
    response = client.post(
        f"{API}/documents/{document['id']}/extractions",
        headers=headers,
        json={"method": "ner"},
    )
    assert response.status_code == 503
    assert (
        client.get(
            f"{API}/documents/{document['id']}/extractions", headers=headers
        ).json()[0]["status"]
        == "failed"
    )
    assert (
        client.post(
            f"{API}/knowledge/search", headers=headers, json={"query": "RECIST"}
        ).status_code
        == 503
    )
    assert (
        client.post(
            f"{API}/documents/{document['id']}/extractions",
            headers=headers,
            json={"method": "regex", "model_path": "untrusted"},
        ).status_code
        == 422
    )
    with Session(migrated) as db:
        assert db.scalar(select(func.count(ExtractionRun.id))) == 1


def test_legacy_source_lookup_checks_root_and_fingerprint(
    client, accounts, migrated, tmp_path, monkeypatch
):
    headers = login(client, accounts)
    examination = exam(client, headers, patient(client, headers)["id"])
    root = tmp_path / "dataset"
    root.mkdir()
    monkeypatch.setenv("ONCOTRACK_DATASET_DIR", str(root))
    content = report_text("12/01/2024", 20)
    (tmp_path / "outside.txt").write_bytes(content)
    with Session(migrated) as db:
        document = MedicalDocument(
            code="LEGACY",
            examination_id=examination["id"],
            filename="report.txt",
            storage_key="../outside.txt",
            format="txt",
            size_bytes=len(content),
            sha256=sha256(content).hexdigest(),
        )
        db.add(document)
        db.commit()
        document_id = document.id
    assert (
        client.get(
            f"{API}/documents/{document_id}/content", headers=headers
        ).status_code
        == 409
    )
    with Session(migrated) as db:
        db.get(MedicalDocument, document_id).storage_key = "report.txt"
        db.commit()
    (root / "report.txt").write_bytes(b"wrong content")
    assert (
        client.post(
            f"{API}/documents/{document_id}/process", headers=headers
        ).status_code
        == 409
    )
    (root / "report.txt").write_bytes(content)
    processed = client.post(f"{API}/documents/{document_id}/process", headers=headers)
    assert processed.status_code == 200, processed.text
    assert processed.json()["sha256"] == sha256(content).hexdigest()
    (root / "report.txt").write_bytes(b"changed after processing")
    assert (
        client.get(f"{API}/documents/{document_id}/content", headers=headers).content
        == content
    )


def reviewed_series(client, accounts):
    admin, reviewer = login(client, accounts), login(client, accounts, "reviewer")
    p = patient(client, admin)
    runs = []
    for number, month, size in [(1, "01", 20), (2, "03", 13)]:
        visit = post(
            client,
            f"/patients/{p['id']}/examinations",
            admin,
            {
                "code": f"R{number}",
                "exam_date": f"2024-{month}-12",
                "modality": "CT",
                "slice_thickness_mm": "3.0",
                "is_baseline": number == 1,
            },
        )
        content = report_text(f"12/{month}/2024", size, 20 if number == 2 else None)
        doc = upload(client, reviewer, visit["id"], content).json()
        runs.append(
            post(
                client,
                f"/documents/{doc['id']}/extractions",
                reviewer,
                {"method": "regex"},
            )
        )
    return p["id"], reviewer, runs


def review_payload(run, status="validated"):
    return {
        "previous_id": None,
        "reason": "Checked against synthetic source",
        "status": status,
        "extraction": run["result"]["extraction"],
    }


def test_versioned_review_rechecks_evidence_and_preserves_original(client, accounts):
    patient_id, headers, runs = reviewed_series(client, accounts)
    run = runs[0]
    path = f"/extractions/{run['id']}/reviews"
    assert client.get(API + path).status_code == 401
    data = review_payload(run)
    lesion = data["extraction"]["lesions"][0]
    post(client, path, headers, {**data, "reason": "    "}, 422)
    post(client, path, headers, {**data, "status": "approved"}, 422)
    post(client, path, headers, {**data, "reviewer_id": 123}, 422)
    wrong_source = {**data["extraction"], "document_id": "wrong"}
    post(client, path, headers, {**data, "extraction": wrong_source}, 422)
    duplicated = {**data["extraction"], "lesions": [lesion, lesion]}
    post(client, path, headers, {**data, "extraction": duplicated}, 422)
    lesion["current_size_mm"] = 98
    post(client, path, headers, data, 422)
    data["status"] = "draft"
    draft = post(client, path, headers, data)
    post(client, path, headers, data, 409)
    data.update(previous_id=draft["id"], status="validated")
    lesion["current_size_mm"] = 20
    original = lesion["source_evidence"]["current_size_mm"]["text"]
    lesion["source_evidence"]["current_size_mm"]["text"] = "unsupported"
    post(client, path, headers, data, 422)
    lesion["source_evidence"]["current_size_mm"]["text"] = original
    valid = post(client, path, headers, data)
    history = client.get(API + path, headers=headers).json()
    assert history["history"] == [valid, draft]
    assert (
        history["review"]["result"]["extraction"]["lesions"][0]["current_size_mm"] == 20
    )
    old = client.get(
        API + path, params={"revision": draft["id"]}, headers=headers
    ).json()
    assert old["review"]["result"]["validation"]["status"] == "invalid"
    original_run = client.get(f"{API}/extractions/{run['id']}", headers=headers).json()
    assert original_run["result"]["extraction"]["lesions"][0]["current_size_mm"] == 20
    assert original_run["result"]["extraction"]["validation_status"] == "pending"
    data["previous_id"] = valid["id"]
    data["extraction"]["patient_id"] = "P002"
    post(client, path, headers, data, 422)
    data.update(status="rejected")
    post(client, path, headers, data)
    post(
        client,
        f"/patients/{patient_id}/reviewed-timeline",
        headers,
        {"review_ids": [valid["id"]]},
        409,
    )


def test_reviewed_targets_use_patient_history_and_explicit_correspondence(
    client, accounts
):
    patient_id, headers, runs = reviewed_series(client, accounts)
    base = f"/patients/{patient_id}"
    ids = [
        post(client, f"/extractions/{run['id']}/reviews", headers, review_payload(run))[
            "id"
        ]
        for run in runs
    ]
    workspace = client.get(API + base + "/analysis", headers=headers).json()
    assert [
        exam["documents"][0]["runs"][0]["review"]["id"]
        for exam in workspace["examinations"]
    ] == ids
    timeline = post(
        client, base + "/reviewed-timeline", headers, {"review_ids": ids}, 200
    )
    assert len(timeline["timeline"]) == 2
    assert len(timeline["tracks"]) == 1
    links = [run["result"]["extraction"]["lesions"][0]["lesion_id"] for run in runs]
    query = {"review_ids": ids, "confirmed": True, "targets": {links[0]: links}}
    path = base + "/analysis/recist"
    post(client, path, headers, {**query, "review_ids": ids[::-1]}, 422)
    post(client, path, headers, {**query, "current_sum_mm": 1}, 422)
    result = post(client, path, headers, query, 200)
    assert result["category"] == "PR"
    assert float(result["baseline_sum_mm"]) == 20
    assert float(result["current_sum_mm"]) == 13
    assert result["review_status"] == "pending"
    post(client, path, headers, {**query, "confirmed": False}, 422)
    post(client, path, headers, {**query, "review_ids": [ids[0], ids[0]]}, 404)
    post(
        client,
        path,
        headers,
        {**query, "targets": {links[0]: [links[0], "fabricated"]}},
        422,
    )
    missing = post(
        client, path, headers, {**query, "targets": {links[0]: [links[0], None]}}, 200
    )
    assert missing["category"] == "NE" and missing["blocking_reasons"]
    other = patient(client, login(client, accounts), "P002")
    post(client, f"/patients/{other['id']}/analysis/recist", headers, query, 404)
    exam(client, login(client, accounts), patient_id, "MISSING", "2024-02-12")
    post(client, path, headers, query, 409)


def test_sourced_reports_review_pdf_and_provenance(client, accounts, migrated):
    patient_id, headers, runs = reviewed_series(client, accounts)
    path = f"/patients/{patient_id}/reports"
    assert client.get(API + path).status_code == 401
    assert client.get(API + path, headers=headers).json() == []
    assert (
        client.post(
            API + path, headers=headers, json={"review_id": runs[0]["id"]}
        ).status_code
        == 404
    )
    revisions = [
        post(client, f"/extractions/{run['id']}/reviews", headers, review_payload(run))
        for run in runs
    ]
    source = post(client, path, headers, {"review_id": revisions[0]["id"]})
    assert len(source["sources"]) == 1
    assert "20.0 mm" in source["content"]
    assert "[S1.1]" in source["content"]
    assert "lobe supérieur droit" in source["content"]
    assert "RECIST" not in source["content"]
    assert source["sources"][0]["review_id"] == revisions[0]["id"]
    assert (
        source["sources"][0]["sha256"]
        == runs[0]["result"]["validation"]["document_sha256"]
    )
    cross = patient(client, login(client, accounts), "P002")
    post(
        client,
        f"/patients/{cross['id']}/reports",
        headers,
        {"review_id": revisions[0]["id"]},
        404,
    )

    links = [run["result"]["extraction"]["lesions"][0]["lesion_id"] for run in runs]
    target = post(
        client,
        path,
        headers,
        {
            "review_ids": [rev["id"] for rev in revisions],
            "confirmed": True,
            "targets": {links[0]: links},
        },
    )
    assert "PR · Réponse partielle des cibles" in target["content"]
    assert "[S2.1]" in target["content"]
    assert target["review_status"] == "pending"
    assert (
        client.get(API + path, params={"limit": 1}, headers=headers).json()[0]["id"]
        == target["id"]
    )
    root = f"/reports/{target['id']}"
    assert client.get(API + root + "/pdf").status_code == 401
    assert client.get(API + root + "/pdf", headers=headers).status_code == 409
    post(
        client, root + "/decision", headers, {"status": "approved", "reason": "  "}, 422
    )
    approved = post(
        client,
        root + "/decision",
        headers,
        {"status": "approved", "reason": "Sources et synthèse relues"},
        200,
    )
    assert approved["review_status"] == "approved"
    assert approved["reviewed_by_id"] and approved["reviewed_at"]
    assert approved["content"] == target["content"]
    post(
        client,
        root + "/decision",
        headers,
        {"status": "rejected", "reason": "Rejet concurrent"},
        409,
    )
    response = client.get(API + root + "/pdf", headers=headers)
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "application/pdf"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Content-Disposition"].endswith(f'{target["id"]}.pdf"')
    with pymupdf.open(stream=response.content, filetype="pdf") as pdf:
        text = "\n".join(page.get_text() for page in pdf)
    assert "Réponse partielle des cibles" in text
    assert "lobe supérieur droit" in text
    assert "Sources et synthèse relues" in text
    assert "[S2.1]" in text and target["sources"][0]["sha256"] in text
    with Session(migrated) as db:
        assert db.scalar(select(func.count(RecistAssessment.id))) == 1
        assert (
            db.scalar(
                select(func.count(AuditLog.id)).where(
                    AuditLog.action == "export_report_pdf"
                )
            )
            == 1
        )

    new_review = review_payload(runs[0], "draft")
    new_review["previous_id"] = revisions[0]["id"]
    post(client, f"/extractions/{runs[0]['id']}/reviews", headers, new_review)
    source_path = f"/reports/{source['id']}"
    post(
        client,
        source_path + "/decision",
        headers,
        {"status": "approved", "reason": "Source changed"},
        409,
    )
    post(
        client,
        source_path + "/decision",
        headers,
        {"status": "rejected", "reason": "Source changed"},
        200,
    )
    assert client.get(API + source_path + "/pdf", headers=headers).status_code == 409
