"""Generate the Day 03 OncoTrack AI corpus from the repository root."""

import argparse
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from .cases import SPLIT_SIZES_PER_CONTEXT, make_lesions, make_patients, observe
from .documents import write_document
from .reports import DEVELOPMENT_TEMPLATES, TEST_TEMPLATES, render_report


DEFAULT_SEED = 20261211
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "generated"
FORMAT_CYCLE = (
    "txt",
    "digital_pdf",
    "txt",
    "scanned_pdf",
    "txt",
    "digital_pdf",
    "txt",
    "txt",
    "digital_pdf",
    "txt",
)
TEMPLATES_BY_SPLIT = {
    "train": DEVELOPMENT_TEMPLATES,
    "validation": DEVELOPMENT_TEMPLATES,
    "test": TEST_TEMPLATES,
}


def write_json(path: Path, value: dict) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


def populate(output: Path, seed: int) -> dict:
    reports = output / "synthetic" / "reports"
    annotations_dir = output / "annotations"
    splits_dir = output / "splits"
    for directory in (reports, annotations_dir, splits_dir):
        directory.mkdir(parents=True)

    random = Random(seed)
    patients = []
    exams = []
    lesions = []
    annotations = []
    split_counts = Counter()
    format_counts = Counter()
    split_members: dict[str, list[str]] = {
        split: [] for split in SPLIT_SIZES_PER_CONTEXT
    }
    observed_templates: dict[str, set[str]] = {
        split: set() for split in SPLIT_SIZES_PER_CONTEXT
    }

    for patient in make_patients(random):
        patient_id, split = patient.patient_id, patient.split
        split_members[split].append(patient_id)
        patients.append(
            {
                "patient_id": patient_id,
                "context": patient.context.code,
                "scenario": patient.scenario,
            }
        )
        patient_lesions = make_lesions(patient, random)
        lesions.extend(
            {
                "lesion_id": lesion.lesion_id,
                "patient_id": patient_id,
                "organ": lesion.site.organ,
                "location": lesion.site.location,
                "first_exam_id": f"{patient_id}-E{lesion.first_visit + 1:02d}",
            }
            for lesion in patient_lesions
        )
        exam_date = date(2024, 1, 1) + timedelta(days=random.randrange(240))
        previous_sizes: dict[str, int] = {}
        for visit in range(patient.exam_count):
            exam_id = f"{patient_id}-E{visit + 1:02d}"
            document_id = f"DOC-{exam_id}"
            template = random.choice(TEMPLATES_BY_SPLIT[split])
            document_format = FORMAT_CYCLE[split_counts[split] % len(FORMAT_CYCLE)]
            extension = "txt" if document_format == "txt" else "pdf"
            path = reports / f"{document_id}.{extension}"
            observations = observe(
                patient, patient_lesions, visit, previous_sizes, random
            )
            result = render_report(
                patient,
                exam_date,
                visit,
                document_id,
                document_format,
                template,
                observations,
            )
            write_document(
                path, document_format, result["text"], random.getrandbits(64)
            )

            exams.append(
                {
                    "exam_id": exam_id,
                    "patient_id": patient_id,
                    "exam_date": exam_date.isoformat(),
                    "baseline": visit == 0,
                    "modality": "CT",
                    "slice_thickness_mm": 3,
                    "document_id": document_id,
                }
            )
            annotations.append(
                {
                    "exam_id": exam_id,
                    "format": document_format,
                    "path": path.relative_to(output).as_posix(),
                    "template_id": template.code,
                    **result,
                }
            )
            split_counts[split] += 1
            format_counts[document_format] += 1
            observed_templates[split].add(template.code)
            previous_sizes = {
                item.lesion.lesion_id: item.size_mm
                for item in observations
                if item.size_mm is not None
            }
            exam_date += timedelta(days=random.randint(35, 83))

    write_jsonl(output / "synthetic" / "patients.jsonl", patients)
    write_jsonl(output / "synthetic" / "examinations.jsonl", exams)
    write_jsonl(output / "synthetic" / "lesions.jsonl", lesions)
    write_jsonl(annotations_dir / "reports.jsonl", annotations)
    for split, members in split_members.items():
        write_json(
            splits_dir / f"{split}.json",
            {
                "patient_ids": members,
                "exam_count": split_counts[split],
                "template_ids": sorted(observed_templates[split]),
            },
        )

    manifest = {
        "dataset_version": "0.1.0",
        "seed": seed,
        "language": "fr",
        "synthetic": True,
        "counts": {
            "patients": len(patients),
            "examinations": len(exams),
            "lesions": len(lesions),
        },
        "formats": dict(sorted(format_counts.items())),
        "splits": {
            split: {"patients": len(members), "examinations": split_counts[split]}
            for split, members in split_members.items()
        },
    }
    write_json(output / "manifest.json", manifest)
    return manifest


def generate(output: Path, seed: int) -> dict:
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".oncotrack-", dir=output.parent) as staging:
        dataset = Path(staging) / "dataset"
        manifest = populate(dataset, seed)
        if output.exists():
            raise FileExistsError(f"Output already exists: {output}")
        dataset.rename(output)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        manifest = generate(args.output, args.seed)
    except FileExistsError as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
