from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class Site:
    organ: str
    adjective: str
    location: str
    lesion_term: str

    @property
    def axis(self) -> str:
        return "short" if self.organ == "lymph_node" else "long"


@dataclass(frozen=True)
class Context:
    code: str
    indication: str
    sites: tuple[Site, ...]


LUNG_RIGHT = Site("lung", "pulmonaire", "lobe supérieur droit", "nodule")
LUNG_LEFT = Site("lung", "pulmonaire", "lobe inférieur gauche", "nodule")
LIVER_RIGHT = Site("liver", "hépatique", "segment VI", "lésion")
LIVER_LEFT = Site("liver", "hépatique", "segment II", "lésion")
NODE_CHEST = Site("lymph_node", "ganglionnaire", "chaîne médiastinale", "formation")
NODE_ABDOMEN = Site("lymph_node", "ganglionnaire", "chaîne lombo-aortique", "formation")
NODE_AXILLA = Site("lymph_node", "ganglionnaire", "creux axillaire gauche", "formation")
BREAST_RIGHT = Site("breast", "mammaire", "quadrant supéro-externe droit", "masse")
BREAST_LEFT = Site("breast", "mammaire", "quadrant inféro-interne gauche", "masse")
COLON = Site("colon", "colique", "sigmoïde", "lésion")
RECTUM = Site("rectum", "rectale", "rectum moyen", "lésion")

CONTEXTS = (
    Context(
        "lung_cancer",
        "suivi d'un cancer pulmonaire",
        (LUNG_RIGHT, LUNG_LEFT, NODE_CHEST),
    ),
    Context(
        "breast_cancer",
        "suivi d'un cancer du sein",
        (BREAST_RIGHT, BREAST_LEFT, NODE_AXILLA),
    ),
    Context(
        "liver_lesions",
        "surveillance de lésions du foie",
        (LIVER_RIGHT, LIVER_LEFT, LUNG_LEFT),
    ),
    Context(
        "colorectal_cancer",
        "suivi d'un cancer colorectal",
        (COLON, RECTUM, LIVER_RIGHT),
    ),
    Context(
        "nodal_involvement",
        "suivi d'une atteinte ganglionnaire",
        (NODE_CHEST, NODE_ABDOMEN, LUNG_LEFT),
    ),
)
SCENARIOS = (
    "decrease",
    "stable",
    "increase",
    "new_lesion",
    "disappearance",
    "missing_measurement",
    "uncertain_finding",
    "same_location",
    "mixed_units",
    "negated_finding",
)
SPLIT_SIZES_PER_CONTEXT = {"train": 12, "validation": 4, "test": 4}


@dataclass(frozen=True)
class Patient:
    patient_id: str
    context: Context
    scenario: str
    split: str
    exam_count: int


@dataclass(frozen=True)
class Lesion:
    lesion_id: str
    reported_id: str
    site: Site
    initial_size_mm: int
    first_visit: int


@dataclass(frozen=True)
class Observation:
    lesion: Lesion
    presence: str
    size_mm: int | None
    previous_mm: int | None
    mention_id: bool
    designation: str
    current_unit: str
    previous_unit: str
    review_reasons: tuple[str, ...]


def make_patients(random: Random) -> list[Patient]:
    groups: dict[str, list[tuple[int, Context, int]]] = {
        split: [] for split in SPLIT_SIZES_PER_CONTEXT
    }
    for context_index, context in enumerate(CONTEXTS):
        numbers = list(range(1, 21))
        random.shuffle(numbers)
        start = 0
        for split, count in SPLIT_SIZES_PER_CONTEXT.items():
            for number in numbers[start : start + count]:
                groups[split].append(
                    (context_index * 20 + number, context, 3 + number % 3)
                )
            start += count

    patients = []
    for split, group in groups.items():
        random.shuffle(group)
        scenarios = list(SCENARIOS)
        random.shuffle(scenarios)
        for index, (number, context, exam_count) in enumerate(group):
            patients.append(
                Patient(
                    f"P{number:03d}",
                    context,
                    scenarios[index % len(scenarios)],
                    split,
                    exam_count,
                )
            )
    return sorted(patients, key=lambda patient: patient.patient_id)


def make_lesions(patient: Patient, random: Random) -> list[Lesion]:
    first, second, alternate = patient.context.sites
    if patient.scenario == "same_location":
        second = first
    sites = [first, second]
    if patient.scenario == "new_lesion":
        sites.append(alternate)

    lesions = []
    for index, site in enumerate(sites, start=1):
        initial_size = random.randint(27, 49) if index == 1 else random.randint(12, 24)
        if index == 3:
            initial_size = random.randint(10, 19)
        lesions.append(
            Lesion(
                f"{patient.patient_id}-L{index:02d}",
                f"R{index}",
                site,
                initial_size,
                int(index == 3),
            )
        )
    return lesions


def observe(
    patient: Patient,
    lesions: list[Lesion],
    visit: int,
    previous: dict[str, int],
    random: Random,
) -> list[Observation]:
    observations = []
    for index, lesion in enumerate(lesions):
        if visit < lesion.first_visit:
            continue
        scenario = patient.scenario
        presence = "present"
        size = lesion.initial_size_mm
        reasons = []
        if index == 0 and visit:
            if scenario == "decrease":
                size = max(3, size - visit * 6)
            elif scenario == "increase":
                size += visit * 6
            elif scenario == "disappearance":
                presence, size = "absent", None
            elif visit == 1 and scenario == "missing_measurement":
                size = None
                reasons.append("missing_measurement")
            elif visit == 1 and scenario == "uncertain_finding":
                presence, size = "uncertain", None
                reasons.append("uncertain_presence")
            else:
                size += random.choice((-1, 0, 1))
        ambiguous = scenario == "same_location" and visit == 1
        if ambiguous:
            reasons.append("ambiguous_association")

        designation = "unknown"
        if index == 0 and scenario != "same_location" and random.randrange(3) == 0:
            designation = "target"
        elif index == 1 and scenario != "same_location" and random.randrange(3) == 0:
            designation = "non_target"
        if designation == "unknown":
            reasons.append("unknown_lesion_type")

        previous_size = None if ambiguous else previous.get(lesion.lesion_id)
        if scenario == "mixed_units":
            current_unit, previous_unit = "cm", "mm"
        else:
            current_unit = random.choice(("mm", "mm", "mm", "cm"))
            previous_unit = random.choice(("mm", "mm", "mm", "cm"))
        observations.append(
            Observation(
                lesion,
                presence,
                size,
                previous_size,
                not ambiguous
                and (scenario == "same_location" or random.randrange(3) != 0),
                designation,
                current_unit,
                previous_unit,
                tuple(reasons),
            )
        )
    random.shuffle(observations)
    return observations
