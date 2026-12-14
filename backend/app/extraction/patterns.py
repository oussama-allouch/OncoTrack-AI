import re


LESION = re.compile(r"\b(?:nodule|lésion|masse|formation|adénopathie|ganglion)\b", re.I)
PATIENT = re.compile(r"\b(?:patient(?:e)?|dossier)\s*:?\s*(?P<value>P\d+)\b", re.I)
EXAM_DATE = re.compile(
    r"\b(?:date\s+d['’]acquisition|examen\s+du|acquisition\s+du|date\s+de\s+l['’]examen|tdm\s+du|scanner\s+du)"
    r"\s*:?\s*(?P<value>\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b",
    re.I,
)
ORGAN = re.compile(
    r"\b(?:(?P<lung>pulmonaires?|poumons?)|(?P<breast>mammaires?|seins?)|"
    r"(?P<liver>hépatiques?|foie)|(?P<colon>coliques?|côlons?|sigmoïdes?)|"
    r"(?P<rectum>rectales?|rectum)|(?P<lymph_node>ganglionnaires?|ganglions?|adénopathies?)|"
    r"(?P<other>surrénaliennes?|surrénales?|rénales?|reins?|spléniques?|rate))\b",
    re.I,
)
LOCATION = re.compile(
    r"\b(?:lobe\s+(?:supérieur|moyen|inférieur)(?:\s+(?:droit|gauche))?|"
    r"segment\s+(?:[IVX]+|[1-8])|chaîne\s+(?:médiastinale|lombo[-‑]aortique|axillaire|cervicale|iliaque)|"
    r"creux\s+axillaire(?:\s+(?:droit|gauche))?|"
    r"quadrant\s+(?:supéro|inféro)[-‑](?:interne|externe)(?:\s+(?:droit|gauche))?|"
    r"sigmoïde|rectum\s+(?:haut|moyen|bas))\b",
    re.I,
)
REPORTED_ID = re.compile(r"\brepère\s+(?P<value>[A-Z]+\d+)\b", re.I)
ROLE_LABEL = r"non[-\s]+cible|cible"
ROLE = re.compile(
    rf"\(\s*(?P<label>{ROLE_LABEL})\s*\)|"
    rf"\b(?:lésion|nodule|masse|formation|adénopathie|ganglion)\s+(?P<designation>{ROLE_LABEL})\b",
    re.I,
)
PARAGRAPH = re.compile(r"[^\n]+(?:\n[^\n]+)*")
# A separator interrupts a finding except when a period is part of a decimal value.
SEPARATOR = re.compile(r"[;!?\n]|(?<!\d)\.|\.(?!\d)")
HEADER = re.compile(
    r"^(?:indication|motif|contexte|raison de l['’]examen|demande clinique|consigne|instruction)\b",
    re.I,
)
NEGATED = re.compile(r"\b(?:aucune?s?|pas de|sans|absence de|indemne de)\b", re.I)
ABSENT = re.compile(
    r"\b(?:a disparu|n['’]est plus (?:visible|individualisable)|disparition)\b", re.I
)
UNCERTAIN = re.compile(
    r"\b(?:possibles?|incertain(?:e|es|s)?|doute\w*|suspects?|suspectes?|ne peut être exclue?s?)\b",
    re.I,
)
PRESENT = re.compile(
    r"\b(?:toujours visible|reste repérable|trop petit\w* pour être mesur[ée]\w*)\b",
    re.I,
)
NEW = re.compile(
    r"\b(?:nouvel(?:le)?s?|nouveaux?|apparition\s+d['’]un(?:e)?(?:\s+autre)?)\s+"
    r"(?:lésions?|nodules?|foyers?|masses?|adénopathies?|ganglions?)\b",
    re.I,
)
CONTINUATION = re.compile(
    r"^(?:diamètre|calibre|mesure|valeur|actuellement|antérieure\w*|aujourd['’]hui|au bilan|contre|"
    r"le (?:grand|petit) axe|il\b|elle\b|ce foyer|le foyer|toujours|la (?:persistance|réalité)|"
    r"(?:[àa]|lors de|sur) la visite pr[ée]c[ée]dente|(?:au|sur le) contrôle|\d)",
    re.I,
)

OCR_MEASUREMENT_LINE = re.compile(r"^(?:diamètre|calibre|mesure)\b", re.I)
NUMBER = r"\d{1,6}(?:[,.]\d{1,4})?"
MEASUREMENT = re.compile(
    rf"(?<![\w.,+\-−])(?:(?P<first>{NUMBER})[ \t]*[×x][ \t]*)?"
    rf"(?P<value>{NUMBER})[ \t]*(?P<unit>cm|mm)\b(?![ \t]*(?:[²³]|\^[23]))",
    re.I,
)
PARTIAL_DIMENSION = re.compile(rf"{NUMBER}\s*(?:[x×]|à)\s*$", re.I)
TEMPORAL = re.compile(
    r"\b(?:(?P<previous>contre|versus|ant[ée]rieurement|pr[ée]c[ée]demment|"
    r"(?:mesure|valeur|diamètre|contrôle|examen|visite)\s+(?:ant[ée]rieur(?:e)?|pr[ée]c[ée]dent(?:e)?)|"
    r"auparavant|mesurait|[ée]tait\s+de|initialement)|"
    r"(?P<current>actuellement|aujourd['’]hui|au bilan|ce jour|actuelle?s?))\b",
    re.I,
)
POST_TEMPORAL = re.compile(
    r"^\s*(?:(?P<previous>auparavant|antérieurement|au contrôle antérieur|lors de l['’]examen précédent)|"
    r"(?P<current>actuellement|aujourd['’]hui|ce jour))\b",
    re.I,
)
AXIS = r"(?P<axis>(?:grand|petit|long|court)\s+axe)"
AXIS_AFTER = re.compile(
    rf"^\s*(?:\(\s*|(?:sur|selon|en|de)\s+(?:le\s+)?)?{AXIS}\b\)?", re.I
)
AXIS_BEFORE = re.compile(
    rf"\b{AXIS}\b\)?\s*(?:(?:est|était|mesure)\s+(?:de\s+)?)?[:=]?\s*$", re.I
)
