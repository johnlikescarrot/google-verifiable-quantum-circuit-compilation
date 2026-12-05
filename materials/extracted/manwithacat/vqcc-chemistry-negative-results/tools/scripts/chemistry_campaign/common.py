"""Shared plumbing for the chemistry (dfthcsos) training campaign.

Standard library plus NumPy only at import time; torch, scipy, jax and kickmix are
imported lazily by the stage that needs them (see ``require_module``).

A *stage report* is one JSON file per stage run. Its schema (``SCHEMA``) is checked by
``validate_report`` and is what ``campaign.py`` reads to apply the gates.

Evidence vocabulary (AGENTS.md rule 3): every number written here is a *local
prescreen* until the hosted unmodified verifier passes, so ``evidence_tier`` defaults to
that string. Nothing in this package submits, pushes, commits or uses paid compute.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

SCHEMA = "chemistry-campaign-report/1"
EVIDENCE_TIER = "local prescreen"
STATUSES = ("ok", "gate_failed", "error", "skipped")
REQUIRED_KEYS = (
    "schema", "stage", "status", "evidence_tier", "started_utc", "finished_utc",
    "wall_seconds", "argv", "inputs", "parameters", "seeds", "environment", "metrics",
    "gates", "outputs", "notes",
)

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
VENDOR = HERE / "vendor" / "anazemcev"
VENDOR_REFIT = VENDOR / "refit"
VENDOR_TRAIN = VENDOR / "train"
DEFAULT_VERIFIERS_NUMERIC = REPO_ROOT / "data/official_extracted_full/verifiers"
DEFAULT_VERIFIERS_KICKMIX = REPO_ROOT / "data/official_full/verifiers"
DEFAULT_STARTER_KIT = REPO_ROOT / "outputs/starter-kit-2026-10-25/starter_kit"
DEFAULT_GLUZDOV_V4 = (REPO_ROOT /
    "outputs/chemistry-recipes-2026-10-25/datasets/anazemcev/thc_femoco_thc_r5.npz")
DEFAULT_RECIPE_DIR = REPO_ROOT / "outputs/chemistry-recipes-2026-10-25/datasets/anazemcev"
GLUZDOV_V4_SHA256 = "a29cb868d59906bebcda50c1c44c14090d503665700d725027e25016544782fd"

# Public control (anazemcev v7 chemistry, authors' report) and the design's constants.
CONTROL_COST = 8.09349129e8
CONTROL_LAMBDA_EFF = 47.895474603
REFERENCE_COST = 3355599588.32
LAMBDA_FLOOR = 49.0
E_GAP_FLOOR = 3.914898
ERROR_LIMIT_OFFICIAL = 0.020
ERROR_GUARD_DEFAULT = 0.01995  # D3
ERROR_GUARD_RELAXED = 0.01999  # D3: only if it is the sole blocker, and recorded
QUBIT_CAP = 128
N_ORBITALS = 76

# Starter-kit files pinned in the design document (section 1) -> expected SHA-256.
STARTER_PINS = {
    "starter/task1_factorization/train_df_thc_qaggle.py":
        "e51b7559918ac1734d46514fcae7f0f0d789a6ef113bcaebd1b70a925e3918bc",
    "dfthc/df_thc_sga.py": "1e22e79ecf9db19042f042aac5844d404987439493f0152b546e4df1f5432fcc",
    "dfthc/train_df_thc_sga.py": "9f3aea602f270d7d596504f0af3ec1f5af44247c2dcf5833795dc10bb55d28e5",
    "starter/task2_angles/encode.py": "cd8eb31056619b2c85ef9e7a1a3743eb2ef621035cda7dd23e6b47208e683745",
    "starter/task2_angles/trees.py": "47429502abc75e1a4360a2591f5df6b8ba56f79c0909d90739c38225ce25ea0c",
    "starter/task3_circuits/build_circuits.py":
        "5ef5f17b0b1c25b56dfea568c895b0b16113a6302c280a7ecc64ae07869d760c",
    "starter/task1_factorization/FeMoco76_65_60_60.npz":
        "b13120cb62bf4cfcf41a3dc0c78cd6e58e17dacc7d0691834cee2cc6e4bc642b",
}


# --------------------------------------------------------------------------- hashing

def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_record(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    return {"path": str(path), "sha256": sha256_file(path), "bytes": path.stat().st_size}


def hash_inputs(paths: Mapping[str, str | Path | None]) -> dict[str, dict[str, Any]]:
    """name -> {path, sha256, bytes}; a missing optional input is recorded as unavailable."""
    out: dict[str, dict[str, Any]] = {}
    for name, path in paths.items():
        if path is None:
            continue
        path = Path(path)
        out[name] = file_record(path) if path.is_file() else {"path": str(path), "sha256": None,
                                                              "bytes": None, "note": "unavailable"}
    return out


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- environment

def require_module(name: str, why: str):
    """Import lazily; fail with a clear message and never install anything."""
    try:
        return importlib.import_module(name)
    except ImportError as error:  # pragma: no cover - depends on the machine
        raise SystemExit(
            f"error: module '{name}' is required for {why} but is not installed in this "
            f"interpreter ({sys.executable}). This pipeline never installs packages; install it "
            f"yourself (Colab notebook cell 2 pins the versions) or run another stage. "
            f"Original error: {error}") from error


def environment_info(want_torch: bool = False) -> dict[str, Any]:
    info: dict[str, Any] = {"python": sys.version.split()[0], "platform": platform.platform(),
                            "machine": platform.machine(), "executable": sys.executable}
    for name in ("numpy", "scipy"):
        try:
            info[name] = importlib.import_module(name).__version__
        except ImportError:
            info[name] = None
    if want_torch:
        try:
            torch = importlib.import_module("torch")
            info["torch"] = torch.__version__
            info["cuda_available"] = bool(torch.cuda.is_available())
            if torch.cuda.is_available():
                info["gpu"] = torch.cuda.get_device_name(0)
        except ImportError:
            info["torch"] = None
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        info[var] = os.environ.get(var)
    return info


def pin_blas_threads(n: int = 1) -> None:
    """Deterministic single-thread BLAS as the author's own replay does. Call before numpy."""
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(var, str(n))


