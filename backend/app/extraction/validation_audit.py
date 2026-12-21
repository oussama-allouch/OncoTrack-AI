"""Persist validation provenance using the existing audit table."""

from collections import Counter

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from ..models import AuditLog


def validation_event(report: dict, actor_user_id: int | None = None) -> AuditLog:
    counts = Counter(issue["code"] for issue in report["issues"])
    return AuditLog(
        actor_user_id=actor_user_id,
        action="validate_extraction",
        entity_type="extraction_validation",
        entity_key=report["document_sha256"],
        details={
            "validator_version": report["validator_version"],
            "status": report["status"],
            "normalized_text_sha256": report["normalized_text_sha256"],
            "extraction_sha256": report["extraction_sha256"],
            "issue_counts": dict(counts),
        },
    )


def record_validation(engine: Engine, report: dict) -> int:
    with Session(engine) as session, session.begin():
        event = validation_event(report)
        session.add(event)
        session.flush()
        audit_id = event.id
    return audit_id
