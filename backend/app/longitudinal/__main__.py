import argparse
import json
from pathlib import Path

from . import TrackingInput, track_patient


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Propose longitudinal lesion associations."
    )
    parser.add_argument(
        "case", type=Path, help="JSON with patient_id and dated extraction reports"
    )
    args = parser.parse_args()
    try:
        case = TrackingInput.model_validate_json(args.case.read_bytes())
        result = track_patient(case)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Tracking input failed: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
