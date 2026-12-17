"""Check retrieval of expected reference sections on authored French queries."""

import argparse
import json
from pathlib import Path

from backend.app.knowledge.retrieval import KnowledgeIndex


QUERIES = (
    (
        "Quel diamètre retenir pour mesurer une tumeur solide qui n'est pas un ganglion ?",
        "recist-2009/axes",
    ),
    (
        "Une adénopathie de 12 mm au petit axe peut-elle être une lésion cible ?",
        "recist-2009/ganglions",
    ),
    (
        "Combien de foyers choisir au maximum pour constituer le groupe de cibles initial ?",
        "recist-2009/selection",
    ),
    (
        "La référence pour la progression est-elle la visite précédente ou la somme minimale ?",
        "recist-2009/references-temporelles",
    ),
    (
        "Un nouveau foyer douteux sur une autre acquisition doit-il être confirmé ?",
        "recist-2009/nouvelles-lesions",
    ),
    (
        "Comment distinguer une cible disparue d'un foyer encore visible et non chiffrable ?",
        "recist-2016/trop-petit",
    ),
    (
        "Pourquoi faut-il garder une épaisseur de coupe comparable entre deux scanners ?",
        "recist-2016/acquisitions",
    ),
    ("Quel diamètre utiliser quand des adénopathies confluent ?", "recist-2016/fusion"),
    (
        "Les poumons droit et gauche ont-ils chacun leur propre quota de cibles ?",
        "recist-eortc-faq/organes-pairs",
    ),
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    args = parser.parse_args()
    index = KnowledgeIndex.from_model(args.model)
    rows = []
    for query, expected in QUERIES:
        sections = [
            f"{citation['source_id']}/{citation['section_id']}"
            for citation in index.search(query)
        ]
        rank = sections.index(expected) + 1 if expected in sections else None
        rows.append(
            {"query": query, "expected": expected, "retrieved": sections, "rank": rank}
        )
    summary = {
        "queries": len(rows),
        "hit_at_1": sum(row["rank"] == 1 for row in rows),
        "hit_at_3": sum(row["rank"] is not None for row in rows),
        "results": rows,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
