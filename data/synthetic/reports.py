from dataclasses import dataclass
from datetime import date
from string import Formatter

from .cases import Observation, Patient


@dataclass(frozen=True)
class Template:
    code: str
    heading: str
    identification: str
    finding: str
    measurement: str
    comparison: str
    chronological: bool = False


DEVELOPMENT_TEMPLATES = (
    Template(
        "structured_follow_up",
        "TDM de surveillance",
        "Patient {patient} - examen du {date}\nIndication : {indication}.",
        "Résultat : {term} {organ}, siège {location}{identifier}{designation}{appearance}.",
        "Au bilan : {current} ({axis}).",
        "{current_time} : {current} ({axis}), {previous_time} {previous} ({prior_axis}).",
    ),
    Template(
        "descriptive_summary",
        "Description des constatations au scanner",
        "Dossier {patient} | Acquisition du {date}\nMotif : {indication}.",
        "Observation : {term} {organ} ({location}){identifier}{designation}{appearance}.",
        "Diamètre retenu : {current} selon le {axis}.",
        "Le {axis} est de {current} {current_time}. Il était de {previous} {previous_time} ({prior_axis}).",
    ),
    Template(
        "comparison_sheet",
        "Scanner comparatif oncologique",
        "Date d'acquisition {date} | Code patient {patient}\nContexte : {indication}.",
        "Foyer étudié : {term} {organ}, localisation {location}{identifier}{designation}{appearance}.",
        "Mesure relevée ({axis}) : {current}.",
        "{current_time} {current} en {axis}. Valeur {previous_time} : {previous} en {prior_axis}.",
    ),
)
TEST_TEMPLATES = (
    Template(
        "chronological_reading",
        "Relecture chronologique tomodensitométrique",
        "Lecture du {date} pour le dossier fictif {patient}\nDemande clinique : {indication}.",
        "Territoire {location} / repérage : {term} {organ}{identifier}{designation}{appearance}.",
        "Au temps étudié, le {axis} est chiffré à {current}.",
        "{previous_time}, le {prior_axis} atteignait {previous}. {current_time}, {current} en {axis}.",
        chronological=True,
    ),
    Template(
        "anatomical_inventory",
        "Inventaire topographique sur coupes TDM",
        "Identifiant d'étude {patient}\nBilan enregistré le {date}. Raison de l'examen : {indication}.",
        "Topographie : {location}. Image de type {term} {organ}{identifier}{designation}{appearance}.",
        "Calibre documenté, {axis} : {current}.",
        "{previous_time} : {previous} sur le {prior_axis}. {current_time} : {current} sur le {axis}.",
        chronological=True,
    ),
)
AXES = {"long": "grand axe", "short": "petit axe"}
DESIGNATIONS = {"target": " (cible)", "non_target": " (non cible)", "unknown": ""}


class ReportText:
    def __init__(self, page: int | None):
        self.page = page
        self.text = ""
        self.entities = []

    def span(self, start: int, end: int) -> dict:
        return {
            "page": self.page,
            "start": start,
            "end": end,
            "text": self.text[start:end],
        }

    def append(self, pattern: str, **fields: str) -> dict[str, dict]:
        positions = {}
        for literal, field, _, _ in Formatter().parse(pattern):
            self.text += literal
            if field is not None:
                start = len(self.text)
                self.text += fields[field]
                if fields[field]:
                    positions[field] = self.span(start, len(self.text))
        self.text += "\n"
        return positions

    def tag(self, label: str, span: dict) -> None:
        self.entities.append({"label": label, **span})

    def tag_measurement(self, span: dict) -> None:
        value, _ = span["text"].split(" ")
        start, end = span["start"], span["end"]
        self.tag("MEASUREMENT", self.span(start, start + len(value)))
        self.tag("UNIT", self.span(start + len(value) + 1, end))


def format_measurement(size_mm: int, unit: str) -> str:
    if unit == "mm":
        return f"{size_mm} mm"
    return f"{size_mm // 10},{size_mm % 10} cm"


def write_measurements(
    report: ReportText, template: Template, observation: Observation, evidence: dict
) -> tuple[str, str]:
    axis = observation.lesion.site.axis
    fields = {}
    if observation.size_mm is not None:
        fields.update(
            current=format_measurement(observation.size_mm, observation.current_unit),
            axis=AXES[axis],
        )
    if observation.previous_mm is not None:
        fields.update(
            previous=format_measurement(
                observation.previous_mm, observation.previous_unit
            ),
            prior_axis=AXES[axis],
        )

    if "current" in fields and "previous" in fields:
        if template.chronological:
            current_time, previous_time = (
                "Lors de cette lecture",
                "Sur l'examen précédent",
            )
        else:
            current_time, previous_time = (
                "Actuellement",
                "contre" if template.code == "structured_follow_up" else "antérieure",
            )
            if template.code == "descriptive_summary":
                current_time, previous_time = "aujourd'hui", "au contrôle antérieur"
        spans = report.append(
            template.comparison,
            **fields,
            current_time=current_time,
            previous_time=previous_time,
        )
    elif "current" in fields:
        spans = report.append(template.measurement, **fields)
    elif "previous" in fields:
        pattern = (
            "{previous_time}, calibre de {previous} ({prior_axis})."
            if template.chronological
            else "Mesure {previous_time} : {previous} ({prior_axis})."
        )
        spans = report.append(
            pattern,
            **fields,
            previous_time="À la visite précédente"
            if template.chronological
            else "antérieure",
        )
    else:
        spans = {}

    for key in ("current_time", "previous_time"):
        if key in spans:
            report.tag("TEMPORAL_REFERENCE", spans[key])
    for measure_key, axis_key, role in (
        ("current", "axis", "current"),
        ("previous", "prior_axis", "previous"),
    ):
        if measure_key in spans:
            report.tag_measurement(spans[measure_key])
            evidence[f"{role}_size_mm"] = spans[measure_key]
            evidence[f"{role}_axis"] = spans[axis_key]
    return (
        axis if "current" in fields else "unknown",
        axis if "previous" in fields else "unknown",
    )