def use_vendor(which: str) -> Path:
    """Put exactly one vendored file set on sys.path (refit or train), never both."""
    target = {"refit": VENDOR_REFIT, "train": VENDOR_TRAIN}[which]
    other = {"refit": VENDOR_TRAIN, "train": VENDOR_REFIT}[which]
    if str(other) in sys.path:
        raise RuntimeError(f"vendor set '{other.name}' is already on sys.path; the two sets "
                           "must not be mixed in one process (one_body_polish.py differs)")
    if str(target) not in sys.path:
        sys.path.insert(0, str(target))
    sys.dont_write_bytecode = True
    return target


# --------------------------------------------------------------------------- reports

class StageReport:
    """Accumulates one stage's report; ``finish`` stamps timings and returns the dict."""

    def __init__(self, stage: str, argv: Iterable[str] | None = None):
        self.stage = stage
        self._t0 = time.monotonic()
        self.data: dict[str, Any] = {
            "schema": SCHEMA, "stage": stage, "status": "ok", "evidence_tier": EVIDENCE_TIER,
            "started_utc": utc_now(), "finished_utc": None, "wall_seconds": None,
            "argv": list(argv if argv is not None else sys.argv),
            "inputs": {}, "parameters": {}, "seeds": {}, "environment": {}, "metrics": {},
            "gates": {}, "outputs": {}, "notes": [],
        }

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value

    def note(self, text: str) -> None:
        self.data["notes"].append(text)

    def gate(self, name: str, value: Any, limit: Any, passed: bool, **extra: Any) -> bool:
        self.data["gates"][name] = {"value": _plain(value), "limit": _plain(limit),
                                    "pass": bool(passed), **{k: _plain(v) for k, v in extra.items()}}
        return bool(passed)

    def add_output(self, name: str, path: str | Path) -> None:
        self.data["outputs"][name] = file_record(path)

    def finish(self, status: str | None = None) -> dict[str, Any]:
        if status is not None:
            self.data["status"] = status
        elif self.data["status"] == "ok" and any(not g["pass"] for g in self.data["gates"].values()):
            self.data["status"] = "gate_failed"
        self.data["finished_utc"] = utc_now()
        self.data["wall_seconds"] = round(time.monotonic() - self._t0, 3)
        return self.data


