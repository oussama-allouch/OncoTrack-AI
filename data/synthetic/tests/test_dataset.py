import json
import re
import unittest
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator, FormatChecker
from pypdf import PdfReader

from data.synthetic.cases import CONTEXTS, SCENARIOS
from data.synthetic.generate import DEFAULT_SEED, generate


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def snapshot(root: Path) -> dict[Path, bytes]:
    return {
        path.relative_to(root): sha256(path.read_bytes()).digest()
        for path in root.rglob("*")
        if path.is_file()
    }


class SyntheticDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(temporary.name) / "dataset"
        cls.manifest = generate(cls.root, DEFAULT_SEED)
        cls.patients = read_jsonl(cls.root / "synthetic/patients.jsonl")
        cls.exams = read_jsonl(cls.root / "synthetic/examinations.jsonl")
        cls.lesions = read_jsonl(cls.root / "synthetic/lesions.jsonl")
        cls.annotations = read_jsonl(cls.root / "annotations/reports.jsonl")
        cls.patient_by_id = {item["patient_id"]: item for item in cls.patients}
        cls.exam_by_id = {item["exam_id"]: item for item in cls.exams}
        cls.lesion_by_id = {item["lesion_id"]: item for item in cls.lesions}
        cls.splits = {
            split: read_json(cls.root / "splits" / f"{split}.json")
            for split in ("train", "validation", "test")
        }
        cls.annotations_by_patient = defaultdict(list)
        for row in cls.annotations:
            cls.annotations_by_patient[row["extraction"]["patient_id"]].append(row)

    def test_longitudinal_records_and_partitions(self) -> None:
        self.assertEqual(len(self.patient_by_id), len(self.patients))
        self.assertEqual(len(self.patients), 100)
        self.assertEqual(len(self.exam_by_id), len(self.exams))
        self.assertEqual(len(self.lesion_by_id), len(self.lesions))
        self.assertEqual(len(self.exams), len(self.annotations))
        self.assertTrue(300 <= len(self.exams) <= 500)
        self.assertEqual(self.manifest, read_json(self.root / "manifest.json"))
        self.assertEqual(
            len({row["path"] for row in self.annotations}), len(self.annotations)
        )
        self.assertEqual(
            len({row["extraction"]["document_id"] for row in self.annotations}),
            len(self.exams),
        )
        report_paths = {
            path.relative_to(self.root).as_posix()
            for path in (self.root / "synthetic/reports").iterdir()
        }
        self.assertEqual(report_paths, {row["path"] for row in self.annotations})

        seen = set()
        wording = {}
        for split, expected_count in (("train", 60), ("validation", 20), ("test", 20)):
            spec = self.splits[split]
            members = set(spec["patient_ids"])
            self.assertEqual(len(spec["patient_ids"]), expected_count)
            self.assertEqual(len(members), expected_count)
            self.assertFalse(seen & members)
            seen.update(members)
            contexts = Counter(
                self.patient_by_id[patient]["context"] for patient in members
            )
            self.assertEqual(
                contexts,
                {context.code: expected_count // len(CONTEXTS) for context in CONTEXTS},
            )
            self.assertEqual(
                {self.patient_by_id[patient]["scenario"] for patient in members},
                set(SCENARIOS),
            )
            rows = [
                row
                for patient in members
                for row in self.annotations_by_patient[patient]
            ]
            self.assertEqual(len(rows), spec["exam_count"])
            self.assertEqual(
                {row["template_id"] for row in rows}, set(spec["template_ids"])
            )
            self.assertEqual(
                {row["format"] for row in rows}, {"txt", "digital_pdf", "scanned_pdf"}
            )
            wording[split] = {re.sub(r"\d+", "#", row["text"]) for row in rows}
        self.assertEqual(seen, self.patient_by_id.keys())
        development_templates = set(
            self.splits["train"]["template_ids"]
            + self.splits["validation"]["template_ids"]
        )
        self.assertTrue(
            development_templates.isdisjoint(self.splits["test"]["template_ids"])
        )
        self.assertTrue(
            wording["test"].isdisjoint(wording["train"] | wording["validation"])
        )

        for patient, rows in self.annotations_by_patient.items():
            self.assertTrue(3 <= len(rows) <= 5)
            dates = [self.exam_by_id[row["exam_id"]]["exam_date"] for row in rows]
            self.assertEqual(dates, sorted(set(dates)))
            self.assertEqual(
                [self.exam_by_id[row["exam_id"]]["baseline"] for row in rows],
                [True] + [False] * (len(rows) - 1),
            )
            previous = {}
            for row in rows:
                exam = self.exam_by_id[row["exam_id"]]
                self.assertEqual(exam["patient_id"], patient)
                self.assertEqual(exam["document_id"], row["extraction"]["document_id"])
                self.assertEqual(exam["exam_date"], row["extraction"]["exam_date"])
                observed = set()
                current = {}
                for lesion in row["extraction"]["lesions"]:
                    stable_id = row["lesion_links"][lesion["lesion_id"]]
                    self.assertNotIn(stable_id, observed)
                    observed.add(stable_id)
                    self.assertEqual(
                        self.lesion_by_id[stable_id]["patient_id"], patient
                    )
                    self.assertLessEqual(
                        self.lesion_by_id[stable_id]["first_exam_id"], exam["exam_id"]
                    )
                    self.assertEqual(
                        self.lesion_by_id[stable_id]["organ"], lesion["organ"]
                    )
                    if lesion["previous_size_mm"] is not None:
                        self.assertEqual(
                            lesion["previous_size_mm"], previous[stable_id]
                        )
                    if lesion["current_size_mm"] is not None:
                        current[stable_id] = lesion["current_size_mm"]
                self.assertEqual(observed, set(row["lesion_links"].values()))
                previous = current

    def test_contract_ner_and_exact_evidence(self) -> None:
        schema = read_json(
            Path(__file__).resolve().parents[3] / "docs/research/extraction.schema.json"
        )
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        labels = set()
        for row in self.annotations:
            text, extraction = row["text"], row["extraction"]
            validator.validate(extraction)
            spans = (
                list(extraction["source_evidence"].values())
                + row["entities"]
                + row["negated_findings"]
            )
            for lesion in extraction["lesions"]:
                evidence = lesion["source_evidence"]
                spans.extend(evidence.values())
                self.assertEqual(
                    bool(lesion["review_reasons"]), lesion["requires_review"]
                )
                for role in ("current", "previous"):
                    field = f"{role}_size_mm"
                    axis_field = f"{role}_axis"
                    if lesion[field] is None:
                        self.assertNotIn(field, evidence)
                        self.assertEqual(lesion[axis_field], "unknown")
                        continue
                    value, unit = evidence[field]["text"].split()
                    self.assertIn(unit, {"cm", "mm"})
                    self.assertEqual(
                        Decimal(value.replace(",", ".")) * (10 if unit == "cm" else 1),
                        lesion[field],
                    )
                    expected_axis = (
                        "short" if lesion["organ"] == "lymph_node" else "long"
                    )
                    self.assertEqual(lesion[axis_field], expected_axis)
                    self.assertEqual(
                        evidence[axis_field]["text"],
                        "petit axe" if expected_axis == "short" else "grand axe",
                    )
            previous_end = 0
            for entity in row["entities"]:
                self.assertGreaterEqual(entity["start"], previous_end)
                previous_end = entity["end"]
                labels.add(entity["label"])
            for span in spans:
                self.assertEqual(span["page"], None if row["format"] == "txt" else 1)
                self.assertTrue(0 <= span["start"] < span["end"] <= len(text))
                self.assertEqual(text[span["start"] : span["end"]], span["text"])
        self.assertEqual(
            labels,
            {
                "LESION",
                "ORGAN",
                "ANATOMICAL_LOCATION",
                "DATE",
                "MEASUREMENT",
                "UNIT",
                "TEMPORAL_REFERENCE",
            },
        )

    def test_scenarios_have_the_expected_observable_features(self) -> None:
        for patient in self.patients:
            rows = self.annotations_by_patient[patient["patient_id"]]
            at_start, follow_up = (row["extraction"] for row in rows[:2])
            stable_id = f"{patient['patient_id']}-L01"
            baseline, current = (
                next(
                    lesion
                    for lesion in row["extraction"]["lesions"]
                    if row["lesion_links"][lesion["lesion_id"]] == stable_id
                )
                for row in rows[:2]
            )
            match patient["scenario"]:
                case "decrease":
                    self.assertLess(
                        current["current_size_mm"], baseline["current_size_mm"]
                    )
                case "increase":
                    self.assertGreater(
                        current["current_size_mm"], baseline["current_size_mm"]
                    )
                case "stable":
                    self.assertLessEqual(
                        abs(current["current_size_mm"] - baseline["current_size_mm"]), 1
                    )
                case "new_lesion":
                    self.assertIs(follow_up["new_lesions"], True)
                    self.assertEqual(
                        len(follow_up["lesions"]), len(at_start["lesions"]) + 1
                    )
                case "disappearance":
                    self.assertEqual(current["presence"], "absent")
                    self.assertIsNone(current["current_size_mm"])
                case "missing_measurement":
                    self.assertEqual(current["presence"], "present")
                    self.assertIsNone(current["current_size_mm"])
                    self.assertIn("missing_measurement", current["review_reasons"])
                case "uncertain_finding":
                    self.assertEqual(current["presence"], "uncertain")
                    self.assertIsNone(follow_up["new_lesions"])
                    self.assertIn("new_lesions", follow_up["source_evidence"])
                case "same_location":
                    self.assertEqual(
                        len({lesion["location"] for lesion in follow_up["lesions"]}), 1
                    )
                    for lesion in follow_up["lesions"]:
                        self.assertIsNone(lesion["reported_lesion_id"])
                        self.assertIn("ambiguous_association", lesion["review_reasons"])
                case "mixed_units":
                    self.assertTrue(
                        current["source_evidence"]["current_size_mm"]["text"].endswith(
                            " cm"
                        )
                    )
                    self.assertTrue(
                        current["source_evidence"]["previous_size_mm"]["text"].endswith(
                            " mm"
                        )
                    )
                case "negated_finding":
                    self.assertEqual(len(follow_up["lesions"]), 2)
                    self.assertTrue(rows[1]["negated_findings"])

    def test_files_match_declared_formats_and_text(self) -> None:
        self.assertEqual(
            Counter(row["format"] for row in self.annotations), self.manifest["formats"]
        )
        for row in self.annotations:
            path = self.root / row["path"]
            if row["format"] == "txt":
                self.assertEqual(path.read_bytes(), row["text"].encode("utf-8"))
                continue
            reader = PdfReader(path)
            self.assertEqual(len(reader.pages), 1)
            page = reader.pages[0]
            if row["format"] == "scanned_pdf":
                self.assertFalse(page.extract_text().strip())
                self.assertEqual(len(page.images), 1)
            else:
                self.assertEqual(page.extract_text().split(), row["text"].split())

    def test_seed_reproduces_json_txt_and_binary_pdfs(self) -> None:
        repeat = self.root.parent / "repeat"
        self.assertEqual(generate(repeat, DEFAULT_SEED), self.manifest)
        self.assertEqual(snapshot(repeat), snapshot(self.root))

    def test_generator_preserves_existing_output(self) -> None:
        marker = self.root / "manifest.json"
        original = marker.read_bytes()
        with self.assertRaises(FileExistsError):
            generate(self.root, DEFAULT_SEED + 1)
        self.assertEqual(marker.read_bytes(), original)
