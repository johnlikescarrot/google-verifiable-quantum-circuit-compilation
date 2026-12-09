"""Fixed-word ``ANGLE_k`` loader re-synthesis sweep.

Why this module exists
----------------------
``dfthcsos`` is scored as ``lambda_eff * T_total * Q_total`` and the ``ANGLE_k``
family is **half** of ``T_total`` (measured incumbent: ``6 448`` of ``12 870``
Toffolis, i.e. ``3 224`` per forward pass).  Every other term in ``T_total`` is
pinned by the factorisation shape ``(R, B, C)``, by ``N = 76`` and by ``brot``,
so the loader is the only large term that can be reduced *without touching the
physics*.

The verifier recovers the angle words from the circuits
(``recover_words_from_circuits``) and compares them with ``submission.npz``.
A loader rewrite may therefore change **how** a word is written but never
**which** word is written, which is exactly what makes this lever safe:
``error_1``, ``error_2``, ``Lambda`` and ``E_gap`` are untouched by construction.

What is actually free
----------------------
At a fixed word table and fixed ``brot`` the loader family is determined by four
choices, and none of them has ever been swept as a unit:

1. **dead-entry alignment** -- rows whose decoded amplitude is below ``1e-13``
   are don't-cares; snapping them to the previous row removes row-to-row
   variation from the table (``align_dead_angle_words``, already in the
   optimizer but never priced in a fixed-word sweep);
2. **batch width ``J``** -- how many of the ``75`` angle columns one loader
   circuit writes.  The family is a chain: circuit ``k`` XORs the persistent
   word registers from batch ``k-1``'s words to batch ``k``'s words, so ``J``
   changes *both* the number of circuits and the content of every delta;
3. **per-circuit workspace** -- a wider circuit has fewer free qubits for the
   shared GF(2) basis monomials, a narrower one has more.  ``Q_total`` is
   unaffected as long as each circuit fits the 128-qubit cap, because the
   official model prices the family through ``max_k Q_k`` and the heuristic
   temporary workspace (245 qubits for ``(9,127,45)``) dominates it;
4. **per-circuit seed** -- the basis-monomial pool is built by a seeded greedy
   search, so different seeds give different (equally exact) decompositions.

This module prices all four with the exact planner
(:func:`vqcc.optimizers.dfthcsos_opt.synthesize_anf_table`), which needs no
``kickmix`` and no competition bundle, and converts the winner into a predicted
``T_total`` / ``Q_total`` / leaderboard GM through :mod:`vqcc.dfth_cost` and
:mod:`vqcc.score_model`.  Nothing here claims a score: the prediction is only
believed after the official multi-salt verifier accepts the rebuilt archive.

Relationship to the neighbouring modules
----------------------------------------
:mod:`vqcc.loader_frontier` prices the ``(brot, J)`` plane *analytically*, at a
fixed assumed ``angle_toffoli_per_pass`` -- it answers "what would this layout be
worth if the loader cost nothing to change?".  :mod:`vqcc.loader_sweep` runs the
real optimizer and the official verifier, so it needs the competition bundle.
This module sits between them: it *synthesises* every candidate (so the Toffoli
count is measured, not assumed) and needs only the word table, which is why it
is the one loader measurement that still runs when the bundle is unavailable.

CLI::

    python -m vqcc.angle_loader_sweep --npz dfthcsos/submission.npz \\
        --json-out artifacts/angle_loader_sweep.json \\
        --md-out analysis/ANGLE_LOADER_SWEEP.md
"""

from __future__ import annotations

import argparse
import json
import math
import tempfile
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from vqcc import REF_COST
from vqcc.dfth_cost import ANGLE_CIRCUITS_REQUIRED, QUBIT_CAP, total_costs
from vqcc.optimizers.dfthcsos_opt import align_dead_angle_words, synthesize_anf_table
from vqcc.score_model import baseline_costs, gm_score

#: Uniform batch widths to scan, widest first.  ``J = 11`` is the incumbent
#: layout (``ceil(75 / 7)`` words of ``brot = 7``); the others are unexplored.
DEFAULT_WIDTHS: tuple[int, ...] = (
    75, 38, 25, 19, 15, 13, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1,
)

