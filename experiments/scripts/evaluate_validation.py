"""Count validation outcomes on the existing synthetic validation split."""

import argparse
import json
from collections import Counter
from pathlib import Path

from backend.app.extraction import extract_regex
from backend.app.extraction.validation import validate_extraction

from .evaluate_regex import ROOT, evaluate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/generated")
    args = parser.parse_args()
    statuses = Counter()
    issue_codes = Counter()

    def checked_extractor(document, document_id):
        result = extract_regex(document, document_id)
        validation = validate_extraction(document, result, document_id)
        statuses[validation["status"]] += 1
        issue_codes.update(issue["code"] for issue in validation["issues"])
        return result

    baseline = evaluate(args.dataset, extractor=checked_extractor)
    print(
        json.dumps(
            {
                "split": baseline["split"],
                "input": baseline["input"],
                "reports": baseline["reports"],
                "status_counts": dict(statuses),
                "issue_counts": dict(issue_codes),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
