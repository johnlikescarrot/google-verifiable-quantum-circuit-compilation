"""Measured-evidence ledger for the VQCC gap to the record.

Why this module exists
----------------------
The repository holds many prose analyses whose numbers were copied from
different Actions runs at different times (85,032 vs 447 vs 405 ``Q_total``;
``T_total`` 12,870 vs 13,108; a ``dqi`` "worst point in k" claim that the
verifier source contradicts).  Prose cannot be re-verified, so a gap argument
built on it drifts.

``vqcc.evidence`` replaces that prose with a machine-derived ledger: it reads
one or more ``verification_summary.json`` files (the JSON the official
verifiers' adapter writes), extracts the *measured* per-task quantities
(cost, qubits, Toffoli count, and task-specific extras), recomputes the
geometric mean from the best measured cost per task, and derives the exact
lever budget to any target score with :mod:`vqcc.score_model`.

Every field in the output is traceable to a file path and to the field it came
from; anything not measured is reported as ``null`` and listed under
``missing`` instead of being estimated.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from vqcc import REF_COST, TARGET_GM_SCORE

TASKS: tuple[str, ...] = ("invsqrt", "dqi", "dfthcsos")

#: Age past which a probe snapshot is "stale" for quota decisions (one UTC day).
STALE_SNAPSHOT_SECONDS = 24 * 3600


def latest_snapshot_age_seconds(
    payload: Mapping[str, Any] | None,
    *,
    now: datetime | None = None,
) -> int | None:
    """Age in seconds of a probe/report snapshot, or ``None`` when undated.

    Accepts the several stamps this repository writes (``snapshot_utc``,
    ``probed_at_utc``, ``generated_at_utc``) and returns the freshest.  A
    *carried-forward* probe section is not "fresh": its own stamp is old, which
    is exactly what the age is meant to expose.
    """
    if not payload:
        return None
    reference = now or datetime.now(timezone.utc)
    for key in ("snapshot_utc", "probed_at_utc", "generated_at_utc"):
        raw = payload.get(key)
        if not raw:
            continue
        try:
            stamp = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return int((reference - stamp.astimezone(timezone.utc)).total_seconds())
    return None


def snapshot_is_stale(
    payload: Mapping[str, Any] | None,
    *,
    now: datetime | None = None,
    max_age_seconds: int = STALE_SNAPSHOT_SECONDS,
) -> bool:
    """True when a snapshot is older than ``max_age_seconds`` (or undated)."""
    age = latest_snapshot_age_seconds(payload, now=now)
    return age is None or age > int(max_age_seconds)


#: Fields copied from a task block when present.  ``None`` means "not measured".
TASK_FIELDS: tuple[str, ...] = (
    "status",
    "cost",
    "ratio",
    "num_qubits",
    "toffoli_count",
    "t_count",
    "rotation_count",
    "toffoli_equivalent",
    "failed_shots",
    "repetition_factor",
    "lambda_eff",
    "angles_toffoli_per_pass",
    "error_1",
    "error_2",
    "e_gap",
    "lambda_raw",
)

#: Fields that must be measured for a task's cost to be explainable at all.
REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "invsqrt": ("num_qubits", "toffoli_count"),
    "dqi": ("num_qubits", "toffoli_count", "failed_shots"),
    "dfthcsos": ("toffoli_count", "lambda_eff"),
}

#: Extra task metrics carried only inside the verifier's raw payload.
RAW_FIELDS: dict[str, tuple[str, ...]] = {
    "invsqrt": ("num_qubits", "toffoli_count", "t_count", "rotation_count", "min_margin_units"),
    "dqi": ("num_qubits", "toffoli_count", "repetition_factor", "eps_plus", "num_shots"),
    "dfthcsos": ("num_qubits", "toffoli_count", "lambda_eff", "T_total", "Q_total"),
}


def _now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _as_float(value: Any) -> float | None:
    """Return ``value`` as a finite float, else ``None`` (never guess)."""
    if value is None or isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _number_or_none(value: Any) -> int | float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    f = _as_float(value)
    if f is None:
        return None
    return int(f) if f.is_integer() and abs(f) < 2**53 else f


@dataclass
class TaskEvidence:
    """One measured observation of one benchmark's cost and drivers."""

    task: str
    source: str
    salt: str
    fields: dict[str, Any] = field(default_factory=dict)

    @property
    def cost(self) -> float | None:
        return _as_float(self.fields.get("cost"))

    @property
    def ratio(self) -> float | None:
        cost = self.cost
        if cost is None or cost <= 0.0:
            return None
        return float(REF_COST[self.task]) / cost

    @property
    def ok(self) -> bool:
        """True when the source reports PASS *and* a usable cost."""
        return str(self.fields.get("status", "")).upper() == "PASS" and self.cost is not None