def _plain(value: Any) -> Any:
    """JSON-safe: numpy scalars/arrays to Python, NaN/inf to strings (kept visible, not zero)."""
    try:
        import numpy as np
    except ImportError:  # pragma: no cover
        np = None
    if np is not None:
        if isinstance(value, np.generic):
            value = value.item()
        elif isinstance(value, np.ndarray):
            return [_plain(v) for v in value.tolist()]
    if isinstance(value, float):
        if value != value:
            return "nan"
        if value in (float("inf"), float("-inf")):
            return "inf" if value > 0 else "-inf"
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    return value


def validate_report(report: Mapping[str, Any]) -> list[str]:
    """Return a list of schema problems (empty when the report is well formed)."""
    problems = [f"missing key: {key}" for key in REQUIRED_KEYS if key not in report]
    if problems:
        return problems
    if report["schema"] != SCHEMA:
        problems.append(f"schema is {report['schema']!r}, expected {SCHEMA!r}")
    if report["status"] not in STATUSES:
        problems.append(f"status {report['status']!r} not in {STATUSES}")
    if not isinstance(report["wall_seconds"], (int, float)) or report["wall_seconds"] < 0:
        problems.append("wall_seconds must be a non-negative number")
    for name, record in report["inputs"].items():
        if not isinstance(record, Mapping) or "sha256" not in record or "path" not in record:
            problems.append(f"input {name!r} needs path and sha256")
        elif record["sha256"] is not None and len(str(record["sha256"])) != 64:
            problems.append(f"input {name!r} sha256 is not 64 hex characters")
    for name, gate in report["gates"].items():
        if not isinstance(gate, Mapping) or "pass" not in gate or "value" not in gate or "limit" not in gate:
            problems.append(f"gate {name!r} needs value, limit and pass")
    if report["status"] == "ok" and any(not g.get("pass", False) for g in report["gates"].values()):
        problems.append("status is ok but a gate failed")
    if report["status"] == "gate_failed" and all(g.get("pass", False) for g in report["gates"].values()):
        problems.append("status is gate_failed but every gate passed")
    if report["evidence_tier"] not in ("local prescreen", "static model / projection",
                                       "official verifier PASS", "observed public score"):
        problems.append(f"unknown evidence tier {report['evidence_tier']!r}")
    json.dumps(report)  # must be serialisable
    return problems


def report_path(out_dir: str | Path, stage: str, attempt: int = 1) -> Path:
    suffix = "" if attempt == 1 else f".attempt{attempt}"
    return Path(out_dir) / f"{stage}_report{suffix}.json"


def next_report_path(out_dir: str | Path, stage: str) -> Path:
    """First report path that does not exist yet (outputs are never overwritten or deleted)."""
    attempt = 1
    while report_path(out_dir, stage, attempt).exists():
        attempt += 1
    return report_path(out_dir, stage, attempt)


def list_reports(out_dir: str | Path, stage: str) -> list[Path]:
    found, attempt = [], 1
    while report_path(out_dir, stage, attempt).exists():
        found.append(report_path(out_dir, stage, attempt))
        attempt += 1
    return found


