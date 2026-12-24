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
    """Rebuild the pipeline's circuit tuple; the error model comes from the saved (noisy) circuit."""
    run = load_basis_run(basis_dir)
    stim_circuit = run["circuit"]
    detector_model = stim_circuit.detector_error_model(decompose_errors=True, approximate_disjoint_errors=True)
    return stim_circuit, detector_model, measurement_order_from_stim_circuit(stim_circuit), run["circuit_info"]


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
