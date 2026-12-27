"""Render the observed extraction comparison as a standalone research figure."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter


METHODS = ("regex", "ner", "llm", "llm_rag")
LABELS = ("Regex", "spaCy NER", "LLM", "LLM + RAG")
COLORS = ("#08786c", "#3863b0", "#704c9f", "#a9681a")


def plot(path: Path, output: Path) -> None:
    result = json.loads(path.read_text(encoding="utf-8"))
    methods = result["methods"]
    configuration = result["configuration"]
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.1), sharey=True)
    fig.subplots_adjust(left=0.14, right=0.97, bottom=0.24, top=0.75, wspace=0.32)
    fig.text(0.14, 0.94, "Extraction sur le jeu réservé", fontsize=18, weight="bold")
    fig.text(
        0.14,
        0.87,
        f"{configuration['reports']} rapports · {configuration['patients']} patients fictifs · Texte de référence",
        fontsize=10,
        color="#455866",
    )
    metrics = (
        ("Sorties conformes", lambda row: row["schema_valid"]["rate"]),
        ("F1 des mentions", lambda row: row["lesion_mentions"]["f1"]),
        (
            "Mesures actuelles exactes",
            lambda row: row["measurements"]["current_size_mm"]["exact"]["rate"],
        ),
    )
    for ax, (label, metric) in zip(axes, metrics, strict=True):
        values = [metric(methods[method]) for method in METHODS]
        ax.barh(
            range(len(METHODS)),
            [value or 0 for value in values],
            color=COLORS,
            height=0.52,
        )
        for y, value in enumerate(values):
            text = "—" if value is None else f"{value:.1%}".replace(".", ",")
            ax.text((value or 0) + 0.025, y, text, va="center", fontsize=9)
        ax.set_title(label, loc="left", fontsize=10, weight="bold")
        ax.set_xlim(0, 1.23)
        ax.set_xticks([0, 0.5, 1], labels=None)
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.set_yticks(range(len(METHODS)), LABELS)
        ax.grid(axis="x", color="#e0e7ed")
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].invert_yaxis()
    fig.text(
        0.14,
        0.07,
        "Les tentatives sans sortie comptent dans les dénominateurs. Les résultats décrivent ce corpus synthétique.",
        fontsize=9,
        color="#455866",
    )
    fig.savefig(output, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plot(args.input, args.output)


if __name__ == "__main__":
    main()