def _task_block(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Flatten a verifier task block, keeping measured fields and raw extras."""
    out: dict[str, Any] = {}
    for key in TASK_FIELDS:
        if key in raw:
            out[key] = _number_or_none(raw[key]) if key != "status" else raw[key]
    raw_payload = raw.get("raw") if isinstance(raw.get("raw"), Mapping) else {}
    task = str(raw.get("task", "")).lower()
    extras: dict[str, Any] = {}
    for key in RAW_FIELDS.get(task, ()):
        if key in raw_payload:
            extras[key] = _number_or_none(raw_payload[key])
        elif key in raw:
            extras[key] = _number_or_none(raw[key])
    # Explicitly measured-but-null stays null; unmeasured keys are simply absent.
    for key, value in extras.items():
        out.setdefault(key, value)
    if "failed_shots" in out and out["failed_shots"] is None:
        val = _number_or_none(raw.get("value_errors"))
        pha = _number_or_none(raw.get("phase_errors"))
        if val is not None and pha is not None:
            out["failed_shots"] = int(val) + int(pha)
    return out


def extract_observations(
    summary: Mapping[str, Any], *, source: str
) -> list[TaskEvidence]:
    """Pull every per-salt task measurement out of one verification summary.

    Supports both the ``default_salt`` / ``per_salt`` layout written by
    :meth:`vqcc.verifier_runner.VerifierRunner.verify_portfolio` and a bare
    ``{"task": ..., "status": ..., "cost": ...}`` verifier payload.
    """
    observations: list[TaskEvidence] = []

    details = summary.get("salt_details")
    if isinstance(details, Mapping):
        for salt, block in details.items():
            if not isinstance(block, Mapping):
                continue
            for task in TASKS:
                raw = block.get(task)
                if isinstance(raw, Mapping):
                    observations.append(
                        TaskEvidence(task, source, str(salt), _task_block(raw))
                    )

    default = summary.get("default_salt")
    if isinstance(default, Mapping) and "task" not in default:
        for task in TASKS:
            raw = default.get(task)
            if isinstance(raw, Mapping):
                observations.append(
                    TaskEvidence(task, source, str(summary.get("default_salt_name", "")), _task_block(raw))
                )

    # Bare verifier payload (single task)
    task_name = str(summary.get("task", "")).lower()
    if task_name in TASKS:
        observations.append(TaskEvidence(task_name, source, "", _task_block(summary)))

    return observations


def best_per_task(observations: Iterable[TaskEvidence]) -> dict[str, TaskEvidence | None]:
    """Pick the lowest *measured, passing* cost per task (ties keep the first)."""
    best: dict[str, TaskEvidence | None] = {task: None for task in TASKS}
    for obs in observations:
        if not obs.ok or obs.cost is None:
            continue
        cur = best[obs.task]
        if cur is None or obs.cost < (cur.cost or math.inf):
            best[obs.task] = obs
    return best


def gm_from_costs(costs: Mapping[str, float | None]) -> float | None:
    """Recompute the competition geometric mean from measured task costs."""
    ratios: list[float] = []
    for task in TASKS:
        cost = _as_float(costs.get(task))
        if cost is None or cost <= 0.0:
            return None
        ratios.append(float(REF_COST[task]) / cost)
    return float(math.prod(ratios) ** (1.0 / len(TASKS)))


def lever_budget(
    costs: Mapping[str, float | None], target: float = TARGET_GM_SCORE
) -> dict[str, Any]:
    """Invert the score to per-task cost multipliers, from measured costs only.

    The inversion is done against the *measured* baseline supplied here (not the
    archived constant baseline), so a ledger built from a stale archive cannot
    silently report a lever budget for a different score.
    """
    gm = gm_from_costs(costs)
    measured = {t: _as_float(costs.get(t)) for t in TASKS}
    rows: list[dict[str, Any]] = []
    if gm is None:
        gain = multiplier = single = None
    else:
        gain = (float(target) / gm) ** 3
        multiplier = gain ** (-1.0 / 3.0)
        single = (gm / float(target)) ** 3
    for task in TASKS:
        cost = measured[task]
        ratio = (float(REF_COST[task]) / cost) if cost else None
        required_cost = (cost * single) if (cost and single) else None
        rows.append(
            {
                "task": task,
                "measured_cost": cost,
                "measured_ratio": ratio,
                "single_task_cost_cut_required": (100.0 * (1.0 - single)) if single else None,
                "single_task_cost_target": required_cost,
                "measured": cost is not None,
            }
        )
    return {
        "target_gm": float(target),
        "measured_gm": gm,
        "gm_gap": (float(target) - gm) if gm is not None else None,
        "required_product_gain": gain,
        "per_task_cost_multiplier": multiplier,
        "per_task_cost_reduction_pct": (100.0 * (1.0 - multiplier)) if multiplier else None,
        "single_task_multiplier": single,
        "rows": rows,
        "all_tasks_measured": all(measured[t] is not None for t in TASKS),
    }


def manifest_provenance(path: Path | str) -> dict[str, Any]:
    """Summarise a top-10 manifest without trusting its own labels.

    The client asks Kaggle for ``sortBy=scoreDescending`` but, per its own
    comment, cannot pass ``excludeNonAccessedDatasources`` to
    ``/api/v1/kernels/list`` (HTTP 400), and ``claimed_score`` is a heuristic
    parsed from titles/logs.  This function therefore reports what is actually
    checkable: the entries, whether their claimed scores are monotone, and
    whether every entry references the competition as its only data source.
    """
    p = Path(path)
    if not p.is_file():
        return {"path": str(path), "present": False}
    data = json.loads(p.read_text(encoding="utf-8"))
    entries = data.get("entries") or []
    scores = [_as_float(e.get("claimed_score")) for e in entries]
    numeric = [s for s in scores if s is not None]
    monotone = all(a >= b for a, b in zip(numeric, numeric[1:])) if len(numeric) > 1 else None
    only_competition = []
    for e in entries:
        ds = e.get("data_sources") or {}
        if not isinstance(ds, Mapping):
            only_competition.append(None)
            continue
        only_competition.append(
            bool(ds.get("competition")) and not any(ds.get(k) for k in ("datasets", "kernels", "models"))
        )
    return {
        "path": str(p),
        "present": True,
        "fetched_at_utc": data.get("fetched_at_utc"),
        "declared_query": data.get("query"),
        "entry_count": len(entries),
        "refs": [e.get("ref") for e in entries],
        "claimed_scores": scores,
        "claimed_scores_monotone_descending": monotone,
        "claimed_score_is_heuristic": True,
        "entries_with_competition_as_only_source": sum(1 for x in only_competition if x),
        "entries_using_other_sources": [
            e.get("ref") for e, ok in zip(entries, only_competition) if ok is False
        ],
        "note": (
            "The Kaggle kernels-list API rejects excludeNonAccessedDatasources, so the "
            "requested website filter is not applied by this client; per-entry claimed "
            "scores are parsed from notebook titles/logs, not leaderboard values."
        ),
    }


def build_ledger(
    summaries: Sequence[tuple[str, Mapping[str, Any]]],
    *,
    target: float = TARGET_GM_SCORE,
    manifest_path: Path | str | None = None,
) -> dict[str, Any]:
    """Assemble the measured-evidence ledger from labelled summaries."""
    observations: list[TaskEvidence] = []
    for label, summary in summaries:
        observations.extend(extract_observations(summary, source=label))

    best = best_per_task(observations)
    costs: dict[str, float | None] = {t: (best[t].cost if best[t] else None) for t in TASKS}

    chosen: dict[str, Any] = {}
    missing: list[str] = []
    for task in TASKS:
        obs = best[task]
        if obs is None:
            missing.append(f"{task}: no PASS observation with a numeric cost")
            chosen[task] = None
            continue
        chosen[task] = {
            "source": obs.source,
            "salt": obs.salt,
            "cost": obs.cost,
            "ratio": obs.ratio,
            "fields": {k: v for k, v in obs.fields.items() if v is not None},
            "unmeasured_fields": sorted(k for k, v in obs.fields.items() if v is None),
        }
        for key in REQUIRED_FIELDS[task]:
            if obs.fields.get(key) is None:
                missing.append(
                    f"{task}: {key} not measured in the selected observation "
                    f"({obs.source} salt {obs.salt!r})"
                )

    # Which distinct costs were observed per task (draw sensitivity is real).
    spreads: dict[str, list[float]] = {t: [] for t in TASKS}
    for obs in observations:
        if obs.cost is not None and obs.ok:
            spreads[obs.task].append(obs.cost)

    # A task whose measured cost varies by more than 5% across sources is a
    # regression signal (e.g. one build shipped the 3.36e9-ratio dfthcsos
    # baseline instead of the 2.44e8 frontier), not draw noise.
    regressions: list[dict[str, Any]] = []
    for task, values in spreads.items():
        if len(values) < 2:
            continue
        lo, hi = min(values), max(values)
        if lo <= 0 or hi / lo <= 1.05:
            continue
        worst = max(observations, key=lambda o: (o.cost or 0.0) if o.task == task else -1.0)
        regressions.append(
            {
                "task": task,
                "best_cost": lo,
                "worst_cost": hi,
                "ratio": hi / lo,
                "worst_source": worst.source,
                "worst_salt": worst.salt,
            }
        )

    return {
        "generated_at_utc": _now_utc(),
        "target_gm": float(target),
        "regressions": regressions,
        "sources": [label for label, _ in summaries],
        "manifest": manifest_provenance(manifest_path) if manifest_path else None,
        "observations": len(observations),
        "chosen": chosen,
        "missing": missing,
        "cost_spread": {
            t: {
                "n": len(v),
                "min": min(v) if v else None,
                "max": max(v) if v else None,
                "distinct": len({round(x, 6) for x in v}),
            }
            for t, v in spreads.items()
        },
        "ledger": lever_budget(costs, target=target),
    }


def render_markdown(ledger: Mapping[str, Any]) -> str:
    """Render the ledger as a compact, evidence-first markdown report."""
    lines: list[str] = [
        "# Measured evidence ledger",
        "",
        f"- Generated: `{ledger.get('generated_at_utc')}`",
        f"- Sources: {', '.join(f'`{s}`' for s in ledger.get('sources', [])) or 'none'}",
        f"- Target GM: `{ledger.get('target_gm')}`",
        f"- Observations parsed: `{ledger.get('observations')}`",
        "",
        "Every number below comes from a `verification_summary.json`; anything the",
        "summary did not measure is reported as `null`, never estimated.",
        "",
        "## Per-task best measured cost",
        "",
        "| task | cost | ratio (ref/cost) | Q | Toffoli | failed shots | source |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    chosen = ledger.get("chosen") or {}
    for task in TASKS:
        block = chosen.get(task)
        if not block:
            lines.append(f"| `{task}` | null | null | null | null | null | (unmeasured) |")
            continue
        f = block.get("fields", {})
        lines.append(
            "| `{task}` | `{cost}` | `{ratio}` | `{q}` | `{t}` | `{shots}` | `{src}` |".format(
                task=task,
                cost=f"{(block['cost']):.6g}" if block.get("cost") is not None else "null",
                ratio=f"{block['ratio']:.6f}" if block.get("ratio") is not None else "null",
                q=f.get("num_qubits", "null"),
                t=f.get("toffoli_count", "null"),
                shots=f.get("failed_shots", "null"),
                src=block.get("source"),
            )
        )

    lev = ledger.get("ledger") or {}

    def _fmt(value: Any, spec: str = ".6f") -> str:
        return format(value, spec) if isinstance(value, (int, float)) else "null"

    lines.extend(
        [
            "",
            "## Gap arithmetic from the measured costs",
            "",
            f"- Measured GM: `{_fmt(lev.get('measured_gm'), '.8f')}`",
            f"- Target GM: `{_fmt(lev.get('target_gm'))}`",
            f"- Required product-of-ratios gain: `{_fmt(lev.get('required_product_gain'))}`",
            "- Per-task cost multiplier if the cut is shared: "
            f"`{_fmt(lev.get('per_task_cost_multiplier'))}` "
            f"({_fmt(lev.get('per_task_cost_reduction_pct'), '.3f')}% each)",
            "- Share of the cut a single task would have to carry alone: "
            f"`{_fmt(100.0 * (1.0 - lev['single_task_multiplier']) if lev.get('single_task_multiplier') else None, '.3f')}%`",
            "",
            "| task | measured cost | single-task target | measured? |",
            "| :--- | ---: | ---: | :--- |",
        ]
    )
    for row in lev.get("rows", []):
        cost = row.get("measured_cost")
        tgt = row.get("single_task_cost_target")
        lines.append(
            f"| `{row['task']}` | {'`%.6g`' % cost if cost is not None else 'null'} | "
            f"{'`%.6g`' % tgt if tgt is not None else 'null'} | {row.get('measured')} |"
        )

    spread = ledger.get("cost_spread") or {}
    if any((v or {}).get("n") for v in spread.values()):
        lines.extend(
            [
                "",
                "## Draw spread across salts (why a single lucky draw is not a score)",
                "",
                "| task | n | min cost | max cost | distinct values |",
                "| :--- | ---: | ---: | ---: | ---: |",
            ]
        )
        for task in TASKS:
            v = spread.get(task) or {}
            if not v.get("n"):
                continue
            lines.append(
                f"| `{task}` | {v['n']} | `{v['min']:.6g}` | `{v['max']:.6g}` | {v['distinct']} |"
            )

    man = ledger.get("manifest")
    if man:
        lines.extend(["", "## Top-10 harvest provenance (what the download can and cannot claim)", ""])
        if not man.get("present"):
            lines.append(f"- manifest missing: `{man.get('path')}`")
        else:
            lines.extend(
                [
                    f"- manifest: `{man.get('path')}` (fetched `{man.get('fetched_at_utc')}`)",
                    f"- entries: `{man.get('entry_count')}`",
                    "- declared query: " + json.dumps(man.get("declared_query")),
                    f"- claimed scores monotone descending: `{man.get('claimed_scores_monotone_descending')}`",
                    f"- entries whose only data source is the competition: "
                    f"`{man.get('entries_with_competition_as_only_source')}` / `{man.get('entry_count')}`",
                    f"- entries using other sources: {man.get('entries_using_other_sources') or 'none'}",
                    f"- {man.get('note')}",
                ]
            )

    regs = ledger.get("regressions") or []
    if regs:
        lines.extend(["", "## Measured regressions across published archives", ""])
        lines.append("| task | best cost | worst cost | worst/best | worst source | salt |")
        lines.append("| :--- | ---: | ---: | ---: | :--- | :--- |")
        for r in regs:
            lines.append(
                f"| `{r['task']}` | `{r['best_cost']:.6g}` | `{r['worst_cost']:.6g}` | "
                f"`{r['ratio']:.3f}x` | `{r['worst_source']}` | `{r['worst_salt']!r}` |"
            )
        lines.append("")
        lines.append(
            "A published archive more than 5% worse on a task is a regression, not draw "
            "noise; it must never be submitted in place of the best measured archive."
        )

    unreachable = ledger.get("unreachable_release_assets") or []
    if unreachable:
        lines.extend(
            [
                "",
                "## Release assets this run could not fetch",
                "",
                "These releases *do* publish `verification_summary.json`, but the download",
                "endpoint (`release-assets.githubusercontent.com`) was unreachable from this",
                "environment, so their archives were **not** audited here. Re-run in a",
                "network-unrestricted environment (e.g. the Actions runner) to include them.",
                "",
            ]
        )
        lines.extend(f"- `{tag}`" for tag in unreachable)

    missing = ledger.get("missing") or []
    lines.extend(["", "## What is not measured (blocking for any record claim)", ""])
    if missing:
        lines.extend(f"- {m}" for m in missing)
    else:
        lines.append("- Nothing: all three tasks have a measured cost and qubit count.")
    lines.extend(
        [
            "",
            "A record claim requires `public_score >` the leaderboard record from a",
            "polled `COMPLETE` Kaggle submission of *this* archive — a measured local",
            "GM is a forecast, not a score.",
            "",
        ]
    )
    return "\n".join(lines)


def download_release_summary(tag: str, directory: Path) -> Path | None:
    """Fetch ``verification_summary.json`` from a GitHub release (needs ``gh`` authed)."""
    directory.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["gh", "release", "download", tag, "-p", "verification_summary.json", "-D", str(directory), "--clobber"],
        capture_output=True,
        text=True,
    )
    path = directory / "verification_summary.json"
    if proc.returncode != 0 or not path.is_file():
        # Fallback: the Release *asset* URL (release-assets.githubusercontent.com)
        # can be unreachable from restricted sandboxes; read the asset metadata and
        # report why, instead of silently pretending the summary does not exist.
        assets = subprocess.run(
            ["gh", "api", f"repos/{{owner}}/{{repo}}/releases/tags/{tag}"],
            capture_output=True,
            text=True,
        )
        if assets.returncode != 0:
            return None
        try:
            payload = json.loads(assets.stdout)
        except json.JSONDecodeError:
            return None
        names = [a.get("name") for a in payload.get("assets", [])]
        if "verification_summary.json" not in names:
            return None
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        detail = err[-1][:200] if err else "unknown download error"
        raise RuntimeError(f"{tag}: verification_summary.json exists but download failed: {detail}")
    return path


def release_tags_with_summary(limit: int = 60) -> list[str]:
    """List release tags (newest first) via the GitHub REST API; [] if unavailable.

    ``gh release list --json`` is not available in every ``gh`` build, so the API
    is used directly (``GH_TOKEN`` is honoured by ``gh api``).
    """
    out: list[str] = []
    page = 1
    while len(out) < limit:
        proc = subprocess.run(
            ["gh", "api", f"repos/{{owner}}/{{repo}}/releases?per_page=100&page={page}"],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            return out
        try:
            rows = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return out
        if not isinstance(rows, list) or not rows:
            return out
        rows = [r for r in rows if r.get("tag_name") and not r.get("draft")]
        rows.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        out.extend(r["tag_name"] for r in rows)
        if len(rows) < 100:
            return out[:limit]
        page += 1
    return out[:limit]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the measured VQCC evidence ledger")
    parser.add_argument("--summary", action="append", default=[], help="verification_summary.json (repeatable)")
    parser.add_argument("--release", action="append", default=[], help="GitHub release tag to pull a summary from")
    parser.add_argument("--release-limit", type=int, default=0, help="Also scan the N newest releases")
    parser.add_argument("--target", type=float, default=TARGET_GM_SCORE)
    parser.add_argument("--manifest", default="analysis/top10_manifest.json")
    parser.add_argument("--out-md", default="analysis/EVIDENCE_LEDGER.md")
    parser.add_argument("--out-json", default="analysis/EVIDENCE_LEDGER.json")
    args = parser.parse_args(list(argv) if argv is not None else None)

    summaries: list[tuple[str, Mapping[str, Any]]] = []
    unreachable: list[str] = []
    for raw in args.summary:
        path = Path(raw)
        if not path.is_file():
            print(f"skip (missing): {path}")
            continue
        summaries.append((str(path), json.loads(path.read_text(encoding="utf-8"))))

    tags = list(args.release)
    if args.release_limit > 0:
        candidates = [t for t in release_tags_with_summary() if t not in tags]
        tags.extend(candidates[: args.release_limit])

    if tags:
        with tempfile.TemporaryDirectory() as tmp:
            for i, tag in enumerate(tags):
                try:
                    got = download_release_summary(tag, Path(tmp) / f"r{i}")
                except RuntimeError as exc:
                    unreachable.append(tag)
                    print(f"unreachable asset: {exc}")
                    continue
                if got is None:
                    print(f"skip (no summary asset): {tag}")
                    continue
                summaries.append((f"release:{tag}", json.loads(got.read_text(encoding="utf-8"))))
                got.unlink(missing_ok=True)

    ledger = build_ledger(summaries, target=args.target, manifest_path=args.manifest)
    if unreachable:
        ledger["unreachable_release_assets"] = unreachable
    md = render_markdown(ledger)
    for out, payload in ((args.out_md, md), (args.out_json, json.dumps(ledger, indent=2) + "\n")):
        path = Path(out)
        if path.parent and str(path.parent):
            path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(payload, encoding="utf-8")
        print(f"wrote {path}")

    lev = ledger["ledger"]
    print(
        f"measured_gm={lev.get('measured_gm')} target={lev.get('target_gm')} "
        f"missing={len(ledger['missing'])}"
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
