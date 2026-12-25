"""Logical error versus distance for a repetition-code run (hardware archive or sweep folder).

    python scripts/repetition_distances.py results/<repetition sweep>/<ts> --output <folder>

Every shorter code is a window of the chain that was run, so no extra shots are needed.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qec_pipeline.analysis.distances import distance_rows, suppression_table
from qec_pipeline.analysis.tables import fmt, write_csv
from qec_pipeline.artifacts import load_sweep_runs, write_json

LABELS = {"memory_z": "bit-flip code (memory_z)", "memory_x": "phase-flip code (memory_x)"}


def plot(rows: list[dict], path: Path) -> None:
    bases = sorted({row["basis"] for row in rows}, reverse=True)
    figure, axes = plt.subplots(1, len(bases), figsize=(5 * len(bases), 4), sharey=True, squeeze=False)
    for axis, basis in zip(axes[0], bases, strict=True):
        for rounds in sorted({row["rounds"] for row in rows if row["basis"] == basis}):
            points = sorted(
                (row["distance"], row["ler"], row["uncertainty"])
                for row in rows
                if (row["basis"], row["rounds"]) == (basis, rounds) and row["ler"] > 0
            )
            axis.errorbar(*zip(*points, strict=True), marker="o", capsize=3, label=f"{rounds} rounds")
        axis.set(title=LABELS[basis], xlabel="distance", yscale="log")
        axis.set_xticks(sorted({row["distance"] for row in rows}))
        axis.grid(alpha=0.3)
    axes[0][0].set_ylabel("logical error rate")
    axes[0][-1].legend()
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--no-correlations", action="store_true", help="Plain instead of correlated matching.")
    args = parser.parse_args()

    runs = load_sweep_runs(args.run)
    if not runs:
        parser.error(f"no raw shots found in {args.run}")
    decoder = {"name": "pymatching", "options": {"enable_correlations": not args.no_correlations}}
    rows = distance_rows(runs, decoder)
    table = suppression_table(rows)
    args.output.mkdir(parents=True, exist_ok=True)
    fields = ["basis", "rounds", "distance", "windows", "shots", "ler", "uncertainty"]
    write_csv(args.output / "distances.csv", [{key: row[key] for key in fields} for row in rows], fieldnames=fields)
    write_json(args.output / "distances.json", {"source": args.run.as_posix(), "rows": rows, "per_round": table})
    plot(rows, args.output / "ler_vs_distance.png")
    lines = [
        "# Error versus distance",
        "",
        f"From the LER after {table[0]['rounds']} rounds. Suppression is the drop from the next smaller distance.",
        "",
        "| Basis | Distance | LER | Error per round | Std. error | Suppression | Std. error |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in table:
        lines.append(
            f"| {row['basis']} | {row['distance']} | {row['ler']:.4f} | {fmt(row['error_per_round'], 3)} | "
            f"{fmt(row['uncertainty'], 2)} | {fmt(row['suppression'], 3)} | {fmt(row['suppression_sigma'], 2)} |"
        )
    (args.output / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
