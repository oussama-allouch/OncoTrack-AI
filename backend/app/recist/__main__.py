import argparse
import json
from pathlib import Path

from . import AssessmentInput, assess_targets


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Assess reviewed RECIST 1.1 target observations."
    )
    parser.add_argument(
        "case",
        type=Path,
        help="JSON with explicit target selections and comparable examinations",
    )
    args = parser.parse_args()
    try:
        case = AssessmentInput.model_validate_json(args.case.read_bytes())
        result = assess_targets(case)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Assessment input failed: {error}\n")
    print(json.dumps(result, default=str, indent=2))


if __name__ == "__main__":
    main()