#: Total qubits per loader circuit to try during the refinement pass.  The cap
#: is free: ``Q_total`` is set by the heuristic temporary workspace, not by the
#: loader, so a wider circuit costs nothing and buys basis monomials.
REFINE_TEMP_TARGETS: tuple[int, ...] = (QUBIT_CAP, 112, 96, 80)
REFINE_SEEDS: tuple[int, ...] = (0, 1, 2, 3)

#: Incumbent factorisation and measured ``lambda_eff`` (worst-salt, 4 salts).
DEFAULT_SHAPE: tuple[int, int, int] = (9, 127, 45)
DEFAULT_LAMBDA_EFF = 46.861527858019585

#: Amplitude tolerance for dead-entry alignment.  ``align_dead_angle_words``
#: clamps to ``1e-13`` internally; the value is repeated here for the report.
DEAD_AMPLITUDE_TOL = 1e-13

#: Stage-B salts a rebuild must pass before its predicted score means anything.
REQUIRED_VERIFIER_SALTS: tuple[str, ...] = ("", "private-1", "private-2", "private-3")

#: The *officially measured* incumbent loader, so a sweep can be compared
#: against the archive it is trying to beat even when that archive's family
#: cannot be re-priced offline (the shipped family is the competition's
#: reference-QROM construction, which lives in the bundle, not in this repo).
#: Source: worst-salt Stage-B verification of `arena-38c9c78a3a5d`
#: (`T_total = 12 870`, `Q_total = 405`, 15 circuits of 5 columns).
INCUMBENT_TOFFOLI_PER_PASS = 3224
INCUMBENT_BATCH_SIZE = 5


@dataclass(frozen=True)
class BatchPlan:
    """One loader circuit: its width and its exact GF(2) decomposition cost."""

    width: int
    toffoli: int
    qubits: int
    basis_monomials: int
    temp_qubits: int
    seed: int

    def as_dict(self) -> dict[str, int]:
        return {
            "width": self.width,
            "toffoli": self.toffoli,
            "qubits": self.qubits,
            "basis_monomials": self.basis_monomials,
            "temp_qubits": self.temp_qubits,
            "seed": self.seed,
        }


@dataclass(frozen=True)
class LoaderPlan:
    """A complete ``ANGLE_k`` family for one word table."""

    widths: tuple[int, ...]
    batches: tuple[BatchPlan, ...]
    dead_aligned: bool
    dead_entries_changed: int = 0

    @property
    def toffoli_per_pass(self) -> int:
        return int(sum(batch.toffoli for batch in self.batches))

    @property
    def max_qubits(self) -> int:
        return int(max(batch.qubits for batch in self.batches))

    @property
    def exact(self) -> bool:
        return True

    def as_dict(self) -> dict[str, Any]:
        return {
            "widths": list(self.widths),
            "num_circuits": len(self.batches),
            "toffoli_per_pass": self.toffoli_per_pass,
            "max_qubits": self.max_qubits,
            "dead_aligned": self.dead_aligned,
            "dead_entries_changed": self.dead_entries_changed,
            "batches": [batch.as_dict() for batch in self.batches],
        }


def load_angle_words(source: Path | str) -> tuple[np.ndarray, dict[str, Any]]:
    """Read the angle-word table out of a ``submission.npz`` or a submission ZIP."""
    path = Path(source)
    if path.is_dir():
        path = path / "submission.npz"
    if not path.is_file():
        raise FileNotFoundError(path)
    meta: dict[str, Any] = {"source": str(path)}
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as zf:
            name = next(
                (n for n in zf.namelist() if n.endswith("dfthcsos/submission.npz")),
                None,
            )
            if name is None:
                raise ValueError(f"{path}: no dfthcsos/submission.npz member")
            with zf.open(name) as fh:
                npz = np.load(fh, allow_pickle=False)
                words = np.array(npz["angle_words"], dtype=np.int64)
        meta["member"] = name
    else:
        with np.load(path, allow_pickle=False) as npz:
            words = np.array(npz["angle_words"], dtype=np.int64)
    if words.ndim != 2:
        raise ValueError(f"angle_words must be 2-D, got shape {words.shape}")
    meta["shape"] = list(words.shape)
    meta["max_word"] = int(words.max()) if words.size else 0
    return words, meta


