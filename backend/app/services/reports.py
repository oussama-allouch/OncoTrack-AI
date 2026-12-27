"""Build reviewable drafts from source-backed observations and deterministic RECIST."""

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..api.errors import ApiError
from ..api.schemas import TargetRequest
from ..data import clinical, reports, reviews
from ..models import ExtractionReview, GeneratedReport, Patient, RecistAssessment
from . import report_pdf
from .reviews import reviewed_assessment


CATEGORIES = {
    "CR": "Réponse complète des cibles",
    "PR": "Réponse partielle des cibles",
    "SD": "Stabilité des cibles",
    "PD": "Progression des cibles",
    "NE": "Cibles non évaluables",
}
ORGANS = {
    "lung": "Poumon",
    "liver": "Foie",
    "breast": "Sein",
    "colon": "Côlon",
    "rectum": "Rectum",
    "lymph_node": "Ganglion",
    "other": "Autre",
    "unknown": "Inconnu",
}
PRESENCE = {
    "present": "présente",
    "absent": "absente",
    "uncertain": "incertaine",
    "unknown": "inconnue",
}
AXES = {"long": "grand axe", "short": "petit axe", "unknown": "axe inconnu"}


def measurement(value) -> str:
    return "inconnue" if value is None else f"{value} mm"


def finding_text(result: dict) -> list[str]:
    return [
        "RECIST 1.1 · Lésions cibles",
        f"{result['category']} · {CATEGORIES[result['category']]}",
        f"Référence {result['baseline_examination_id']} · {measurement(result['baseline_sum_mm'])}",
        f"Nadir antérieur {result['nadir_examination_id'] or 'inconnu'} · {measurement(result['nadir_sum_mm'])}",
        f"Examen actuel {result['current_examination_id']} · {measurement(result['current_sum_mm'])}",
        *(
            f"Somme {row['examination_id']} · {measurement(row['sum_mm'])}"
            for row in result["comparison_sums"]
        ),
        "Les nouvelles lésions font l’objet d’une lecture distincte.",
        *(
            f"Motif bloquant [{item['code']}] · {item['examination_id'] or 'dossier'}"
            f" · {item['lesion_id'] or 'examen'} · {item['message']}"
            for item in result["blocking_reasons"]
        ),
        *(
            f"Alerte [{item['code']}] · {item['message']}"
            for item in result["warnings"]
        ),
        "",
    ]


def observations(row: ExtractionReview, index: int):
    record = row.run.document
    exam = record.examination
    validation = row.result["validation"]
    if validation["document_sha256"] != record.sha256:
        raise ApiError(409, "The reviewed source changed")
    report = row.result["extraction"]
    marks = {
        "mention": "mention",
        "current_size_mm": "mesure actuelle",
        "previous_size_mm": "mesure antérieure",
        "presence": "présence",
    }
    source = {
        "reference": f"S{index}",
        "document_id": record.id,
        "document_code": record.code,
        "filename": record.filename,
        "sha256": record.sha256,
        "normalized_text_sha256": validation["normalized_text_sha256"],
        "extraction_sha256": validation["extraction_sha256"],
        "review_id": row.id,
        "run_id": row.run.id,
        "method": row.run.method,
        "examination_id": exam.id,
        "examination_code": exam.code,
        "exam_date": exam.exam_date.isoformat(),
    }
    lines = [
        f"[S{index}] {source['exam_date']} · {exam.code} · {exam.modality}",
        f"{record.filename} · {record.code} · {row.run.method} · Relecture #{row.id}",
    ]
    excerpts = [
        f"[S{index}] {record.code} · SHA-256 du fichier {record.sha256}",
        f"SHA-256 du texte normalisé {validation['normalized_text_sha256']}",
        f"SHA-256 de l’extraction relue {validation['extraction_sha256']}",
    ]
    for ordinal, lesion in enumerate(report["lesions"], 1):
        ref = f"S{index}.{ordinal}"
        lines.append(
            f"[{ref}] {lesion['lesion_id']} · {ORGANS[lesion['organ']]} · "
            f"{lesion['location'] or 'localisation inconnue'} · {PRESENCE[lesion['presence']]}"
            f" · Actuelle {measurement(lesion['current_size_mm'])} ({AXES[lesion['current_axis']]})"
            f" · Antérieure {measurement(lesion['previous_size_mm'])} ({AXES[lesion['previous_axis']]})"
        )
        for field, label in marks.items():
            span = lesion["source_evidence"].get(field)
            if span:
                page = f"page {span['page']}" if span["page"] is not None else "texte"
                excerpts.append(
                    f"[{ref}] {label} · {page} · {span['start']}–{span['end']}"
                )
                excerpts.append(span["text"])
    if not report["lesions"]:
        lines.append("Aucune observation dans cette extraction relue.")
    new = {True: "signalées", False: "aucune signalée", None: "inconnues"}
    lines.append(f"[S{index}.N] Nouvelles lésions · {new[report['new_lesions']]}")
    span = report["source_evidence"].get("new_lesions")
    if span:
        page = f"page {span['page']}" if span["page"] is not None else "texte"
        excerpts.extend(
            [f"[S{index}.N] {page} · {span['start']}–{span['end']}", span["text"]]
        )
    if validation["issues"]:
        lines.append(
            "Points signalés lors du contrôle · "
            + ", ".join(sorted({issue["code"] for issue in validation["issues"]}))
        )
    return source, lines, excerpts


