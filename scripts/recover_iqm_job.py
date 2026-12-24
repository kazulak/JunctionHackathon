"""Finish an IQM run whose results were not received or not decoded (no new job, no credits).

    python scripts/recover_iqm_job.py results/<name>_rounds_sweep/<timestamp>    # a sweep
    python scripts/recover_iqm_job.py results/<name>/<timestamp>                 # a single run

Uses the job ID saved on submission (`submission.json`) or, if they already arrived, the saved raw shots.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from qec_pipeline.recovery import recover


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="Sweep or run folder that contains submission.json files.")
    args = parser.parse_args()
    folder = recover(args.folder)
    print(f"Recovered: {folder}")
    print((folder / "summary.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
