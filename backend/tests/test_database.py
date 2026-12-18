import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from decimal import Decimal
from os import getenv
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import CheckConstraint, create_engine, func, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from alembic import command
from alembic.config import Config
from app.core.database import postgres_url
from app.models import (
    AuditLog,
    Base,
    BenchmarkResult,
    Examination,
    ExtractedEntity,
    ExtractionRun,
    GeneratedReport,
    KnowledgeSource,
    Lesion,
    LesionMeasurement,
    MedicalDocument,
    Patient,
    RecistAssessment,
    User,
)
from app.seed import seed_demo
from app.document_processing import process_bytes
from app.extraction import extract_regex
from app.extraction.validation import validate_extraction
from app.extraction.validation_audit import record_validation


def test_validation_audit_records_provenance_without_report_text(migrated):
    document = process_bytes(b"Patient P001. Nodule pulmonaire de 12 mm.", "audit.txt")
    extraction = extract_regex(document, "DEMO")
    accepted = validate_extraction(document, extraction, "DEMO")
    accepted_id = record_validation(migrated, accepted)
    extraction["lesions"][0]["current_size_mm"] = 99
    rejected = validate_extraction(document, extraction, "DEMO")
    rejected_id = record_validation(migrated, rejected)
    with Session(migrated) as session:
        first, second = (
            session.get(AuditLog, key) for key in (accepted_id, rejected_id)
        )
        assert first.action == second.action == "validate_extraction"
        assert first.entity_key == second.entity_key == document.sha256
        assert first.created_at is not None and first.actor_user_id is None
        assert first.details["status"] == "review_required"
        assert second.details["status"] == "invalid"
        assert second.details["issue_counts"]["measurement_mismatch"] == 1
        assert first.details["extraction_sha256"] != second.details["extraction_sha256"]
        assert "P001" not in json.dumps(first.details)