def write_observation(
    report: ReportText,
    template: Template,
    observation: Observation,
    local_id: str,
    visit: int,
) -> dict:
    start = len(report.text)
    lesion = observation.lesion
    identifier = lesion.reported_id if observation.mention_id else None
    first_appearance = visit > 0 and visit == lesion.first_visit
    spans = report.append(
        template.finding,
        term=lesion.site.lesion_term,
        organ=lesion.site.adjective,
        location=lesion.site.location,
        identifier=f" [repère {identifier}]" if identifier else "",
        designation=DESIGNATIONS[observation.designation],
        appearance=" (nouveau foyer à cette visite)" if first_appearance else "",
    )
    report.tag("LESION", spans["term"])
    report.tag("ORGAN", spans["organ"])
    report.tag("ANATOMICAL_LOCATION", spans["location"])
    evidence = {"organ": spans["organ"], "location": spans["location"]}
    if identifier:
        evidence["reported_lesion_id"] = spans["identifier"]
    if observation.designation != "unknown":
        evidence["lesion_type"] = spans["designation"]

    if observation.size_mm is None:
        patterns = {
            "absent": (
                "Ce foyer a disparu au bilan courant.",
                "Il n'est plus individualisable sur les coupes du jour.",
            ),
            "uncertain": (
                "La persistance de cette image est incertaine.",
                "La réalité du foyer demeure douteuse sur cette série.",
            ),
            "present": (
                "Toujours visible, diamètre non renseigné.",
                "Le foyer reste repérable sans mesure exploitable.",
            ),
        }
        development, holdout = patterns[observation.presence]
        status = report.append(
            "{status}", status=holdout if template.chronological else development
        )
        evidence["presence"] = status["status"]

    current_axis, previous_axis = write_measurements(
        report, template, observation, evidence
    )
    evidence["mention"] = report.span(start, len(report.text) - 1)
    evidence.setdefault("presence", evidence["mention"])
    report.append("")
    return {
        "lesion_id": local_id,
        "reported_lesion_id": identifier,
        "organ": lesion.site.organ,
        "location": lesion.site.location,
        "lesion_type": observation.designation,
        "presence": observation.presence,
        "current_size_mm": observation.size_mm,
        "previous_size_mm": observation.previous_mm,
        "current_axis": current_axis,
        "previous_axis": previous_axis,
        "source_evidence": evidence,
        "requires_review": bool(observation.review_reasons),
        "review_reasons": list(observation.review_reasons),
    }


def render_report(
    patient: Patient,
    exam_date: date,
    visit: int,
    document_id: str,
    document_format: str,
    template: Template,
    observations: list[Observation],
) -> dict:
    report = ReportText(None if document_format == "txt" else 1)
    report.append("DOCUMENT FICTIF - DONNÉES SYNTHÉTIQUES")
    report.append(template.heading)
    header = report.append(
        template.identification,
        patient=patient.patient_id,
        date=exam_date.strftime("%d/%m/%Y"),
        indication=patient.context.indication,
    )
    evidence = {"patient_id": header["patient"], "exam_date": header["date"]}
    report.tag("DATE", header["date"])
    report.append("")

    labels = [
        write_observation(report, template, observation, f"L{index:03d}", visit)
        for index, observation in enumerate(observations, start=1)
    ]
    negated_findings = []
    if patient.scenario == "negated_finding":
        start = len(report.text)
        pattern = (
            "Pas de {term} {organ} visible."
            if not template.chronological
            else "Le territoire {organ} est indemne de {term} visible."
        )
        negated = report.append(pattern, term="lésion", organ="surrénalienne")
        report.tag("LESION", negated["term"])
        report.tag("ORGAN", negated["organ"])
        negated_findings.append(report.span(start, len(report.text) - 1))

    if patient.scenario == "new_lesion" and visit == 1:
        new_lesions = True
        conclusion = (
            "Nouvelle {term} signalée.",
            "Un nouveau site de {term} est individualisé.",
        )
    elif patient.scenario == "uncertain_finding" and visit == 1:
        new_lesions = None
        conclusion = (
            "Une nouvelle {term} ne peut être exclue.",
            "Doute sur l'apparition d'une autre {term}.",
        )
    elif (visit + int(patient.patient_id[1:])) % 5 == 0:
        new_lesions, conclusion = None, None
    else:
        new_lesions = False
        conclusion = (
            "Aucune nouvelle {term} identifiée.",
            "Recherche de nouveaux foyers : absence de nouvelle {term}.",
        )
    if conclusion:
        start = len(report.text)
        development, holdout = conclusion
        spans = report.append(
            holdout if template.chronological else development, term="lésion"
        )
        report.tag("LESION", spans["term"])
        evidence["new_lesions"] = report.span(start, len(report.text) - 1)

    return {
        "text": report.text.rstrip("\n") + "\n",
        "extraction": {
            "schema_version": "0.1.0",
            "document_id": document_id,
            "patient_id": patient.patient_id,
            "exam_date": exam_date.isoformat(),
            "lesions": labels,
            "new_lesions": new_lesions,
            "validation_status": "pending",
            "source_evidence": evidence,
        },
        "entities": sorted(report.entities, key=lambda entity: entity["start"]),
        "negated_findings": negated_findings,
        "lesion_links": {
            label["lesion_id"]: item.lesion.lesion_id
            for label, item in zip(labels, observations, strict=True)
        },
    }