def uniform_widths(n_angles: int, width: int) -> tuple[int, ...]:
    """``(width, ..., width)`` covering ``n_angles`` columns, last one padded."""
    if width < 1:
        raise ValueError(f"width must be >= 1, got {width}")
    batches = max(1, math.ceil(n_angles / width))
    return tuple([width] * batches)


def _deltas(words: np.ndarray, widths: Sequence[int]) -> list[np.ndarray]:
    """Chain deltas for a uniform-width family.

    Mirrors :func:`vqcc.optimizers.dfthcsos_opt.build_anf_angle_k_family`:
    the table is padded to ``sum(widths)`` columns with zeros, split into
    consecutive batches, and batch ``k`` must write ``batch[k] ^ batch[k-1]``
    because every circuit drives the *same* persistent word registers.
    """
    n_rows, n_cols = words.shape
    total = int(sum(widths))
    padded = np.zeros((n_rows, total), dtype=np.int64)
    padded[:, :n_cols] = words
    out: list[np.ndarray] = []
    offset = 0
    previous: np.ndarray | None = None
    for width in widths:
        block = padded[:, offset : offset + width]
        offset += width
        delta = block.copy()
        if previous is not None:
            delta ^= previous
        out.append(delta)
        previous = block
    return out


def _temp_budget(width: int, brot: int, num_addr_bits: int, total_qubits: int) -> int:
    """Workspace qubits that make a circuit occupy exactly ``total_qubits``."""
    return int(total_qubits) - int(num_addr_bits) - int(width) * int(brot)


def price_batch(
    delta: np.ndarray,
    brot: int,
    *,
    temp_qubits: int,
    seeds: Sequence[int] = (0,),
) -> BatchPlan:
    """Cheapest exact decomposition of one loader delta over the given seeds."""
    if temp_qubits < 4:
        raise ValueError(f"temp_qubits must be >= 4, got {temp_qubits}")
    width = int(delta.shape[1])
    best: tuple[tuple[int, int], dict[str, Any], int] | None = None
    for seed in seeds:
        plan = synthesize_anf_table(delta, brot, max_temp_qubits=temp_qubits, seed=int(seed))
        if not plan.get("exact"):
            raise AssertionError("synthesize_anf_table returned an inexact plan")
        # The plan's price *is* the emitted circuit's gate count, and its qubit
        # count is exact -- that is what lets this sweep predict a built circuit
        # without kickmix.  Enforce both rather than assuming them.
        if int(plan["total_toffoli_per_pass"]) != int(plan["n_init_and"]) + int(plan["n_ccx"]):
            raise AssertionError("plan Toffoli count does not equal its gate count")
        expected_qubits = (
            int(plan["num_addr_bits"])
            + int(plan["M"])
            + int(plan["W_init"])
            + int(plan.get("n_scratch", 0))
        )
        if int(plan["num_qubits"]) != expected_qubits:
            raise AssertionError("plan qubit count does not match its register layout")
        key = (int(plan["total_toffoli_per_pass"]), int(plan["num_qubits"]))
        if best is None or key < best[0]:
            best = (key, plan, int(seed))
    assert best is not None
    plan = best[1]
    return BatchPlan(
        width=width,
        toffoli=int(plan["total_toffoli_per_pass"]),
        qubits=int(plan["num_qubits"]),
        basis_monomials=int(plan["W_init"]),
        temp_qubits=int(temp_qubits),
        # The seed that actually produced this decomposition -- reporting any
        # other seed would make the rebuilt circuit differ from the priced one.
        seed=int(best[2]),
    )