@pytest.fixture
def postgres():
    database = getenv("ONCOTRACK_TEST_POSTGRES_DB")
    if not database:
        pytest.skip(
            "Set ONCOTRACK_TEST_POSTGRES_DB to run PostgreSQL integration tests"
        )
    url = postgres_url().set(database=database)
    schema = f"day04_{uuid4().hex}"
    admin = create_engine(url, connect_args={"connect_timeout": 3})
    with admin.begin() as connection:
        connection.execute(CreateSchema(schema))
    engine = create_engine(
        url, connect_args={"options": f"-csearch_path={schema}", "connect_timeout": 3}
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


def create_exam(session: Session, code: str):
    patient = Patient(code=code, is_synthetic=True)
    examination = Examination(
        code=f"{code}-E1",
        patient=patient,
        exam_date=date(2024, 1, 1),
        modality="CT",
        is_baseline=True,
    )
    session.add(examination)
    session.flush()
    lesion = Lesion(
        code=f"{code}-L1", patient=patient, first_examination=examination, organ="lung"
    )
    document = MedicalDocument(
        code=f"{code}-D1",
        examination=examination,
        format="txt",
        filename="report.txt",
        storage_key=f"{code}/report.txt",
        sha256="a" * 64,
        size_bytes=10,
    )
    session.add_all([lesion, document])
    session.flush()
    return examination, lesion, document


def test_postgres_url_preserves_password_characters(monkeypatch):
    password = "test@:/% with space"
    monkeypatch.setenv("POSTGRES_PASSWORD", password)
    url = postgres_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.password == password
    assert password not in str(url)


def test_migration_round_trip_and_metadata_agreement(postgres):
    migrate(postgres)
    migrate(postgres, command.check)
    inspector = inspect(postgres)
    assert set(inspector.get_table_names()) == {
        *Base.metadata.tables,
        "alembic_version",
    }
    assert len(Base.metadata.tables) == 13
    for table in Base.metadata.sorted_tables:
        names = {
            constraint.name
            for constraint in table.constraints
            if isinstance(constraint, CheckConstraint)
        }
        assert {
            constraint["name"]
            for constraint in inspector.get_check_constraints(table.name)
        } == names

    migrate(postgres, command.downgrade, "base")
    assert not (set(inspect(postgres).get_table_names()) & Base.metadata.tables.keys())
    migrate(postgres)
    assert set(inspect(postgres).get_table_names()) == {
        *Base.metadata.tables,
        "alembic_version",
    }


def test_persist_models_and_relationships(migrated):
    now = datetime(2024, 1, 1, tzinfo=timezone.utc)
    with Session(migrated) as session, session.begin():
        exam, lesion, document = create_exam(session, "P1")
        measurement = LesionMeasurement(
            patient_id=exam.patient_id,
            lesion=lesion,
            examination=exam,
            document=document,
            presence="present",
            current_size_mm=Decimal("12.34"),
            current_axis="long",
            source="manual",
            source_evidence={
                "mention": {"page": None, "start": 0, "end": 1, "text": "N"}
            },
        )
        reviewer = User(
            username="fictional-reviewer", password_hash="test-placeholder-hash"
        )
        lesion.selected_role = "target"
        lesion.selected_at = now
        lesion.selected_by = reviewer
        run = ExtractionRun(document=document, method="regex")
        entity = ExtractedEntity(
            run=run, entity_type="LESION", excerpt="N", start_offset=0, end_offset=1
        )
        assessment = RecistAssessment(
            patient_id=exam.patient_id,
            examination=exam,
            category="NE",
            explanation={"reason": "test"},
        )
        report = GeneratedReport(
            examination=exam, assessment=assessment, content="Fictional test report"
        )
        source = KnowledgeSource(
            title="Test reference",
            url="https://example.invalid/source",
            version="test",
            retrieved_at=now,
        )
        benchmark = BenchmarkResult(
            dataset_version="test",
            split="test",
            method="regex",
            metrics={},
            configuration={},
        )
        audit = AuditLog(
            actor=reviewer, action="test_write", entity_type="report", entity_key="test"
        )
        session.add_all([measurement, entity, report, source, benchmark, audit])
        session.flush()
        measure_id = measurement.id

    with Session(migrated) as session:
        measurement = session.get(LesionMeasurement, measure_id)
        assert measurement.current_size_mm == Decimal("12.34")
        assert measurement.previous_size_mm is None
        assert measurement.created_at.tzinfo is not None
        assert measurement.document.examination.patient == measurement.lesion.patient
        assert measurement.lesion.selected_by.username == "fictional-reviewer"
        assert measurement.document.extraction_runs[0].entities[0].excerpt == "N"
        assert session.scalar(select(GeneratedReport)).assessment.category == "NE"
        assert session.scalar(select(AuditLog)).details == {}
        assert session.scalar(select(KnowledgeSource)).version == "test"
        assert session.scalar(select(BenchmarkResult)).metrics == {}


def test_database_enforces_patient_document_and_value_constraints(migrated):
    with Session(migrated) as session, session.begin():
        exam, lesion, document = create_exam(session, "P1")
        second_exam, second_lesion, second_document = create_exam(session, "P2")
        values = {
            "patient_id": exam.patient_id,
            "lesion_id": lesion.id,
            "examination_id": exam.id,
            "document_id": document.id,
            "presence": "present",
            "source": "manual",
            "source_evidence": {},
        }
        for change in (
            {"lesion_id": second_lesion.id},
            {"document_id": second_document.id},
            {"current_size_mm": -1},
            {"current_size_mm": Decimal("NaN")},
            {"source_evidence": []},
        ):
            with pytest.raises(IntegrityError), session.begin_nested():
                session.add(LesionMeasurement(**(values | change)))
                session.flush()

        with pytest.raises(IntegrityError), session.begin_nested():
            session.add(
                Examination(
                    code="second-baseline",
                    patient_id=exam.patient_id,
                    exam_date=date(2024, 2, 1),
                    modality="CT",
                    is_baseline=True,
                )
            )
            session.flush()
        with pytest.raises(IntegrityError), session.begin_nested():
            session.add(
                RecistAssessment(
                    patient_id=exam.patient_id,
                    examination_id=exam.id,
                    baseline_examination_id=second_exam.id,
                    category="NE",
                    explanation={},
                )
            )
            session.flush()
        with pytest.raises(IntegrityError), session.begin_nested():
            lesion.selected_role = "target"
            session.flush()
        assert session.scalar(select(func.count(LesionMeasurement.id))) == 0


@pytest.fixture
def corpus(tmp_path):
    records = {
        "manifest.json": {"synthetic": True, "dataset_version": "0.1.0", "seed": 3},
        "splits/train.json": {"patient_ids": ["P001"], "exam_count": 1},
        "synthetic/patients.jsonl": [
            {"patient_id": "P001", "context": "lung_cancer"},
            {"patient_id": "P002", "context": "breast_cancer"},
        ],
        "synthetic/examinations.jsonl": [
            {
                "exam_id": f"P00{index}-E01",
                "patient_id": f"P00{index}",
                "exam_date": "2024-01-01",
                "modality": "CT",
                "baseline": True,
                "slice_thickness_mm": 3,
                "document_id": f"D{index}",
            }
            for index in (1, 2)
        ],
        "synthetic/lesions.jsonl": [
            {
                "lesion_id": "P001-L01",
                "patient_id": "P001",
                "first_exam_id": "P001-E01",
                "organ": "lung",
                "location": "lobe supérieur droit",
            },
        ],
        "annotations/reports.jsonl": [
            {
                "exam_id": "P001-E01",
                "format": "txt",
                "path": "synthetic/reports/D1.txt",
                "text": "Nodule visible sans mesure.\n",
                "lesion_links": {"L001": "P001-L01"},
                "extraction": {
                    "patient_id": "P001",
                    "exam_date": "2024-01-01",
                    "document_id": "D1",
                    "lesions": [
                        {
                            "lesion_id": "L001",
                            "presence": "present",
                            "current_size_mm": None,
                            "previous_size_mm": None,
                            "current_axis": "unknown",
                            "previous_axis": "unknown",
                            "lesion_type": "unknown",
                            "source_evidence": {
                                "mention": {
                                    "page": None,
                                    "start": 0,
                                    "end": 6,
                                    "text": "Nodule",
                                }
                            },
                        }
                    ],
                },
            }
        ],
    }
    for key, value in records.items():
        path = tmp_path / key
        path.parent.mkdir(parents=True, exist_ok=True)
        text = (
            "".join(json.dumps(row) + "\n" for row in value)
            if path.suffix == ".jsonl"
            else json.dumps(value)
        )
        path.write_text(text, encoding="utf-8")
    document = tmp_path / "synthetic/reports/D1.txt"
    document.parent.mkdir()
    document.write_text("Nodule visible sans mesure.\n", encoding="utf-8")
    return tmp_path


def test_seed_is_training_only_and_safe_to_repeat_concurrently(migrated, corpus):
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(seed_demo, migrated, corpus)
        second = executor.submit(seed_demo, migrated, corpus)
        results = [first.result(), second.result()]
    assert sorted(result["inserted"] for result in results) == [False, True]
    assert [result["patients"] for result in results] == [1, 1]
    with Session(migrated) as session:
        assert session.scalar(select(func.count(Patient.id))) == 1
        assert session.scalar(select(Patient)).code.endswith("-P001")
        assert session.scalar(select(AuditLog)).details["split"] == "train"
        assert session.scalar(select(func.count(AuditLog.id))) == 1
        assert session.scalar(select(func.count(ExtractionRun.id))) == 0
        measurement = session.scalar(select(LesionMeasurement))
        assert measurement.current_size_mm is None
        assert measurement.source == "synthetic_reference"
        assert (
            measurement.review_status
            == measurement.document.processing_status
            == "pending"
        )
        assert measurement.document.synthetic_reference_text.startswith("Nodule")
        assert measurement.lesion.selected_role == "unknown"


def test_seed_rolls_back_on_inconsistent_links(migrated, corpus):
    path = corpus / "annotations/reports.jsonl"
    row = json.loads(path.read_text(encoding="utf-8"))
    row["lesion_links"]["L001"] = "absent-lesion"
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(KeyError, match="absent-lesion"):
        seed_demo(migrated, corpus)
    with Session(migrated) as session:
        assert session.scalar(select(func.count(Patient.id))) == 0
        assert session.scalar(select(func.count(MedicalDocument.id))) == 0
        assert session.scalar(select(func.count(AuditLog.id))) == 0