def write_report(path: str | Path, report: Mapping[str, Any]) -> Path:
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"refusing to overwrite {path}; outputs are append-only")
    problems = validate_report(report)
    if problems:
        raise ValueError(f"report for {path.name} violates the schema: {problems}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_plain(dict(report)), indent=2, sort_keys=False) + "\n", encoding="utf-8")
    return path


def load_report(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def input_hashes(report: Mapping[str, Any]) -> dict[str, str | None]:
    return {name: record.get("sha256") for name, record in report["inputs"].items()}


def find_reusable_report(out_dir: str | Path, stage: str, inputs: Mapping[str, Mapping[str, Any]],
                         parameters: Mapping[str, Any] | None = None) -> Path | None:
    """Latest existing report of this stage with status ok/gate_failed and identical input
    hashes (and parameters, when given). Used for resume: such a stage is not re-run."""
    wanted = {name: record.get("sha256") for name, record in inputs.items()}
    for path in reversed(list_reports(out_dir, stage)):
        try:
            report = load_report(path)
        except (OSError, json.JSONDecodeError):
            continue
        if validate_report(report) or report["status"] not in ("ok", "gate_failed"):
            continue
        if input_hashes(report) != wanted:
            continue
        if parameters is not None and _plain(dict(parameters)) != report["parameters"]:
            continue
        return path
    return None


def run_stage(stage: str, argv: Iterable[str], out_dir: str | Path, inputs: Mapping[str, Mapping[str, Any]],
              parameters: Mapping[str, Any], body: Callable[[StageReport], None],
              *, reuse: bool = True) -> tuple[Path, dict[str, Any], bool]:
    """Common driver: reuse a matching report, else run ``body`` and write a new report.

    Exceptions inside ``body`` become a status ``error`` report (with the traceback in
    ``notes``) so a crash is recorded with the same care as a pass. Returns
    (report path, report, reused).
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if reuse:
        existing = find_reusable_report(out_dir, stage, inputs, parameters)
        if existing is not None:
            return existing, load_report(existing), True
    report = StageReport(stage, argv)
    report.data["inputs"] = _plain(dict(inputs))
    report.data["parameters"] = _plain(dict(parameters))
    try:
        body(report)
        data = report.finish()
    except SystemExit as error:  # clear dependency / usage failures
        report.note(f"stopped: {error}")
        data = report.finish("error")
    except Exception as error:  # noqa: BLE001 - recorded, then surfaced by the exit code
        import traceback
        report.note("exception: " + "".join(traceback.format_exception(error))[-4000:])
        data = report.finish("error")
    path = write_report(next_report_path(out_dir, stage), data)
    return path, data, False


# --------------------------------------------------------------------------- gates (pure)

def gate_check(value: float, limit: float, kind: str) -> bool:
    """kind: 'le' value <= limit, 'lt' value < limit, 'gt' value > limit, 'ge' value >= limit."""
    if value is None or value != value:
        return False
    return {"le": value <= limit, "lt": value < limit, "gt": value > limit, "ge": value >= limit}[kind]


def physical_gates(metrics: Mapping[str, Any], guard: float = ERROR_GUARD_DEFAULT,
                   gap_margin: float = 2e-5) -> dict[str, tuple[Any, Any, bool]]:
    """The verifier's physical gates tightened by the D3 guard. name -> (value, limit, pass)."""
    e1, e2 = float(metrics["error_1"]), float(metrics["error_2"])
    lam, gap = float(metrics["Lambda"]), float(metrics["E_gap"])
    return {
        # 1e-9 slack: the projected refit lands on the cap to ~2e-12, which must not read as a failure.
        "error_1_le_guard": (e1, guard, gate_check(e1, guard + 1e-9, "le")),
        "error_2_le_guard": (e2, guard, gate_check(e2, guard + 1e-9, "le")),
        "Lambda_gt_49": (lam, LAMBDA_FLOOR, gate_check(lam, LAMBDA_FLOOR, "gt")),
        "E_gap_above_floor_plus_margin": (gap, E_GAP_FLOOR + 0.9 * gap_margin,
                                          gate_check(gap, E_GAP_FLOOR + 0.9 * gap_margin, "ge")),
        "gap_in_domain": (bool(metrics.get("gap_in_domain", True)), True, bool(metrics.get("gap_in_domain", True))),
    }


def shape_name(shape: Iterable[int]) -> str:
    r, b, c = (int(x) for x in shape)
    return f"r{r}_b{b}_c{c}"