def create(db: Session, patient_id: int, selection: int | TargetRequest, actor: int):
    patient = clinical.required(db, Patient, patient_id)
    if not patient.is_synthetic:
        raise ApiError(422, "Sourced drafts require a synthetic patient")
    assessment = None
    targets = None
    result = None
    if isinstance(selection, TargetRequest):
        rows, result = reviewed_assessment(db, patient_id, selection, actor)
        targets = selection.targets
    else:
        rows = reviews.selected(db, patient_id, [selection])
    exams = [row.run.document.examination for row in rows]

    lines = [
        "Pré-compte rendu oncologique",
        f"Patient synthétique · {patient.code}",
        "",
        "Observations des comptes rendus relus",
    ]
    sources, evidence = [], []
    for index, row in enumerate(rows, 1):
        source, observations_text, excerpts = observations(row, index)
        sources.append(source)
        lines.extend([*observations_text, ""])
        evidence.extend([*excerpts, ""])
    if result is not None:
        lines.extend(finding_text(result))
        lines.append("Correspondances confirmées (références S1 à Sn, par examen)")
        for target, links in targets.items():
            lines.append(
                f"{target} · "
                + " · ".join(
                    f"[S{index}] {link or 'observation manquante'}"
                    for index, link in enumerate(links, 1)
                )
            )
        lines.append("")
        nadir = next(
            (exam.id for exam in exams if exam.code == result["nadir_examination_id"]),
            None,
        )
        assessment = RecistAssessment(
            patient_id=patient_id,
            examination_id=exams[-1].id,
            baseline_examination_id=exams[0].id,
            nadir_examination_id=nadir,
            category=result["category"],
            baseline_sum_mm=result["baseline_sum_mm"],
            nadir_sum_mm=result["nadir_sum_mm"],
            current_sum_mm=result["current_sum_mm"],
            explanation=json.loads(json.dumps(result, default=str)),
        )
    content = "\n".join([*lines, "Extraits justificatifs", *evidence])
    if len(content) > 120_000 or len(content.splitlines()) > 2500:
        raise ApiError(422, "The source summary exceeds the report length limit")
    row = GeneratedReport(
        examination_id=exams[-1].id,
        assessment=assessment,
        content=content,
        provenance={"version": 1, "sources": sources},
    )
    return reports.save(
        db,
        row,
        actor,
        "generate_report",
        {"review_ids": [s["review_id"] for s in sources]},
    )


def view(row: GeneratedReport) -> dict:
    return {
        "id": row.id,
        "patient_id": row.examination.patient_id,
        "examination_code": row.examination.code,
        "exam_date": row.examination.exam_date,
        "created_at": row.created_at,
        "content": row.content,
        "review_status": row.review_status,
        "review_reason": row.review_reason,
        "reviewed_at": row.reviewed_at,
        "reviewed_by_id": row.reviewed_by_id,
        "sources": (row.provenance or {}).get("sources", []),
    }


def decide(db: Session, report_id: int, decision: str, reason: str, actor: int):
    row = reports.get(db, report_id, lock=True)
    if row.review_status != "pending" or not row.provenance:
        raise ApiError(409, "Only a pending sourced report can be reviewed")
    if decision == "approved":
        reviews.selected(
            db,
            row.examination.patient_id,
            [s["review_id"] for s in row.provenance["sources"]],
        )
    row.review_status = decision
    row.review_reason = reason.strip()
    row.reviewed_at = datetime.now(timezone.utc)
    row.reviewed_by_id = actor
    return reports.save(db, row, actor, "review_report", {"decision": decision})


def pdf(db: Session, report_id: int, actor: int) -> bytes:
    row = reports.get(db, report_id)
    if row.review_status != "approved" or not row.provenance:
        raise ApiError(409, "Approve the sourced report before exporting")
    metadata = (
        f"Synthèse approuvée le {row.reviewed_at.isoformat()} · Compte {row.reviewed_by_id}"
        f"\nMotif · {row.review_reason}"
    )
    content = report_pdf.render(report_id, row.content, metadata)
    clinical.audit(db, actor, "export_report_pdf", "generated_report", report_id)
    db.commit()
    return content
