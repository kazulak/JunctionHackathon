"""Result directories: where runs are written, and reading saved runs back.

Layout: a single run is `results/<experiment>/<timestamp>/<basis>/`; a sweep is
`results/<experiment>_rounds_sweep/<timestamp>/runs/<experiment>_rounds_<r>/<timestamp>/<basis>/`.

Written before a run executes, so a paid hardware job can always be recovered
(scripts/recover_iqm_job.py): `config.json`, `<basis>/circuit.stim`, `<basis>/circuit_metadata.json`.
Written on submission: `<basis>/submission.json` (job ID). Written before decoding: the raw shots.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import stim

from qec_pipeline.measurements import measurement_order_from_stim_circuit

RAW_ARCHIVE = "raw_shots.npz"


def utc_timestamp() -> str:
    """Return a UTC timestamp for result directory names.

    Microseconds are included so two runs started in the same second do not collide.
    """
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%S_%fZ")


def prepare_run_directory(config: dict[str, Any]) -> Path:
    """Create `results/<experiment>/<timestamp>` and return the path."""
    root = Path(config["artifacts"].get("root", "results"))
    run_dir = root / config["experiment"]["name"] / utc_timestamp()
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


def sweep_basis_dirs(sweep_dir: Path) -> list[Path]:
    """Every per-basis run directory of a finished sweep."""
    return sorted(Path(sweep_dir).glob("runs/*/*/memory_*"))


def write_run_config(run_dir: Path, config: dict[str, Any], name: str = "config.json") -> None:
    """The exact config of a run, without any API token."""
    options = {k: v for k, v in (config["backend"].get("options") or {}).items() if k != "token"}
    write_json(run_dir / name, {**config, "backend": {**config["backend"], "options": options}})


def write_circuit(basis_dir: Path, circuit: tuple) -> None:
    (basis_dir / "circuit.stim").write_text(str(circuit[0]), encoding="utf-8")
    write_json(basis_dir / "circuit_metadata.json", circuit[3])


def write_raw_result(basis_dir: Path, raw: tuple) -> None:
    """Store a hardware result as soon as it arrives, before anything that could fail."""
    measurements, counts, raw_info = raw
    np.savez_compressed(basis_dir / "raw_measurements.npz", measurements=measurements)
    write_json(basis_dir / "raw_metadata.json", raw_info)
    if counts is not None:
        write_json(basis_dir / "counts.json", counts)


def load_circuit(basis_dir: Path) -> tuple:
    """Rebuild the pipeline's circuit tuple from a saved basis run."""
    run = load_basis_run(basis_dir)
    return circuit_tuple(run["circuit"], run["circuit_info"])


def load_basis_run(basis_dir: Path) -> dict[str, Any]:
    """Read one saved basis run: its circuit, raw measurements (if saved), and metadata."""
    basis_dir = Path(basis_dir)
    measurements_path = basis_dir / "raw_measurements.npz"
    return {
        "circuit": stim.Circuit.from_file(basis_dir / "circuit.stim"),
        "measurements": (
            np.load(measurements_path)["measurements"].astype(bool) if measurements_path.exists() else None
        ),
        "circuit_info": read_json(basis_dir / "circuit_metadata.json"),
        "raw_info": read_json(basis_dir / "raw_metadata.json"),
        "metrics": read_json(basis_dir / "metrics.json"),
    }


def write_raw_archive(sweep_dir: Path, path: Path) -> int:
    """Pack a sweep's raw shots, circuits and metadata into one `raw_shots.npz`; returns the circuit count.

    Entries per circuit, e.g. for memory_z at r = 3: `memory_z_r3` (shots x measurements),
    `memory_z_r3.circuit` (Stim text) and `memory_z_r3.info` (JSON).
    """
    entries: dict[str, np.ndarray] = {}
    for basis_dir in sweep_basis_dirs(sweep_dir):
        run = load_basis_run(basis_dir)
        if run["measurements"] is None:
            continue
        key = f"{basis_dir.name}_r{run['circuit_info']['rounds']}"
        job = {k: run["raw_info"].get(k) for k in ("job_id", "calibration_set_id", "shot_order_preserved")}
        entries[key] = run["measurements"]
        entries[f"{key}.circuit"] = np.frombuffer(str(run["circuit"]).encode(), dtype=np.uint8)
        info = json.dumps({"circuit_info": run["circuit_info"], "raw_info": job}, sort_keys=True)
        entries[f"{key}.info"] = np.frombuffer(info.encode(), dtype=np.uint8)
    if entries:
        np.savez_compressed(path, **entries)
    return len(entries) // 3


def load_sweep_runs(folder: Path) -> list[dict[str, Any]]:
    """Saved runs with raw shots, from a sweep folder in results/ or an archive with `raw_shots.npz`.

    Each has `basis`, `source`, `circuit`, `measurements`, `circuit_info` and `raw_info`.
    """
    archive = Path(folder) / RAW_ARCHIVE
    runs = []
    if archive.exists():
        with np.load(archive) as data:
            for key in (name for name in data.files if "." not in name):
                info = json.loads(data[f"{key}.info"].tobytes())
                circuit = stim.Circuit(data[f"{key}.circuit"].tobytes().decode())
                runs.append({"circuit": circuit, "measurements": data[key].astype(bool), "source": archive, **info})
                runs[-1]["basis"] = key.rsplit("_r", 1)[0]
    else:
        for basis_dir in sweep_basis_dirs(folder):
            run = load_basis_run(basis_dir)
            if run["measurements"] is not None:
                runs.append({**run, "basis": basis_dir.name, "source": basis_dir})
    return sorted(runs, key=lambda run: (int(run["circuit_info"]["rounds"]), run["basis"] != "memory_z"))


def circuit_tuple(stim_circuit: stim.Circuit, circuit_info: dict[str, Any]) -> tuple:
    """The pipeline's circuit tuple; the detector error model comes from the (noisy) circuit itself."""
    detector_model = stim_circuit.detector_error_model(decompose_errors=True, approximate_disjoint_errors=True)
    return stim_circuit, detector_model, measurement_order_from_stim_circuit(stim_circuit), circuit_info


def find_stim_circuits(path: Path) -> list[Path]:
    """`circuit.stim` files under a run, basis, or experiment directory (latest run), or the file itself."""
    if path.is_file() and path.name == "circuit.stim":
        return [path]
    if path.is_dir() and (path / "circuit.stim").exists():
        return [path / "circuit.stim"]
    if path.is_dir():
        basis_circuits = sorted(path.glob("*/circuit.stim"))
        if basis_circuits:
            return basis_circuits
        child_dirs = sorted(child for child in path.iterdir() if child.is_dir())
        if child_dirs:
            return sorted(child_dirs[-1].glob("*/circuit.stim"))
    return []


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(jsonable(data), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def jsonable(value: object) -> object:
    """Plain Python containers and numbers (NumPy arrays and scalars converted)."""
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if hasattr(value, "tolist"):
        return value.tolist()
    if hasattr(value, "item"):
        return value.item()
    return value
