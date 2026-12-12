"""Load the training split of the synthetic OncoTrack AI dataset into PostgreSQL."""

import argparse
import json
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path, PurePosixPath

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.core.database import database_engine
from app.models import (
    AuditLog,
    Examination,
    Lesion,
    LesionMeasurement,
    MedicalDocument,
    Patient,
)

DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "data" / "generated"


@dataclass(frozen=True)
class DemoCorpus:
    version: str
    seed: int
    fingerprint: str
    patients: dict[str, dict]
    examinations: dict[str, dict]
    lesions: dict[str, dict]
    reports: dict[str, dict]


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def by_id(rows: list[dict], key: str) -> dict[str, dict]:
    indexed = {row[key]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"Duplicate corpus identifiers for {key}")
    return indexed


def read_demo_corpus(root: Path) -> DemoCorpus:
    root = root.resolve()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if (
        manifest.get("synthetic") is not True
        or manifest.get("dataset_version") != "0.1.0"
    ):
        raise ValueError(
            "Expected a generated OncoTrack AI synthetic dataset version 0.1.0"
        )
    train = json.loads((root / "splits/train.json").read_text(encoding="utf-8"))
    train_ids = set(train["patient_ids"])
    if not train_ids:
        raise ValueError("The training split is empty")

    patients = by_id(
        [
            row
            for row in read_jsonl(root / "synthetic/patients.jsonl")
            if row["patient_id"] in train_ids
        ],
        "patient_id",
    )
    examinations = by_id(
        [
            row
            for row in read_jsonl(root / "synthetic/examinations.jsonl")
            if row["patient_id"] in train_ids
        ],
        "exam_id",
    )
    lesions = by_id(
        [
            row
            for row in read_jsonl(root / "synthetic/lesions.jsonl")
            if row["patient_id"] in train_ids
        ],
        "lesion_id",
    )
    reports = by_id(
        [
            row
            for row in read_jsonl(root / "annotations/reports.jsonl")
            if row["exam_id"] in examinations
        ],
        "exam_id",
    )
    if (
        patients.keys() != train_ids
        or {row["patient_id"] for row in examinations.values()} != train_ids
        or len(examinations) != train["exam_count"]
        or reports.keys() != examinations.keys()
    ):
        raise ValueError(
            "Training patients, exams and report annotations do not match the corpus"
        )

    reports_root = (root / "synthetic/reports").resolve()
    if not reports_root.is_relative_to(root):
        raise ValueError("The report directory must be inside the dataset directory")
    for exam_id, report in reports.items():
        relative_path = PurePosixPath(report["path"])
        path = (root / relative_path).resolve()
        if relative_path.is_absolute() or not path.is_relative_to(reports_root):
            raise ValueError(
                f"Report for {exam_id} escapes the dataset report directory"
            )
        annotation = report["extraction"]
        exam = examinations[exam_id]
        if any(
            annotation[field] != exam[field]
            for field in ("document_id", "patient_id", "exam_date")
        ):
            raise ValueError(f"Annotation does not match examination {exam_id}")
        clean_links = {item["lesion_id"] for item in annotation["lesions"]}
        if clean_links != report["lesion_links"].keys() or len(clean_links) != len(
            annotation["lesions"]
        ):
            raise ValueError(f"Incomplete lesion links for {exam_id}")
        media = path.read_bytes()
        report["file_metadata"] = {
            "filename": path.name,
            "sha256": sha256(media).hexdigest(),
            "size_bytes": len(media),
        }

    fingerprint_input = [manifest["seed"], patients, examinations, lesions, reports]
    fingerprint = sha256(
        json.dumps(fingerprint_input, ensure_ascii=False, sort_keys=True).encode(
            "utf-8"
        )
    ).hexdigest()
    return DemoCorpus(
        manifest["dataset_version"],
        manifest["seed"],
        fingerprint,
        patients,
        examinations,
        lesions,
        reports,
    )


def seed_demo(engine: Engine, root: Path) -> dict:
    corpus = read_demo_corpus(root)
    prefix = f"DEMO-{corpus.fingerprint[:16]}-"
    with Session(engine) as session, session.begin():
        # Serialize concurrent imports of this corpus until its audit record commits.
        session.execute(
            select(
                func.pg_advisory_xact_lock(
                    func.hashtext(f"oncotrack-demo:{corpus.fingerprint}")
                )
            )
        )
        existing = session.scalar(
            select(AuditLog).where(
                AuditLog.entity_type == "synthetic_dataset",
                AuditLog.entity_key == corpus.fingerprint,
                AuditLog.action == "seed_demo",
            )
        )
        if existing is not None:
            return {"inserted": False, **existing.details["counts"]}

        patients = {
            key: Patient(
                code=prefix + key, cancer_context=row["context"], is_synthetic=True
            )
            for key, row in corpus.patients.items()
        }
        session.add_all(patients.values())
        session.flush()

        examinations = {
            key: Examination(
                code=prefix + key,
                patient_id=patients[row["patient_id"]].id,
                exam_date=date.fromisoformat(row["exam_date"]),
                modality=row["modality"],
                slice_thickness_mm=row["slice_thickness_mm"],
                is_baseline=row["baseline"],
            )
            for key, row in corpus.examinations.items()
        }
        session.add_all(examinations.values())
        session.flush()

        lesions = {
            key: Lesion(
                code=prefix + key,
                patient_id=patients[row["patient_id"]].id,
                first_examination_id=examinations[row["first_exam_id"]].id,
                organ=row["organ"],
                location=row["location"],
            )
            for key, row in corpus.lesions.items()
        }
        documents = {
            exam_id: MedicalDocument(
                code=prefix + row["extraction"]["document_id"],
                examination_id=examinations[exam_id].id,
                storage_key=row["path"],
                format=row["format"],
                synthetic_reference_text=row["text"],
                **row["file_metadata"],
            )
            for exam_id, row in corpus.reports.items()
        }
        session.add_all(lesions.values())
        session.add_all(documents.values())
        session.flush()

        measurements = [
            LesionMeasurement(
                patient_id=examinations[exam_id].patient_id,
                examination_id=examinations[exam_id].id,
                lesion_id=lesions[row["lesion_links"][item["lesion_id"]]].id,
                document_id=documents[exam_id].id,
                presence=item["presence"],
                current_size_mm=item["current_size_mm"],
                previous_size_mm=item["previous_size_mm"],
                current_axis=item["current_axis"],
                previous_axis=item["previous_axis"],
                reported_role=item["lesion_type"],
                source_evidence=item["source_evidence"],
                source="synthetic_reference",
            )
            for exam_id, row in corpus.reports.items()
            for item in row["extraction"]["lesions"]
        ]
        session.add_all(measurements)
        counts = {
            "patients": len(patients),
            "examinations": len(examinations),
            "documents": len(documents),
            "lesions": len(lesions),
            "measurements": len(measurements),
        }
        session.add(
            AuditLog(
                action="seed_demo",
                entity_type="synthetic_dataset",
                entity_key=corpus.fingerprint,
                details={
                    "version": corpus.version,
                    "seed": corpus.seed,
                    "split": "train",
                    "counts": counts,
                },
            )
        )
    return {"inserted": True, **counts}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    args = parser.parse_args()
    engine = database_engine()
    try:
        counts = seed_demo(engine, args.dataset)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Could not load synthetic dataset: {error}\n")
    finally:
        engine.dispose()
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
