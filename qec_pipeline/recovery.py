"""Finish a hardware run that was submitted but not completed locally.

Covers a lost connection or timeout while waiting for IQM (results are fetched again by job
ID) and a crash after the results arrived (the saved raw shots are decoded). Nothing is ever
resubmitted, so recovery never costs credits.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from qec_pipeline.artifacts import load_basis_run, load_circuit, read_json, write_raw_result
from qec_pipeline.backends.iqm_hardware import retrieve_iqm_results
from qec_pipeline.pipeline import basis_list, decode_runs
from qec_pipeline.sweeps import SWEEP_CONFIG, write_sweep_results


def recover(folder: Path) -> Path:
    """Recover a sweep folder (`<name>_rounds_sweep/<timestamp>`) or a single run folder."""
    folder = Path(folder)
    if (folder / SWEEP_CONFIG).exists():
        run_dirs = sorted(
            (path.parent for path in folder.glob("runs/*/*/config.json")),
            key=lambda run_dir: int(read_json(run_dir / "config.json")["code"]["rounds"]),
        )
        configs, results = _recover_runs(run_dirs)
        write_sweep_results(folder, read_json(folder / SWEEP_CONFIG), configs, results)
    elif (folder / "config.json").exists():
        _recover_runs([folder])
    else:
        raise ValueError(f"{folder} has neither {SWEEP_CONFIG} nor config.json; nothing to recover")
    return folder


def _recover_runs(run_dirs: list[Path]) -> tuple[list[dict[str, Any]], list[tuple]]:
    configs = [read_json(run_dir / "config.json") for run_dir in run_dirs]
    basis_dirs = [
        (index, basis, run_dir / basis)
        for index, (run_dir, config) in enumerate(zip(run_dirs, configs, strict=True))
        for basis in basis_list(config["code"]["basis"])
    ]
    _fetch_missing([basis_dir for _index, _basis, basis_dir in basis_dirs], configs[0]["backend"])

    jobs = [(index, basis, load_circuit(basis_dir)) for index, basis, basis_dir in basis_dirs]
    raws = []
    for _index, _basis, basis_dir in basis_dirs:
        run = load_basis_run(basis_dir)
        raws.append((run["measurements"], read_json(basis_dir / "counts.json") or None, run["raw_info"]))
    runs = [(run_dir, [], []) for run_dir in run_dirs]
    return configs, decode_runs(configs, runs, jobs, raws)


def _fetch_missing(basis_dirs: list[Path], backend: dict[str, Any]) -> None:
    """Download results of submitted circuits whose raw shots are not on disk, one request per job."""
    by_job: dict[str, list[tuple[Path, dict[str, Any]]]] = {}
    for basis_dir in basis_dirs:
        if (basis_dir / "raw_measurements.npz").exists():
            continue
        submission = read_json(basis_dir / "submission.json")
        if not submission:
            raise RuntimeError(f"{basis_dir} has no submission.json: this circuit was never submitted")
        by_job.setdefault(submission["job_id"], []).append((basis_dir, submission))
    for job_id, items in by_job.items():
        raws = retrieve_iqm_results(backend, job_id, [submission for _dir, submission in items])
        for (basis_dir, _submission), raw in zip(items, raws, strict=True):
            write_raw_result(basis_dir, raw)