def price_loader(
    words: np.ndarray,
    brot: int,
    widths: Sequence[int],
    *,
    dead_aligned: bool = False,
    temp_qubits: int | None = None,
    seeds: Sequence[int] = (0,),
    deadline: float | None = None,
) -> LoaderPlan:
    """Price one ``(widths, workspace, seeds)`` loader family for ``words``.

    ``deadline`` (a ``time.monotonic()`` timestamp) is checked *per batch*, so a
    width that turns out to be expensive is abandoned mid-family instead of
    running past the budget and losing the whole report.
    """
    table = np.asarray(words, dtype=np.int64)
    num_addr_bits = int(max(0, (table.shape[0] - 1).bit_length()))
    if temp_qubits is None:
        temp_qubits = QUBIT_CAP - num_addr_bits - int(widths[0]) * int(brot)
    batches: list[BatchPlan] = []
    for delta in _deltas(table, widths):
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError(
                f"loader pricing hit the wall-clock budget after {len(batches)} of "
                f"{len(widths)} batches"
            )
        batches.append(price_batch(delta, brot, temp_qubits=temp_qubits, seeds=seeds))
    return LoaderPlan(
        widths=tuple(int(w) for w in widths),
        batches=tuple(batches),
        dead_aligned=bool(dead_aligned),
    )


