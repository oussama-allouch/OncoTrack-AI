import argparse
import json
from pathlib import Path

from .retrieval import KnowledgeIndex


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Search the curated RECIST knowledge base."
    )
    parser.add_argument("query")
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()
    try:
        citations = KnowledgeIndex.from_model(args.model).search(
            args.query, limit=args.top_k
        )
    except (ValueError, OSError) as error:
        parser.exit(1, f"Retrieval failed: {error}\n")
    print(json.dumps(citations, indent=2))


if __name__ == "__main__":
    main()
