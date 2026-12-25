"""Draw the main figure of docs/FINAL_REPORT.md from the archived results.

python scripts/plot_final_report.py
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO_ROOT = Path(__file__).resolve().parents[1]
POST = REPO_ROOT / "baselines" / "post_hackathon"
OUTPUT = REPO_ROOT / "docs" / "images" / "final_report.png"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def plot_circuit_designs(axis) -> None:
    designs = [
        ("C_june_design", "June design", "#eb6834", "^--"),
        ("B_dd_off", "current design, DD off", "#898781", "s:"),
        ("A_current_design", "current design", "#2a78d6", "o-"),
    ]
    for folder, label, color, line in designs:
        rows = read_rows(POST / "hw_20261012" / folder / "sweep_results.csv")
        rows = [row for row in rows if row["basis"] == "memory_z"]
        rounds = [int(row["rounds"]) for row in rows]
        rates = [float(row["ler"]) for row in rows]
        low = [float(row["ler"]) - float(row["ler_ci_low"]) for row in rows]
        high = [float(row["ler_ci_high"]) - float(row["ler"]) for row in rows]
        axis.errorbar(rounds, rates, yerr=[low, high], fmt=line, color=color, label=label, capsize=3, lw=2)
    axis.axhline(0.5, color="#898781", lw=1)
    axis.text(13, 0.507, "random", ha="right", va="bottom", color="#52514e", fontsize=9)
    axis.set(xlabel="rounds", ylabel="logical error rate", ylim=(0, 0.58), xticks=range(1, 14, 2))
    axis.set_title("Surface code, same qubits and day (memory_z)", fontsize=11)
    axis.legend(loc="lower right", fontsize=9)


def plot_decoders(axis) -> None:
    decoders = [
        ("refitted", "refitted rates", "#898781", "s", -0.25),
        ("control", "control: another shot's estimates", "#eb6834", "^", 0.0),
        ("memory-aware", "memory-aware", "#2a78d6", "o", 0.25),
    ]
    rows = read_rows(POST / "hw_20261225_fresh" / "memory_aware_decoder" / "decoders.csv")
    for name, label, color, marker, shift in decoders:
        chosen = [row for row in rows if row["decoder"] == name]
        change = [100 * float(row["change_vs_current"]) for row in chosen]
        error = [abs(value / float(row["sigma_vs_current"])) for value, row in zip(change, chosen, strict=True)]
        positions = [int(row["distance"]) + shift for row in chosen]
        axis.errorbar(positions, change, yerr=error, fmt=marker, color=color, label=label, capsize=3, lw=2, ms=7)
    axis.axhline(0, color="#52514e", lw=1)
    axis.set(xlabel="distance", ylabel="change in logical error rate (%)", xticks=[3, 5, 7, 9])
    axis.set_title("Repetition code, fresh shots: change from current decoder", fontsize=11)
    axis.legend(loc="lower left", fontsize=9)


def main() -> int:
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    plot_circuit_designs(axes[0])
    plot_decoders(axes[1])
    for axis in axes:
        axis.grid(alpha=0.25)
        axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUTPUT, dpi=150)
    print(OUTPUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