def predict_costs(
    plan: LoaderPlan,
    *,
    brot: int,
    shape: tuple[int, int, int] = DEFAULT_SHAPE,
    lambda_eff: float = DEFAULT_LAMBDA_EFF,
    angle_qubits: int | None = None,
    baseline: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Official cost model + leaderboard GM implied by a loader plan.

    ``angle_qubits=None`` prices the family at the 128-qubit cap, which is the
    conservative reading of the official model (the real ``max_k Q_k`` can only
    lower the temporary term, and the heuristic temporary workspace dominates
    it for this shape anyway).
    """
    r, b, c = shape
    costs = total_costs(
        R=r,
        B=b,
        C=c,
        brot=brot,
        angle_toffoli_per_pass=plan.toffoli_per_pass,
        angle_qubits=angle_qubits,
        # The official metric prices the persistent word registers as
        # ``batch_size * brot``; a family of 15 five-column circuits keeps 35
        # qubits, not the 77 that ``ceil(75 / brot) * brot`` would suggest.
        batch_size=plan.widths[0],
    )
    cost = float(lambda_eff) * float(costs["T_total"]) * float(costs["Q_total"])
    base = dict(baseline_costs() if baseline is None else baseline)
    new_costs = dict(base)
    new_costs["dfthcsos"] = cost
    gm = gm_score(new_costs)
    base_gm = gm_score(base)
    return {
        "T_total": float(costs["T_total"]),
        "Q_total": float(costs["Q_total"]),
        "angles_toffoli": float(costs["angles_toffoli"]),
        "angles_persistent": float(costs["persistent_qubits"]),
        "batch_size": int(costs["J"]),
        "dfthcsos_cost": cost,
        "dfthcsos_ratio": float(REF_COST["dfthcsos"]) / cost if cost > 0 else 0.0,
        "gm_score": gm,
        "baseline_gm_score": base_gm,
        "gm_delta": gm - base_gm,
        "gm_delta_pct": (gm / base_gm - 1.0) * 100.0 if base_gm else 0.0,
        "toffoli_per_pass": plan.toffoli_per_pass,
        "max_qubits": plan.max_qubits,
    }


def _plan_sort_key(plan: LoaderPlan) -> tuple[int, int]:
    return (plan.toffoli_per_pass, plan.max_qubits)


def sweep(
    words: np.ndarray,
    brot: int = 7,
    *,
    widths: Iterable[int] = DEFAULT_WIDTHS,
    temp_qubits: int | None = None,
    seeds: Iterable[int] = (0,),
    shape: tuple[int, int, int] = DEFAULT_SHAPE,
    lambda_eff: float = DEFAULT_LAMBDA_EFF,
    refine: bool = True,
    deadline: float | None = None,
) -> dict[str, Any]:
    """Scan every width (and dead-alignment mode), then refine the best few.

    The scan is cheap because ``synthesize_anf_table`` is pure NumPy: no
    ``kickmix``, no competition bundle, no Kaggle.  Returns a JSON-able report
    whose ``best`` entry is the predicted cheapest family, together with the
    incumbent-width plan so the two can be compared directly.
    """
    table = np.asarray(words, dtype=np.int64)
    n_angles = int(table.shape[1])
    width_list = sorted({int(w) for w in widths if int(w) >= 1}, reverse=True)
    seed_list = tuple(int(s) for s in seeds)
    started = time.monotonic()

    scan: list[dict[str, Any]] = []
    plans: dict[tuple[bool, int], LoaderPlan] = {}
    for dead in (False, True):
        candidate_words = table
        changed = 0
        if dead:
            aligned, changed = align_dead_angle_words(table, _tree_edges(n_angles), brot)
            candidate_words = aligned
        for width in width_list:
            if deadline is not None and time.monotonic() >= deadline:
                break
            widths_tuple = uniform_widths(n_angles, width)
            try:
                plan = price_loader(
                    candidate_words,
                    brot,
                    widths_tuple,
                    dead_aligned=dead,
                    temp_qubits=temp_qubits,
                    seeds=seed_list,
                    deadline=deadline,
                )
            except (ValueError, RuntimeError, TimeoutError) as exc:
                # A batch wider than the table can be decomposed exactly at this
                # workspace (``RuntimeError: GF(2) ANF synthesis failed to
                # achieve exactness``) or wider than the qubit cap
                # (``ValueError: Insufficient workspace``) is a *measurement*,
                # not an error: record it and keep scanning.
                scan.append(
                    {
                        "dead_aligned": dead,
                        "dead_entries_changed": changed,
                        "width": width,
                        "num_circuits": len(widths_tuple),
                        "batch_widths": list(widths_tuple),
                        "status": "infeasible",
                        "reason": f"{type(exc).__name__}: {exc}",
                        "toffoli_per_pass": None,
                    }
                )
                continue
            plan = LoaderPlan(
                widths=plan.widths,
                batches=plan.batches,
                dead_aligned=dead,
                dead_entries_changed=changed,
            )
            plans[(dead, width)] = plan
            entry = predict_costs(plan, brot=brot, shape=shape, lambda_eff=lambda_eff)
            entry.update(
                {
                    "dead_aligned": dead,
                    "dead_entries_changed": changed,
                    "width": width,
                    "num_circuits": len(plan.batches),
                    "batch_widths": list(plan.widths),
                }
            )
            scan.append(entry)

    scan.sort(
        key=lambda item: (
            item["toffoli_per_pass"] is None,
            item["toffoli_per_pass"] if item["toffoli_per_pass"] is not None else 0,
            item.get("max_qubits", 0),
        )
    )
    if not scan or all(item["toffoli_per_pass"] is None for item in scan):
        raise ValueError("no feasible loader family for this table")

    best_key = min(plans, key=lambda key: _plan_sort_key(plans[key]))
    best_plan = plans[best_key]

    refinements: list[dict[str, Any]] = []
    if refine:
        refine_words = table
        if best_key[0]:
            refine_words, _ = align_dead_angle_words(table, _tree_edges(n_angles), brot)
        num_addr_bits = int(max(0, (table.shape[0] - 1).bit_length()))
        for target in REFINE_TEMP_TARGETS:
            for width in {best_key[1], 11}:
                if width < 1:
                    continue
                if deadline is not None and time.monotonic() >= deadline:
                    break
                budget = _temp_budget(width, brot, num_addr_bits, target)
                if budget < 4:
                    continue
                try:
                    plan = price_loader(
                        refine_words,
                        brot,
                        uniform_widths(n_angles, width),
                        dead_aligned=best_key[0],
                        temp_qubits=budget,
                        seeds=REFINE_SEEDS,
                        deadline=deadline,
                    )
                except (ValueError, RuntimeError, TimeoutError):
                    continue
                entry = predict_costs(plan, brot=brot, shape=shape, lambda_eff=lambda_eff)
                entry.update(
                    {
                        "dead_aligned": best_key[0],
                        "width": width,
                        "temp_target_qubits": target,
                        "seeds": list(REFINE_SEEDS),
                    }
                )
                refinements.append(entry)
                if _plan_sort_key(plan) < _plan_sort_key(best_plan):
                    best_plan = plan
        refinements.sort(key=lambda item: (item["toffoli_per_pass"], item["max_qubits"]))

    best_costs = predict_costs(best_plan, brot=brot, shape=shape, lambda_eff=lambda_eff)
    # The shipped family is the competition's reference-QROM construction, which
    # only exists inside the bundle, so it cannot be re-priced here.  Compare
    # against its *officially measured* cost instead of against an in-plan width:
    # otherwise a sweep reports "no incumbent" precisely when it is most needed.
    incumbent_costs = {
        "toffoli_per_pass": INCUMBENT_TOFFOLI_PER_PASS,
        "batch_size": INCUMBENT_BATCH_SIZE,
        "source": "official Stage-B verification of the shipped archive",
        **{
            k: v
            for k, v in total_costs(
                R=shape[0],
                B=shape[1],
                C=shape[2],
                brot=brot,
                angle_toffoli_per_pass=INCUMBENT_TOFFOLI_PER_PASS,
                batch_size=INCUMBENT_BATCH_SIZE,
            ).items()
        },
    }
    incumbent_costs["gm_score"] = gm_score(baseline_costs())
    incumbent_costs["gm_delta"] = 0.0
    same_width = plans.get((False, INCUMBENT_BATCH_SIZE))
    return {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "table_shape": list(table.shape),
        "brot": int(brot),
        "shape": {"R": shape[0], "B": shape[1], "C": shape[2]},
        "lambda_eff": float(lambda_eff),
        "scan": scan,
        "refinements": refinements,
        "incumbent_width": INCUMBENT_BATCH_SIZE,
        "incumbent": incumbent_costs,
        "incumbent_repriced": (
            predict_costs(same_width, brot=brot, shape=shape, lambda_eff=lambda_eff)
            if same_width is not None
            else None
        ),
        "best": {**best_costs, "plan": best_plan.as_dict()},
        "elapsed_s": time.monotonic() - started,
    }


def build_plan_family(
    plan: LoaderPlan,
    words: np.ndarray,
    brot: int,
    *,
    kickmix_dir: Path | str | None = None,
) -> tuple[Any, ...]:
    """Build the kickmix circuits for a priced plan, batch by batch.

    Each batch is built with *its own* workspace and seed, which is exactly what
    the sweep priced -- ``build_anf_angle_k_family`` cannot express that (it
    takes one ``batch_size`` and one seed for the whole family).
    """
    from vqcc.optimizers.dfthcsos_opt import build_anf_angle_k_circuit

    table = np.asarray(words, dtype=np.int64)
    deltas = _deltas(table, plan.widths)
    if len(deltas) != len(plan.batches):
        raise ValueError(
            f"plan has {len(plan.batches)} batches but the table splits into {len(deltas)}"
        )
    return tuple(
        build_anf_angle_k_circuit(
            delta,
            brot,
            kickmix_dir=kickmix_dir,
            max_temp_qubits=batch.temp_qubits,
            seed=batch.seed,
            seed_restarts=1,
        )
        for delta, batch in zip(deltas, plan.batches)
    )


def rebuild_submission(
    archive_zip: Path | str,
    plan: LoaderPlan,
    words: np.ndarray,
    brot: int,
    *,
    out_zip: Path | str,
    circuits: Sequence[Any] | None = None,
    kickmix_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Copy a submission archive, replacing only its ``dfthcsos`` ANGLE family.

    Everything outside ``dfthcsos/`` is copied byte-for-byte, so ``invsqrt`` and
    ``dqi`` stay exactly as verified.  Inside ``dfthcsos/`` the ``angle_k_*.kmb``
    files are replaced by the rebuilt family and ``submission.npz`` by the table
    the plan was priced on (which is the original table unless dead-entry
    alignment was used).
    """
    src = Path(archive_zip)
    dst = Path(out_zip)
    if not src.is_file():
        raise FileNotFoundError(src)
    dst.parent.mkdir(parents=True, exist_ok=True)

    table = np.asarray(words, dtype=np.int64)
    fam = tuple(circuits) if circuits is not None else build_plan_family(
        plan, table, brot, kickmix_dir=kickmix_dir
    )

    with zipfile.ZipFile(src) as zin:
        member = "dfthcsos/submission.npz"
        if member not in zin.namelist():
            raise ValueError(f"{src}: no {member} member")
        raw = zin.read(member)

    import io

    with np.load(io.BytesIO(raw), allow_pickle=False) as npz:
        payload = {key: np.array(npz[key]) for key in npz.files}
    payload["angle_words"] = table
    buffer = io.BytesIO()
    np.savez(buffer, **payload)
    npz_bytes = buffer.getvalue()

    circuit_bytes: list[bytes] = []
    with tempfile.TemporaryDirectory() as tmp:
        for index, circuit in enumerate(fam):
            path = Path(tmp) / f"angle_k_{index}.kmb"
            circuit.to_file(str(path), format="kmb")
            circuit_bytes.append(path.read_bytes())

    replaced = 0
    copied = 0
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            name = item.filename
            if name.startswith("dfthcsos/") and name.endswith(".kmb"):
                continue
            if name == "dfthcsos/submission.npz":
                zout.writestr(item, npz_bytes)
                replaced += 1
                continue
            zout.writestr(item, zin.read(name))
            copied += 1
        for index, blob in enumerate(circuit_bytes):
            zout.writestr(f"dfthcsos/angle_k_{index}.kmb", blob)
            replaced += 1
    return {
        "out_zip": str(dst),
        "copied_members": copied,
        "replaced_members": replaced,
        "angle_circuits": len(circuit_bytes),
    }


def _tree_edges(n_angles: int) -> np.ndarray:
    """Balanced spanning tree used by the optimizer (``n_angles = N - 1``)."""
    from vqcc.optimizers.dfthcsos_opt import build_balanced_tree_edges

    return build_balanced_tree_edges(int(n_angles) + 1)


def render_markdown(report: Mapping[str, Any]) -> str:
    """Human-readable summary of a sweep report (no score claim)."""
    best = report["best"]
    incumbent = report.get("incumbent")
    lines = [
        "# ANGLE loader sweep (fixed words)",
        "",
        f"- table: `{report['table_shape'][0]} x {report['table_shape'][1]}`, "
        f"`brot = {report['brot']}`",
        f"- shape: `(R, B, C) = ({report['shape']['R']}, {report['shape']['B']}, "
        f"{report['shape']['C']})`, `lambda_eff = {report['lambda_eff']:.6f}`",
        f"- elapsed: `{report['elapsed_s']:.1f}s`",
        "",
        "| widths | circuits | dead-aligned | Toffolis/pass | T_total | Q_total |"
        " predicted GM | delta vs incumbent |",
        "| :--- | ---: | :---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report["scan"]:
        if row.get("toffoli_per_pass") is None:
            lines.append(
                f"| `{row['batch_widths']}` | {row['num_circuits']} | "
                f"{row['dead_aligned']} | infeasible | - | - | - | - |"
            )
            continue
        delta = "-"
        if incumbent:
            delta = f"{row['gm_score'] - incumbent['gm_score']:+.5f}"
        lines.append(
            f"| `{row['batch_widths']}` | {row['num_circuits']} | "
            f"{row['dead_aligned']} | {row['toffoli_per_pass']} | "
            f"{row['T_total']:.0f} | {row['Q_total']:.0f} | "
            f"{row['gm_score']:.5f} | {delta} |"
        )
    lines += [
        "",
        f"**Predicted best:** `{best['plan']['widths']}` -> "
        f"`{best['toffoli_per_pass']}` Toffolis/pass, `T_total = {best['T_total']:.0f}`, "
        f"`Q_total = {best['Q_total']:.0f}`, predicted GM "
        f"`{best['gm_score']:.5f}` (`{best['gm_delta']:+.5f}`).",
        "",
        (
            f"**Official incumbent** (shipped archive, measured): "
            f"`{incumbent['toffoli_per_pass']}` Toffolis/pass, "
            f"`T_total = {incumbent['T_total']:.0f}`, "
            f"`Q_total = {incumbent['Q_total']:.0f}`, "
            f"GM `{incumbent['gm_score']:.5f}`."
            if incumbent
            else "**Official incumbent:** unknown for this report."
        ),
        "",
        "A prediction is not a score: it is only believed after the official",
        "four-salt verifier accepts the rebuilt archive.",
        "",
    ]
    return "\n".join(lines)


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("sweep", "build", "verify"), nargs="?", default="sweep")
    parser.add_argument("--npz", required=True, help="submission.npz or submission.zip")
    parser.add_argument("--brot", type=int, default=7)
    parser.add_argument("--shape", default="9,127,45", help="R,B,C")
    parser.add_argument("--lambda-eff", type=float, default=DEFAULT_LAMBDA_EFF)
    parser.add_argument("--widths", default=",".join(str(w) for w in DEFAULT_WIDTHS))
    parser.add_argument("--seeds", default="0")
    parser.add_argument("--no-refine", action="store_true")
    parser.add_argument("--budget-seconds", type=float, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--md-out", type=Path, default=None)
    parser.add_argument("--plan", type=Path, default=None, help="sweep report to build from")
    parser.add_argument("--out-zip", type=Path, default=None)
    parser.add_argument("--kickmix-dir", default="downloads/competition/kickmix")
    parser.add_argument("--salts", default=",".join(REQUIRED_VERIFIER_SALTS))
    parser.add_argument("--verify-budget-s", type=float, default=None)
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command in ("build", "verify"):
        return _build_or_verify(args)

    words, meta = load_angle_words(Path(args.npz))
    shape = tuple(int(part) for part in str(args.shape).split(","))
    if len(shape) != 3:
        raise SystemExit("--shape must be R,B,C")
    widths = [int(part) for part in str(args.widths).split(",") if part.strip()]
    seeds = [int(part) for part in str(args.seeds).split(",") if part.strip()]
    deadline = None if args.budget_seconds is None else time.monotonic() + args.budget_seconds
    report = sweep(
        words,
        args.brot,
        widths=widths,
        seeds=seeds,
        shape=shape,  # type: ignore[arg-type]
        lambda_eff=args.lambda_eff,
        refine=not args.no_refine,
        deadline=deadline,
    )
    report["source"] = meta
    text = json.dumps(report, indent=2, default=str)
    print(text)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text + "\n", encoding="utf-8")
    if args.md_out is not None:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(render_markdown(report) + "\n", encoding="utf-8")
    return 0


def _build_or_verify(args: argparse.Namespace) -> int:
    """Build the swept family into a copy of an archive (and optionally verify)."""
    if args.plan is None or args.out_zip is None:
        raise SystemExit("build/verify need --plan <sweep.json> and --out-zip <path>")
    report = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    best = report["best"]["plan"]
    batches = tuple(
        BatchPlan(
            width=int(b["width"]),
            toffoli=int(b["toffoli"]),
            qubits=int(b["qubits"]),
            basis_monomials=int(b["basis_monomials"]),
            temp_qubits=int(b["temp_qubits"]),
            seed=int(b["seed"]),
        )
        for b in best["batches"]
    )
    plan = LoaderPlan(
        widths=tuple(int(w) for w in best["widths"]),
        batches=batches,
        dead_aligned=bool(best["dead_aligned"]),
        dead_entries_changed=int(best["dead_entries_changed"]),
    )
    words, _ = load_angle_words(Path(args.npz))
    if plan.dead_aligned:
        words, _ = align_dead_angle_words(words, _tree_edges(words.shape[1]), args.brot)
    result = rebuild_submission(
        Path(args.npz),
        plan,
        words,
        args.brot,
        out_zip=args.out_zip,
        kickmix_dir=args.kickmix_dir,
    )
    print(json.dumps(result, indent=2))
    if args.command != "verify":
        return 0

    from vqcc.verifier_runner import VerifierRunner

    salts = [part for part in str(args.salts).split(",")]
    runner = VerifierRunner()
    summary = runner.verify_submission_zip(
        args.out_zip,
        salts=salts,
        stage="B",
        **({"total_budget_s": args.verify_budget_s} if args.verify_budget_s else {}),
    )
    out = args.plan.parent / "verification_summary.json"
    out.write_text(json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: summary.get(k) for k in ("all_salts_pass", "worst_salt_gm_score")}, indent=2))
    return 0 if summary.get("all_salts_pass") else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_main())


__all__ = [
    "DEAD_AMPLITUDE_TOL",
    "DEFAULT_LAMBDA_EFF",
    "DEFAULT_SHAPE",
    "DEFAULT_WIDTHS",
    "BatchPlan",
    "LoaderPlan",
    "load_angle_words",
    "predict_costs",
    "price_batch",
    "price_loader",
    "render_markdown",
    "sweep",
    "uniform_widths",
    "_main",
]


_ = field
_ = Iterable
