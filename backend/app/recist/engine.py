"""Deterministic RECIST 1.1 target-lesion assessment within the project scope."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from decimal import Context, Decimal, ROUND_HALF_UP, localcontext

from .schema import AssessmentInput, Examination, Observation, SelectedLesion


ZERO = Decimal(0)


@dataclass(frozen=True)
class Issue:
    code: str
    message: str
    examination_id: str | None = None
    lesion_id: str | None = None


@dataclass(frozen=True)
class Contribution:
    lesion_id: str
    organ: str
    document_id: str
    review_status: str
    presence: str
    measured_mm: Decimal | None
    effective_mm: Decimal
    axis: str
    derived_zero: bool
    source_evidence: dict

    @property
    def normal(self) -> bool:
        return (
            self.effective_mm < 10
            if self.organ == "lymph_node"
            else self.presence == "absent"
        )


@dataclass(frozen=True)
class VisitTotal:
    examination: Examination
    contributions: tuple[Contribution, ...]
    sum_mm: Decimal


def percent_change(value: Decimal, reference: Decimal) -> Decimal | None:
    if reference == ZERO:
        return None
    return (100 * (value - reference) / reference).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )


def check_selection(case: AssessmentInput, issues: list[Issue]) -> None:
    if not 1 <= len(case.targets) <= 5:
        issues.append(
            Issue("target_count", "Select between one and five target lesions.")
        )
    ids = Counter(target.lesion_id for target in case.targets)
    organs = Counter(target.organ for target in case.targets)
    for target in case.targets:
        if ids[target.lesion_id] > 1:
            issues.append(
                Issue(
                    "duplicate_target",
                    "Target identities must be unique.",
                    lesion_id=target.lesion_id,
                )
            )
        if target.patient_id != case.patient_id:
            issues.append(
                Issue(
                    "target_patient_mismatch",
                    "The target belongs to another patient.",
                    lesion_id=target.lesion_id,
                )
            )
        if target.selected_role != "target" or not (
            target.selected_by and target.selected_by.strip()
        ):
            issues.append(
                Issue(
                    "unconfirmed_selection",
                    "A reviewer must select the target.",
                    lesion_id=target.lesion_id,
                )
            )
        if target.organ == "unknown":
            issues.append(
                Issue(
                    "unknown_organ",
                    "The organ must be established.",
                    lesion_id=target.lesion_id,
                )
            )
        if organs[target.organ] > 2:
            issues.append(
                Issue(
                    "organ_target_limit",
                    "At most two targets can belong to an organ group.",
                    lesion_id=target.lesion_id,
                )
            )


def measurement_contribution(
    target: SelectedLesion,
    observation: Observation,
    exam: Examination,
    *,
    baseline: bool,
    issues: list[Issue],
) -> Contribution | None:
    def reject(code: str, message: str) -> None:
        issues.append(Issue(code, message, exam.examination_id, target.lesion_id))

    if observation.review_status != "validated":
        reject(
            "unvalidated_observation",
            "The target observation requires human validation.",
        )
        return None
    if observation.presence not in ("present", "absent"):
        reject(
            "uncertain_presence",
            "The current presence of the target is unknown or uncertain.",
        )
        return None

    size = observation.current_size_mm
    expected_axis = "short" if target.organ == "lymph_node" else "long"
    required_evidence = {"mention", "presence"}
    if observation.presence == "absent":
        if size not in (None, ZERO):
            reject(
                "absence_conflict",
                "A confirmed absent target cannot have a positive residual size.",
            )
            return None
        effective = ZERO
        if size is not None:
            required_evidence.add("current_size_mm")
    else:
        if size is None:
            reject(
                "missing_measurement",
                "A visible target needs a reliable current measurement.",
            )
            return None
        if size <= ZERO:
            reject(
                "invalid_measurement", "A visible target needs a positive measurement."
            )
            return None
        if observation.current_axis != expected_axis:
            reject(
                "invalid_axis",
                "The reviewed measurement axis is unsuitable or unknown for this target.",
            )
            return None
        effective = size
        required_evidence.update(("current_size_mm", "current_axis"))

    if baseline and effective < (15 if target.organ == "lymph_node" else 10):
        reject(
            "baseline_ineligible",
            "The target does not meet the baseline measurability threshold.",
        )
        return None
    if not required_evidence <= observation.source_evidence.keys():
        reject(
            "missing_provenance",
            "The reviewed observation requires its measurement or absence evidence.",
        )
        return None
    mention = observation.source_evidence["mention"]
    for span in observation.source_evidence.values():
        if (
            span.page != mention.page
            or not mention.start <= span.start < span.end <= mention.end
            or mention.text[span.start - mention.start : span.end - mention.start]
            != span.text
            or len(span.text) != span.end - span.start
        ):
            reject(
                "invalid_provenance",
                "The observation evidence is internally inconsistent.",
            )
            return None
    return Contribution(
        lesion_id=target.lesion_id,
        organ=target.organ,
        document_id=observation.document_id,
        review_status=observation.review_status,
        presence=observation.presence,
        measured_mm=size,
        effective_mm=effective,
        axis=observation.current_axis,
        derived_zero=observation.presence == "absent" and size is None,
        source_evidence={
            key: span.model_dump(mode="json")
            for key, span in observation.source_evidence.items()
        },
    )


def sum_visit(
    exam: Examination, case: AssessmentInput, issues: list[Issue]
) -> VisitTotal | None:
    if exam.patient_id != case.patient_id:
        issues.append(
            Issue(
                "examination_patient_mismatch",
                "The examination belongs to another patient.",
                exam.examination_id,
            )
        )
        return None
    if (
        not exam.comparable
        or exam.modality.upper() not in ("CT", "TDM")
        or exam.slice_thickness_mm is None
        or not ZERO < exam.slice_thickness_mm <= 5
    ):
        issues.append(
            Issue(
                "incomparable_examination",
                "A comparable CT acquisition with established slice thickness of at most 5 mm is required.",
                exam.examination_id,
            )
        )
        return None
    before = len(issues)
    observations = defaultdict(list)
    for observation in exam.observations:
        observations[observation.lesion_id].append(observation)
    contributions = []
    for target in case.targets:
        matched = observations[target.lesion_id]
        if len(matched) != 1:
            code = "missing_observation" if not matched else "duplicate_observation"
            issues.append(
                Issue(
                    code,
                    "Exactly one reviewed observation is required per target at each visit.",
                    exam.examination_id,
                    target.lesion_id,
                )
            )
            continue
        item = measurement_contribution(
            target,
            matched[0],
            exam,
            baseline=exam.examination_id == case.baseline_examination_id,
            issues=issues,
        )
        if item is not None:
            contributions.append(item)
    if len(issues) != before:
        return None
    return VisitTotal(
        exam,
        tuple(contributions),
        sum((item.effective_mm for item in contributions), ZERO),
    )


def visit_evidence(total: VisitTotal | None) -> dict | None:
    if total is None:
        return None
    return {
        "examination_id": total.examination.examination_id,
        "exam_date": total.examination.exam_date.isoformat(),
        "measurements": [asdict(item) for item in total.contributions],
    }


def _assess(case: AssessmentInput) -> dict:
    issues: list[Issue] = []
    warnings: list[Issue] = []
    check_selection(case, issues)
    examinations = {exam.examination_id: exam for exam in case.examinations}
    if len(examinations) != len(case.examinations):
        issues.append(
            Issue("duplicate_examination", "Examination identifiers must be unique.")
        )
    baseline_exam = examinations.get(case.baseline_examination_id)
    current_exam = examinations.get(case.current_examination_id)
    new_lesions = (
        current_exam.new_lesions
        if current_exam is not None
        and current_exam.patient_id == case.patient_id
        and len(examinations) == len(case.examinations)
        else None
    )
    if new_lesions is True:
        warnings.append(
            Issue(
                "new_lesions_reported",
                "A new-lesion indication requires separate review.",
                case.current_examination_id,
            )
        )
    elif new_lesions is None:
        warnings.append(
            Issue(
                "new_lesions_unknown",
                "The new-lesion status is unknown or uncertain.",
                case.current_examination_id,
            )
        )

    if baseline_exam is None or current_exam is None:
        issues.append(
            Issue(
                "missing_reference_examination",
                "Both the explicit baseline and current examination are required.",
            )
        )
    elif current_exam.exam_date <= baseline_exam.exam_date:
        issues.append(
            Issue(
                "invalid_chronology",
                "The current examination must occur after baseline.",
            )
        )
    totals: dict[str, VisitTotal] = {}
    visits: list[Examination] = []
    if not issues and baseline_exam is not None and current_exam is not None:
        visits = sorted(
            (
                exam
                for exam in case.examinations
                if baseline_exam.exam_date <= exam.exam_date <= current_exam.exam_date
            ),
            key=lambda exam: exam.exam_date,
        )
        if len({exam.exam_date for exam in visits}) != len(visits):
            issues.append(
                Issue(
                    "ambiguous_chronology",
                    "Multiple examinations on the same date require an explicit ordering.",
                )
            )
        else:
            previously_normal = set()
            for exam in visits:
                total = sum_visit(exam, case, issues)
                if total is None:
                    continue
                reappeared = [
                    item
                    for item in total.contributions
                    if not item.normal and item.lesion_id in previously_normal
                ]
                for item in reappeared:
                    issues.append(
                        Issue(
                            "target_reappearance",
                            "The target reappeared or became abnormal again and requires review.",
                            exam.examination_id,
                            item.lesion_id,
                        )
                    )
                if reappeared and exam.examination_id != case.current_examination_id:
                    continue
                totals[exam.examination_id] = total
                previously_normal.update(
                    item.lesion_id for item in total.contributions if item.normal
                )

    baseline = totals.get(case.baseline_examination_id)
    current = totals.get(case.current_examination_id)
    prior_visits = [
        exam for exam in visits if exam.examination_id != case.current_examination_id
    ]
    nadir = None
    if baseline is not None and all(
        exam.examination_id in totals for exam in prior_visits
    ):
        nadir = min(
            (totals[exam.examination_id] for exam in prior_visits),
            key=lambda item: item.sum_mm,
        )

    category, rule = "NE", "not_evaluable"
    next_nadir = None
    if (
        not issues
        and baseline is not None
        and nadir is not None
        and current is not None
    ):
        b, n, c = baseline.sum_mm, nadir.sum_mm, current.sum_mm
        if all(item.normal for item in current.contributions):
            category, rule = "CR", "all_targets_normal_or_absent"
        elif n > ZERO and c - n >= 5 and c >= n * Decimal("1.20"):
            category, rule = "PD", "nadir_increase_at_least_20_percent_and_5_mm"
        elif c <= b * Decimal("0.70"):
            category, rule = "PR", "baseline_decrease_at_least_30_percent"
        else:
            category, rule = "SD", "evaluable_without_cr_pd_pr"
        next_nadir = current if current.sum_mm < nadir.sum_mm else nadir

    return {
        "schema_version": "0.1.0",
        "criteria": "RECIST 1.1",
        "scope": "target_lesions",
        "category": category,
        "rule": rule,
        "review_status": "pending",
        "patient_id": case.patient_id,
        "baseline_examination_id": case.baseline_examination_id,
        "current_examination_id": case.current_examination_id,
        "nadir_examination_id": nadir.examination.examination_id if nadir else None,
        "next_nadir_examination_id": next_nadir.examination.examination_id
        if next_nadir
        else None,
        "baseline_sum_mm": baseline.sum_mm if baseline else None,
        "current_sum_mm": current.sum_mm if current else None,
        "nadir_sum_mm": nadir.sum_mm if nadir else None,
        "next_nadir_sum_mm": next_nadir.sum_mm if next_nadir else None,
        "baseline_change_pct": percent_change(current.sum_mm, baseline.sum_mm)
        if current is not None and baseline is not None
        else None,
        "nadir_change_pct": percent_change(current.sum_mm, nadir.sum_mm)
        if current is not None and nadir is not None
        else None,
        "nadir_change_mm": current.sum_mm - nadir.sum_mm
        if current is not None and nadir is not None
        else None,
        "new_lesions": new_lesions,
        "warnings": [asdict(issue) for issue in warnings],
        "blocking_reasons": [asdict(issue) for issue in issues],
        "targets": [target.model_dump(mode="json") for target in case.targets],
        "comparison_sums": [
            {
                "examination_id": exam.examination_id,
                "sum_mm": totals[exam.examination_id].sum_mm
                if exam.examination_id in totals
                else None,
            }
            for exam in visits
        ],
        "source_measurements": {
            "baseline": visit_evidence(baseline),
            "nadir": visit_evidence(nadir),
            "current": visit_evidence(current),
        },
    }


def assess_targets(case: AssessmentInput) -> dict:
    """Assess explicitly selected, previously reviewed targets using decimal arithmetic."""
    # Decisions and presentation are independent of the caller's decimal context.
    with localcontext(Context(prec=40, rounding=ROUND_HALF_UP)):
        return _assess(case)
