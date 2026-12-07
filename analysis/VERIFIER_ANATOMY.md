# Verifier & Candidate Circuit Anatomy

## 1. Official Verifier Source Files
### `dfthcsos/__init__.py`
```python
"""Benchmark III: DFTHC-SOS block-encoding cost (``lambda_eff * T_total * Q_total``).

The verifier of the Qaggle DFTHC-SOS competition: ``dfthcsos.verify.verify``
scores a submission (kickmix ``ANGLE_k`` circuits plus the factorization they
were built from). The package is self-contained: numpy, scipy and kickmix only.
"""

```

### `dfthcsos/example_submission/angle_k_reference_circuit.py`
```python
"""Write the ANGLE_k kickmix circuits for the angle words of a submission.

The verifier scores ``.kmx`` (or binary ``.kmb``, with ``--format kmb``)
circuits. This script writes them, with kickmix alone, from the ``angle_words`` table stored in a ``submission.npz``; it is how
the example's circuits ``FeMoCo76o113e/angle_k_*.kmx`` can be rebuilt. From
the qaggle repository root::

    EX=dfthcsos/example_submission/FeMoCo76o113e
    python dfthcsos/example_submission/angle_k_reference_circuit.py $EX/submission.npz OUT_DIR --brot 12 --batch-size 8
    python dfthcsos/verify.py $EX/submission.npz OUT_DIR --tree-edges $EX/submission.npz

``angle_words`` has one row per vector (``N + R*B`` rows: the ``N`` one-body
rows, then the ``R*B`` two-body rows) and ``N - 1`` integer words of ``brot``
bits each. The input is an ``.npz`` with an ``angle_words`` entry or an
``.npy`` holding the table. ``OUT_DIR`` receives ``angle_k_0.kmx``,
``angle_k_1.kmx``, ...; existing files are not overwritten without
``--overwrite``.

Circuit ``k`` is the XOR oracle ``|a>|z> -> |a>|z XOR delta[k, a]>``: row ``a``
is split into batches of ``J`` words (zero padded), ``delta[0] = batch[0]`` and
``delta[k] = batch[k] XOR batch[k-1]`` (see "What a submission must do" in
``dfthcsos/SCORING_README.md``). Each circuit is an ordinary QROM, built the way
Qualtran's ``QROM`` decomposes: an uncontrolled segment-tree unary iteration
over the ``selection`` register (at most ``N + R*B - 2`` Toffolis and
``ceil(log2(N + R*B)) - 1`` ancillas, uncomputed by measurement) that XORs the
words of each address into the ``word_j`` registers. These are the gates of the
dfthc-sos starter kit's circuits: for the example, the files equal the starter
kit's apart from their comment lines.
"""

from __future__ import annotations

from collections.abc import Sequence
from math import ceil
from operator import index
from pathlib import Path
import sys
from typing import Any

import kickmix as km
import numpy as np
import numpy.typing as npt

# Development shim: allow `python dfthcsos/example_submission/angle_k_reference_circuit.py` without installing.
_REPOSITORY_ROOT = str(Path(__file__).resolve().parents[2])
if _REPOSITORY_ROOT not in sys.path:
    sys.path.insert(0, _REPOSITORY_ROOT)

from dfthcsos.scoreinfra.circuits import (  # noqa: E402
    SELECTION_REGISTER,
    circuit_costs,
    kmb_path,
    kmx_path,
    word_register,
)


def batch_deltas(angle_words: npt.ArrayLike, batch_size: int) -> npt.NDArray[np.int64]:
    """The ``(K, N + R*B, J)`` tables ``delta[k]`` that circuit ``k`` loads.

    Each row of ``angle_words`` is zero padded to ``K * J`` words and split into
    ``K = ceil((N - 1) / J)`` batches; ``delta[k] = batch[k] XOR batch[k - 1]``.
    """
    words = np.asarray(angle_words)
    if words.ndim != 2 or not np.issubdtype(words.dtype, np.integer):
        raise ValueError("angle_words must be a 2-D integer array (N + R*B, N - 1)")
    if np.any(words < 0):
        raise ValueError("angle_words must be non-negative")
    batch_size = index(batch_size)
    if batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    num_vectors, num_angles = words.shape
    num_batches = max(1, ceil(num_angles / batch_size))
    padded = np.zeros((num_vectors, num_batches * batch_size), dtype=np.int64)
    padded[:, :num_angles] = words
    batches = padded.reshape(num_vectors, num_batches, batch_size).transpose(1, 0, 2)
    deltas = batches.copy()
    deltas[1:] ^= batches[:-1]
    return deltas


def build_angle_k_circuit(delta: npt.ArrayLike, brot: int) -> km.Circuit:
    """The XOR oracle of one ``(A, J)`` table ``delta`` as an ordinary QROM.

    The selection register has ``n = ceil(log2(A))`` qubits. Its top bit
    (negated, then restored) controls the two halves of the address range
    directly; every further level of the segment tree computes the AND of its
    parent's control and that level's address bit (negated for the lower half)
    into one of the ``n - 1`` ancillas. A node with one address, or whose rows
    all hold one value (Qualtran's QROM ``_break_early``), XORs its first row
    into the words.
    """
    delta = np.asarray(delta, dtype=np.int64)
    brot = index(brot)
    if not 1 <= brot <= 63:
        raise ValueError("brot must be an integer between 1 and 63")
    if delta.ndim != 2 or delta.shape[0] < 2:
        raise ValueError("delta must have shape (A, J) with A >= 2 addresses")
    if np.any(delta < 0) or np.any(delta >= np.int64(1) << brot):
        raise ValueError(f"words must lie in [0, 2**{brot})")
    num_rows, batch_size = delta.shape
    num_bits = (num_rows - 1).bit_length()
    builder = km.CircuitBuilder()
    selection = builder.create_quantum_register(num_bits, SELECTION_REGISTER)
    words = [builder.create_quantum_register(brot, word_register(j)) for j in range(batch_size)]
    ancillas = builder.alloc_qubits(num_bits - 1) if num_bits > 1 else []
    bits = [selection[i] for i in reversed(range(num_bits))]  # most significant first

    def load(row: int, control: Any) -> None:
        # One CX per set bit of the row's words, most significant bit first.
        for j in range(batch_size):
            for bit in reversed(range(brot)):
                if (int(delta[row, j]) >> bit) & 1:
                    builder.cx(control, words[j][bit])

    def node(control: Any, level: int, lo: int, hi: int) -> None:
        # `control` is ON exactly when the address lies in [lo, hi).
        if lo >= num_rows:
            return
        if hi <= num_rows and (hi - lo == 1 or np.all(delta[lo:hi] == delta[lo, 0])):
            load(lo, control)
            return
        mid = (lo + hi) // 2
        if num_rows <= mid:
            node(control, level + 1, lo, mid)
            return
        bit, ancilla = bits[level], ancillas[level - 1]
        builder.x(bit)
        builder.init_and(control, bit, ancilla)  # ancilla = control AND NOT bit
        builder.x(bit)
        node(ancilla, level + 1, lo, mid)
        builder.cx(control, ancilla)  # ancilla = control AND bit
        node(ancilla, level + 1, mid, hi)
        builder.del_and(control, bit, ancilla)  # uncompute by measurement (HMR + CZ if b)

    half = 1 << (num_bits - 1)
    builder.x(bits[0])  # NOT top bit: ON on the lower half
    node(bits[0], 1, 0, half)
    builder.x(bits[0])  # top bit: ON on the upper half
    node(bits[0], 1, half, 2 * half)
    return builder.finish_circuit()


def build_angle_k_family(
    angle_words: npt.ArrayLike, brot: int, batch_size: int
) -> tuple[km.Circuit, ...]:
    """The ``ceil((N - 1) / J)`` circuits ANGLE_0, ANGLE_1, ... of a word table."""
    return tuple(build_angle_k_circuit(delta, brot) for delta in batch_deltas(angle_words, batch_size))


def write_kmx_family(
    circuits: Sequence[km.Circuit],
    directory: str | Path,
    *,
    format: str = "kmx",
    overwrite: bool = False,
) -> list[Path]:
    """Write ``angle_k_<k>.kmx`` (or ``.kmb``) files; refuse to overwrite unless asked.

    The verifier reads ``angle_k_0``, ``angle_k_1``, ... up to the first
    missing file, so the files of an earlier, longer family count as existing
    and are removed when overwriting.
    """
    if format not in ("kmx", "kmb"):
        raise ValueError(f"format must be 'kmx' or 'kmb', got {format!r}")
    family_path = kmb_path if format == "kmb" else kmx_path
    directory = Path(directory)
    paths = [family_path(directory, k) for k in range(len(circuits))]
    stale = []
    while family_path(directory, len(paths) + len(stale)).is_file():
        stale.append(family_path(directory, len(paths) + len(stale)))
    existing = [path for path in paths + stale if path.exists()]
    if existing and not overwrite:
        raise FileExistsError(f"{existing[0]} exists; pass overwrite=True (--overwrite) to replace it")
    directory.mkdir(parents=True, exist_ok=True)
    for path in stale:
        path.unlink()
    for k, (path, circuit) in enumerate(zip(paths, circuits)):
        if format == "kmb":
            circuit.to_file(path, format="kmb")
        else:
            path.write_text(f"# ANGLE_{k}\n" + str(circuit).rstrip("\n") + "\n", encoding="utf-8")
    return paths


def load_angle_words(path: str | Path) -> npt.NDArray[np.int64]:
    """``angle_words`` from an ``.npz`` (entry ``angle_words``) or an ``.npy``."""
    loaded: Any = np.load(path, allow_pickle=False)
    if isinstance(loaded, np.ndarray):
        words = loaded
    else:
        with loaded as archive:
            if "angle_words" not in archive.files:
                raise KeyError(f"{path} has no angle_words entry")
            words = np.array(archive["angle_words"])
    if words.ndim != 2 or not np.issubdtype(words.dtype, np.integer):
        raise ValueError(f"{path}: angle_words must be a 2-D integer array")
    return words.astype(np.int64)


__all__ = [
    "batch_deltas",
    "build_angle_k_circuit",
    "build_angle_k_family",
    "load_angle_words",
    "write_kmx_family",
]


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="Write the ANGLE_k kickmix circuits for an angle-word table."
    )
    parser.add_argument("angle_words", type=Path, help="submission.npz (an .npz with angle_words) or an .npy")
    parser.add_argument("output_directory", type=Path, help="receives angle_k_0.kmx, angle_k_1.kmx, ...")
    parser.add_argument("--brot", type=int, required=True, help="bits per word (the word register width)")
    parser.add_argument("--batch-size", type=int, default=8, help="words per circuit, J (default 8)")
    parser.add_argument("--format", choices=("kmx", "kmb"), default="kmx", help="circuit file format (default kmx)")
    parser.add_argument("--overwrite", action="store_true", help="replace existing circuit files")
    args = parser.parse_args()
    circuits = build_angle_k_family(load_angle_words(args.angle_words), args.brot, args.batch_size)
    paths = write_kmx_family(circuits, args.output_directory, format=args.format, overwrite=args.overwrite)
    for path, costs in zip(paths, circuit_costs(circuits)):
        print(f"{path}: {costs['num_qubits']} qubits, max_magic {costs['max_magic']}")


if __name__ == "__main__":
    main()

```

### `dfthcsos/scoreinfra/__init__.py`
```python
"""The building blocks of ``dfthcsos.verify``.

``reference`` (the FeMoCo76o113e constants, the FCIDUMP and ``.npz`` readers),
``circuits`` (the register contract and the kickmix simulation), ``dfthc_math``
(the DF-THC metrics) and ``costs_prepare`` (the PREPARE cost model).
"""

```

### `dfthcsos/scoreinfra/circuits.py`
```python
"""Read and simulate Task 3 circuits for ``verify``; defines the register rules.

``verify`` calls this for you. Use it directly only to check your own circuits,
e.g. ``recover_words_from_circuits(load_circuits("run_dir/"), num_vectors=N + R*B,
num_angles=N - 1)`` returns the angle words they load, or raises
``InvalidCircuits`` with the reason.

What the circuits must do
-------------------------
Circuit ``k`` (file ``angle_k_<k>.kmb`` or ``.kmx``, ``k = 0 .. K-1``, applied
in order) is the XOR oracle ``|a>|z> -> |a>|z XOR f_k(a)>``. ``f_k(a)`` is the XOR of
batches ``k - 1`` and ``k`` of the angle words of row ``a`` (batch ``k`` holds
words ``k*J .. k*J + J - 1``, zero padded). Applied in order to ``z = 0`` the
family loads batch 0, 1, ...; applied in reverse it clears ``z`` again.

Register rules (named kickmix registers, little endian)
-------------------------------------------------------
* ``"selection"``: the address ``a < N + R*B``, using exactly
  ``ceil(log2(N + R*B))`` qubits.
* ``"word_0"`` .. ``"word_{J-1}"``: one register per word, each ``brot`` qubits.
  The verifier reads ``brot`` and ``J`` from these registers.
* All other qubits are workspace: they start and end in ``|0>``, and no phase
  may be left behind.
* No ``Z_POW`` (arbitrary-angle phase) instructions. The phase check only
  tells a half turn from no turn, and rotations are not counted as Toffolis,
  so every phase must be a multiple of pi (``Z``, ``CZ``, ``CCZ``, ``NEG``).

Every circuit must use the same ``selection`` and ``word_j`` registers.

Measurement outcomes (``HMR`` and ``R``) come from a simulator seeded with the
caller's ``seed``; ``verify`` uses ``initial_seed(submission_sha256(...), salt)``,
the SHA-256 of the whole submission (circuits, factorization and tree) merged
with the grader's salt. Every address is simulated ``SHOTS_PER_ADDRESS`` times
with independent outcomes. Every sampled shot must load the same words and
end with an unflipped phase. Observed disagreements or uncorrected phases
are rejected; passing does not establish correctness on unsampled branches.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import io
from math import ceil
from operator import index
from pathlib import Path
import re
from typing import Any
import zipfile

import kickmix as km
import numpy as np
import numpy.typing as npt

FORMATS = ("auto", "kmb", "kmx")
SELECTION_REGISTER = "selection"
WORD_REGISTER_PREFIX = "word_"
_WORD_REGISTER_PATTERN = re.compile(rf"{WORD_REGISTER_PREFIX}(\d+)")
_ANGLE_FILE_PATTERN = re.compile(r"angle_k_(\d+)\.(kmb|kmx)")


def word_register(j: int) -> str:
    """Name of the register that holds word ``j`` of a batch."""
    return f"{WORD_REGISTER_PREFIX}{j}"


class InvalidCircuits(ValueError):
    """The circuits break the register contract or load the wrong state."""


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------


def kmb_path(directory: str | Path, k: int) -> Path:
    """File name of circuit ``k`` in a family directory: ``angle_k_<k>.kmb``."""
    return Path(directory) / f"angle_k_{k}.kmb"


def kmx_path(directory: str | Path, k: int) -> Path:
    """File name of circuit ``k`` in a family directory: ``angle_k_<k>.kmx``."""
    return Path(directory) / f"angle_k_{k}.kmx"


def read_circuit(path: str | Path, format: str = "auto") -> km.Circuit:
    """Read one ``.kmb`` or ``.kmx`` circuit file."""
    if format not in FORMATS:
        raise ValueError(f"format must be one of {FORMATS}, got {format!r}")
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"no such circuit file: {path}")
    return km.Circuit.from_file(path, format=format)


def read_kmx(path: str | Path) -> km.Circuit:
    """Parse one ``.kmx`` text file."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"no such .kmx file: {path}")
    return km.Circuit(path.read_text(encoding="utf-8"))


def _scan_angle_files(directory: str | Path) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {"kmb": set(), "kmx": set()}
    dir_path = Path(directory)
    if dir_path.is_dir():
        for entry in dir_path.iterdir():
            if entry.is_file() and (match := _ANGLE_FILE_PATTERN.fullmatch(entry.name)):
                found[match.group(2)].add(entry.name)
    return found


def read_kmx_family(directory: str | Path) -> tuple[km.Circuit, ...]:
    """Read ``angle_k_0.kmx``, ``angle_k_1.kmx``, ... from ``directory``."""
    found = _scan_angle_files(directory)["kmx"]
    circuits = []
    while kmx_path(directory, len(circuits)).is_file():
        circuits.append(read_kmx(kmx_path(directory, len(circuits))))
    if not circuits:
        raise FileNotFoundError(f"no angle_k_0.kmx in {directory}")
    expected = {f"angle_k_{k}.kmx" for k in range(len(circuits))}
    if found != expected:
        raise ValueError(
            f"non-contiguous or extra .kmx files in {directory}: {sorted(found - expected)}"
        )
    return tuple(circuits)


def read_circuit_family(directory: str | Path, format: str = "auto") -> tuple[km.Circuit, ...]:
    """Read ``angle_k_0``, ``angle_k_1``, ... (``.kmb`` or ``.kmx``) from ``directory``.

    With ``format="auto"`` the extension of ``angle_k_0`` decides; a directory
    holding both ``angle_k_0.kmb`` and ``angle_k_0.kmx`` is ambiguous.
    """
    if format not in FORMATS:
        raise ValueError(f"format must be one of {FORMATS}, got {format!r}")
    found = _scan_angle_files(directory)
    if format == "auto":
        has_kmb, has_kmx = kmb_path(directory, 0).is_file(), kmx_path(directory, 0).is_file()
        if has_kmb and has_kmx:
            raise ValueError(
                f"both angle_k_0.kmb and angle_k_0.kmx exist in {directory}; "
                "pass format='kmb' or format='kmx'"
            )
        if found["kmb"] and found["kmx"]:
            raise ValueError(
                f"both .kmb and .kmx angle_k_* files exist in {directory}; "
                "pass format='kmb' or format='kmx'"
            )
        format = "kmb" if has_kmb else "kmx"
    path = kmb_path if format == "kmb" else kmx_path
    circuits = []
    while path(directory, len(circuits)).is_file():
        circuits.append(read_circuit(path(directory, len(circuits)), format=format))
    if not circuits:
        raise FileNotFoundError(f"no angle_k_0.kmb or angle_k_0.kmx in {directory}")
    expected = {f"angle_k_{k}.{format}" for k in range(len(circuits))}
    if found[format] != expected:
        raise ValueError(
            f"non-contiguous or extra .{format} files in {directory}: "
            f"{sorted(found[format] - expected)}"
        )
    return tuple(circuits)


def load_circuits(circuits: Any, format: str = "auto") -> tuple[km.Circuit, ...]:
    """Normalize a circuit family argument to a tuple of ``kickmix.Circuit``.

    Accepts a directory (read with ``read_circuit_family``), a single ``.kmb``
    or ``.kmx`` file, or an ordered sequence whose items are circuit paths or
    ``kickmix.Circuit`` objects.
    """
    if isinstance(circuits, (str, Path)):
        path = Path(circuits)
        if path.is_dir():
            return read_circuit_family(path, format=format)
        return (read_circuit(path, format=format),)
    if isinstance(circuits, km.Circuit):
        return (circuits,)
    loaded = tuple(
        item if isinstance(item, km.Circuit) else read_circuit(item, format=format)
        for item in circuits
    )
    if not loaded:
        raise ValueError("circuits must be nonempty")
    return loaded


# ---------------------------------------------------------------------------
# Submission hash and simulator seed
# ---------------------------------------------------------------------------


# The ``.npz`` entries hashed after the circuits, in this order.
HASHED_NPZ_KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower", "tree_edges")


def npy_bytes(array: npt.ArrayLike) -> bytes:
    """The ``.npy`` serialization of ``array``: the ``<key>.npy`` entry ``numpy.savez`` writes for it."""
    buf = io.BytesIO()
    np.save(buf, np.asarray(array), allow_pickle=False)
    return buf.getvalue()


def _npz_entries(path: str | Path, keys: Sequence[str]) -> dict[str, bytes]:
    """The ``<key>.npy`` entries of the ``.npz`` at ``path`` that exist, each checked to be exactly one array."""
    path = Path(path)
    if path.suffix.lower() != ".npz":
        raise ValueError(f"{path}: factorizations require .npz files, not pickles or other formats")
    entries = {}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError(f"{path} contains duplicate archive entries")
        for key in keys:
            if key in names:  # numpy.load would read this entry instead of <key>.npy
                raise ValueError(f"{path}: entry {key!r} must be named {key + '.npy'!r}")
            if f"{key}.npy" in names:
                data = archive.read(f"{key}.npy")
                stream = io.BytesIO(data)
                np.lib.format.read_array(stream, allow_pickle=False)
                if stream.read(1):  # numpy.load would ignore these bytes
                    raise ValueError(f"{path}: {key}.npy has trailing bytes after its array")
                entries[key] = data
    return entries


def submission_sha256(
    circuits: Sequence[km.Circuit],
    factorization: str | Path | Mapping[str, npt.ArrayLike],
    tree_edges: npt.ArrayLike,
) -> str:
    r"""The SHA-256 hex digest of a whole submission, as computed from its files with::

        { printf '%s\n' angle_k_*.kmb | sort -t_ -k3,3n | xargs cat
          for k in U W H2_I H1_I Hsym_lower tree_edges; do unzip -p submission.npz "$k.npy"; done
        } | sha256sum

    That is, the canonical ``.kmb`` bytes of ``circuits`` in order, then the
    ``.npy`` entries ``HASHED_NPZ_KEYS`` of ``factorization`` (an ``.npz``
    path, or a mapping of arrays serialized with ``numpy.save``), with no
    separators. ``tree_edges`` is used when the ``.npz`` has no
    ``tree_edges.npy``.

    The digest depends only on the circuits' gates and the arrays' bytes,
    dtype, shape and order, not on ``.kmx`` comments or ``.npz`` packaging.
    Each entry must be exactly one array, as ``numpy.load`` reads it; ``.kmb``
    and ``.npy`` headers then fix where every piece ends, so no two different
    submissions hash the same bytes. The verifier's simulator seed is
    ``initial_seed(submission_sha256(...), salt)``.
    """
    circuits = tuple(circuits)
    if not circuits:
        raise ValueError("circuits must be nonempty")
    if isinstance(factorization, Mapping):
        entries = {key: npy_bytes(factorization[key]) for key in HASHED_NPZ_KEYS if key in factorization}
    else:
        entries = _npz_entries(factorization, HASHED_NPZ_KEYS)
    entries.setdefault("tree_edges", npy_bytes(tree_edges))
    digest = hashlib.sha256()
    for circuit in circuits:
        buf = io.BytesIO()
        circuit.to_file(buf, format="kmb")
        digest.update(buf.getvalue())
    for key in HASHED_NPZ_KEYS:
        digest.update(entries[key])
    return digest.hexdigest()


def initial_seed(digest_hex: str, salt: str = "") -> int:
    """The simulator seed for a SHA-256 hex digest, mixed with an optional ``salt``."""
    if not salt:
        return int(digest_hex, 16)
    return int(hashlib.sha256(f"{digest_hex}{salt}".encode("utf-8")).hexdigest(), 16)


# ---------------------------------------------------------------------------
# Register layout
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RegisterLayout:
    """The public registers shared by every circuit of a family."""

    selection: Any
    words: tuple[Any, ...]

    @property
    def brot(self) -> int:
        """Bits per angle word (the width of each ``word_j`` register)."""
        return len(self.words[0])

    @property
    def batch_size(self) -> int:
        """``J``, the number of words loaded by each circuit."""
        return len(self.words)

    @property
    def public_qubits(self) -> frozenset[int]:
        return frozenset(
            q.id for register in (self.selection, *self.words) for q in register
        )


def register_layout(circuits: Sequence[km.Circuit]) -> RegisterLayout:
    """Read and validate the ``selection`` / ``word_j`` registers of a family.

    Raises ``InvalidCircuits`` if a register is missing, the word registers are
    not numbered ``0 .. J-1`` or differ in width, registers overlap, or the
    circuits do not all use the same public registers.
    """
    circuits = tuple(circuits)
    if not circuits:
        raise ValueError("circuits must be nonempty")
    registers = circuits[0].register_data
    if SELECTION_REGISTER not in registers:
        raise InvalidCircuits(f"missing the {SELECTION_REGISTER!r} register")
    indices = sorted(
        int(match.group(1))
        for name in registers
        if (match := _WORD_REGISTER_PATTERN.fullmatch(name))
    )
    if not indices:
        raise InvalidCircuits(
            f"no word registers; expected {word_register(0)!r}, {word_register(1)!r}, ..."
        )
    if indices != list(range(len(indices))):
        raise InvalidCircuits(
            f"word registers must be numbered 0..J-1 without gaps, got {indices}"
        )
    selection = registers[SELECTION_REGISTER]
    words = tuple(registers[word_register(j)] for j in indices)
    if len(selection) == 0 or any(len(word) == 0 for word in words):
        raise InvalidCircuits("public registers must be nonempty")
    widths = {len(word) for word in words}
    if len(widths) != 1:
        raise InvalidCircuits(
            f"every word register must have the same width (brot), got {sorted(widths)}"
        )
    if not all(isinstance(q, km.q) for register in (selection, *words) for q in register):
        raise InvalidCircuits("public registers must hold qubits, not classical bits")
    ids = [q.id for register in (selection, *words) for q in register]
    if len(ids) != len(set(ids)):
        raise InvalidCircuits("the selection and word registers overlap")
    names = (SELECTION_REGISTER, *(word_register(j) for j in indices))
    for k, circuit in enumerate(circuits[1:], start=1):
        other = circuit.register_data
        for name in names:
            if name not in other or other[name] != registers[name]:
                raise InvalidCircuits(
                    f"ANGLE_{k} does not use the same {name!r} register as ANGLE_0"
                )
        extra = {
            name for name in other if _WORD_REGISTER_PATTERN.fullmatch(name)
        } - set(names)
        if extra:
            raise InvalidCircuits(f"ANGLE_{k} declares extra word registers {sorted(extra)}")
    return RegisterLayout(selection=selection, words=words)


# ---------------------------------------------------------------------------
# Costs
# ---------------------------------------------------------------------------


def circuit_costs(circuits: Sequence[km.Circuit]) -> list[dict[str, int]]:
    """Per-circuit ``num_qubits``, ``max_magic`` (static CCX/CCZ bound), reaction depth."""
    return [
        {
            "k": k,
            "num_qubits": int(circuit.num_qubits),
            "max_magic": int(circuit.operation_statistics().num_toffoli_like),
            "reaction_depth": int(circuit.reaction_depth()),
            "num_instructions": len(circuit),
        }
        for k, circuit in enumerate(circuits)
    ]


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

# Shots simulated per address. kickmix follows one classical trajectory per
# shot: every ``HMR`` outcome (and the dephasing of ``R`` on a nonzero qubit)
# is drawn fresh and uniformly at random, and the shot's phase is flipped only
# when the outcome is 1 and the qubit was |1>. For a fixed input and check,
# a failure of probability p is missed by s independent shots with probability
# (1 - p)**s. A single, always-executed missing HMR correction on |1> has
# p = 1/2; rare conditional faults need not. Running forward and reverse does not
# give a universal 2**(-2*s) bound. Observed word disagreements are rejected,
# but agreement alone does not prove that the output is deterministic.
# The shots share one batch
# (kickmix packs 256 shots per machine word): the Fe2S2 family verifies in
# about 80 ms, a 3976-address family in about 14 s.
SHOTS_PER_ADDRESS = 64


def _check_state(
    sim: km.Simulator,
    circuit: km.Circuit,
    layout: RegisterLayout,
    address_bits: np.ndarray,
    label: str,
) -> None:
    if np.any(sim.read_phase_flipped_across_shots()):
        raise InvalidCircuits(f"{label}: uncorrected phase (measurement kickback)")
    if not np.array_equal(sim.read_across_shots(layout.selection), address_bits):
        raise InvalidCircuits(f"{label}: the selection register changed")
    public = layout.public_qubits
    work = [km.q(i) for i in range(circuit.num_qubits) if i not in public]
    if work and np.any(sim.read_across_shots(km.array(work))):
        raise InvalidCircuits(f"{label}: workspace qubits are not returned to |0>")


def _reject_rotations(circuits: Sequence[km.Circuit]) -> None:
    """Raise ``InvalidCircuits`` if a circuit has a ``Z_POW`` instruction.

    kickmix prints ``Z_POW`` and ``Z_POW_IF`` as ``Z_POW q<i> <half turns>``
    (``... if b<j>`` for the conditioned form); ``Circuit`` has no rotation
    count, so the circuit text is scanned.
    """
    for k, circuit in enumerate(circuits):
        if any(line.startswith("Z_POW") for line in str(circuit).splitlines()):
            raise InvalidCircuits(
                f"ANGLE_{k}: Z_POW rotations are not allowed (phases must be multiples of pi)"
            )


def recover_words_from_circuits(
    circuits: Sequence[km.Circuit],
    *,
    num_vectors: int,
    num_angles: int,
    shots_per_address: int = SHOTS_PER_ADDRESS,
    seed: int,
) -> tuple[npt.NDArray[np.int64], RegisterLayout, float]:
    """Simulate a family on every address; return the words, layout and Toffoli count.

    ``seed`` (a non-negative integer) seeds the simulator's ``HMR`` and ``R``
    outcomes; ``verify`` passes ``initial_seed(submission_sha256(...), salt)``.
    The Toffoli count is the mean number of Toffoli-like gates (``CCX``, ``CCZ``,
    ``CSWAP``; a conditioned gate counts only on the shots whose bit is set)
    executed per shot over the forward and reverse pass together.
    Circuits with ``Z_POW`` instructions are rejected before simulating.
    ``brot`` and ``J`` are read from the word registers (``register_layout``).
    Every address ``a`` is simulated on ``shots_per_address`` shots with
    independent measurement outcomes (shot ``a + r * num_vectors`` has
    selection ``a``; see ``SHOTS_PER_ADDRESS``), and the word registers start
    at zero on every shot. After circuit ``k`` they must hold batch ``k`` of
    the words of row ``a``, the same on every shot of ``a``; the batches are
    concatenated and the zero padding beyond ``num_angles`` is checked and
    dropped. The circuits are then applied in reverse order, which must clear
    the word registers. After every circuit the selection must be unchanged,
    the workspace clean and the phase unflipped on every shot. Raises
    ``InvalidCircuits`` on any violation.
    """
    circuits = tuple(circuits)
    _reject_rotations(circuits)
    layout = register_layout(circuits)
    brot, batch_size = layout.brot, layout.batch_size
    expected = ceil(num_angles / batch_size)
    if len(circuits) != expected:
        raise InvalidCircuits(
            f"{num_angles} angles in batches of J={batch_size} need {expected} "
            f"circuits, got {len(circuits)}"
        )
    # Extra address bits would be uncharged workspace in the cost model.
    selection_bits = (index(num_vectors) - 1).bit_length()
    if len(layout.selection) != selection_bits:
        raise InvalidCircuits(
            f"the selection register must have exactly {selection_bits} qubits "
            f"for {num_vectors} vectors, got {len(layout.selection)}"
        )
    try:
        repeats = index(shots_per_address)
    except TypeError as exc:
        raise ValueError("shots_per_address must be a positive integer") from exc
    if repeats < 1:
        raise ValueError("shots_per_address must be a positive integer")

    try:
        base_seed = index(seed)
    except TypeError as exc:
        raise ValueError("seed must be a non-negative integer") from exc
    if base_seed < 0:
        raise ValueError(f"seed must be non-negative, got {base_seed}")
    sim_seed = int.from_bytes(
        np.random.SeedSequence(base_seed, pool_size=8).generate_state(4, dtype=np.uint64),
        "little",
    )

    sim = km.Simulator(batch_size=num_vectors * repeats, debug_print=False, seed=sim_seed, counting_operations=True)
    sim.use_same_registers_as(circuits[0])
    addresses = np.tile(np.arange(num_vectors, dtype=np.int64), repeats)
    address_bits = (
        (addresses[None, :] >> np.arange(len(layout.selection))[:, None]) & 1
    ).astype(bool)
    sim.write_across_shots(layout.selection, address_bits)
    place_values = np.int64(1) << np.arange(brot, dtype=np.int64)

    def read_words(label: str) -> np.ndarray:
        # (num_vectors, J) integers from the J little-endian word registers.
        # The repeated shots of an address must agree: a word that depends on
        # a measurement outcome is random rather than a function of the address.
        table = np.stack(
            [
                place_values @ sim.read_across_shots(word).astype(np.int64)
                for word in layout.words
            ],
            axis=1,
        ).reshape(repeats, num_vectors, batch_size)
        if np.any(table != table[0]):
            raise InvalidCircuits(
                f"{label}: repeated shots of the same address loaded different words"
            )
        return table[0]

    def reset_between_circuits(batch: np.ndarray | None) -> None:
        sim.clear_for_shot()
        sim.write_across_shots(layout.selection, address_bits)
        if batch is not None:
            tiled = np.tile(batch, (repeats, 1))
            for j, word in enumerate(layout.words):
                bits = (
                    (tiled[:, j][None, :] >> np.arange(brot, dtype=np.int64)[:, None]) & 1
                ).astype(bool)
                sim.write_across_shots(word, bits)

    batches = []
    for k, circuit in enumerate(circuits):
        sim.do(circuit)
        _check_state(sim, circuit, layout, address_bits, f"ANGLE_{k}")
        batch = read_words(f"ANGLE_{k}")
        batches.append(batch)
        reset_between_circuits(batch)
    words = np.concatenate(batches, axis=1)
    if np.any(words[:, num_angles:]):
        raise InvalidCircuits("padding words beyond N - 1 are not zero")

    for k in reversed(range(len(circuits))):
        sim.do(circuits[k])
        _check_state(sim, circuits[k], layout, address_bits, f"reverse ANGLE_{k}")
        actual = read_words(f"reverse ANGLE_{k}")
        if k > 0:
            if not np.array_equal(actual, batches[k - 1]):
                raise InvalidCircuits(
                    f"reverse ANGLE_{k} did not restore the ANGLE_{k - 1} word registers"
                )
            reset_between_circuits(batches[k - 1])
        elif np.any(actual):
            raise InvalidCircuits("the reverse traversal did not clear the word registers")
    toffoli = sim.operation_statistics().num_toffoli_like / (num_vectors * repeats)
    return words[:, :num_angles], layout, toffoli


__all__ = [
    "FORMATS",
    "HASHED_NPZ_KEYS",
    "InvalidCircuits",
    "RegisterLayout",
    "SELECTION_REGISTER",
    "SHOTS_PER_ADDRESS",
    "WORD_REGISTER_PREFIX",
    "circuit_costs",
    "initial_seed",
    "kmb_path",
    "kmx_path",
    "load_circuits",
    "npy_bytes",
    "read_circuit",
    "read_circuit_family",
    "read_kmx",
    "read_kmx_family",
    "recover_words_from_circuits",
    "register_layout",
    "submission_sha256",
    "word_register",
]

```

### `dfthcsos/scoreinfra/costs_prepare.py`
```python
"""State-preparation and Givens-rotation cost model used by the score (Toffoli and qubit counts).

A subset of ``SpinFreeData_V1`` from ``dfthc/spin_free_block_encoding_costs.py``,
copied so that the verifier does not import ``dfthc``. Only the methods the
score uses are kept: ``outer_state_prep``, ``inner_state_prep``,
``givens_rotations`` and their ``*_qubit_cost`` counterparts
(``dfthcsos.verify.heuristic_costs``). Their arithmetic is identical to this
repository's copy of ``dfthc`` (this module raises ``ValueError`` where
``dfthc`` asserts). Changing it changes the score.

Both differ from the original model, still unchanged in the dfthc-sos
repository, in three places:

* ``inner_state_prep`` decrements ``k2_opt`` by ``1`` per step (``k2_opt -= 1``)
  when ``B < 2**k2_opt``, instead of the original's cumulative ``k2_opt -= ii``.
* ``inner_state_prep`` allows a QROAM block of exactly ``B``
  (``B >= 2**k2_opt``), both when lowering ``k2_opt`` and in the final check.
  The original requires ``B > 2**k2_opt``, so it fails when they are equal at
  the start (e.g. B = 64 at beta = 16) and otherwise skips that block size,
  overpricing power-of-two B such as 16 and 32.
* ``inner_state_prep_qubit_cost`` uses the same inner-QROAM word width
  ``b2 = ceil(log2 B) + chi + 1`` as ``inner_state_prep``. The original drops
  the ``+ 1`` there, so it priced qubits for a narrower word than Toffolis.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


def QR(L: int, M1: int) -> tuple[int, int]:
    """Optimal ``k`` and minimal cost of a QROM over ``L`` values of size ``M1``."""
    k = 0.5 * np.log2(L / M1)
    if k < 0:
        k = 0
    value = lambda k: L / np.power(2.0, k) + M1 * (np.power(2.0, k) - 1)  # noqa: E731
    k_int = [np.floor(k), np.ceil(k)]  # restrict optimal k to integers
    k_opt = k_int[np.argmin(value(k_int))]  # obtain optimal k
    val_opt = np.ceil(value(k_opt))  # obtain ceiling of optimal value given k
    if not (k_opt.is_integer() and val_opt.is_integer()):
        raise ValueError(f"QR({L}, {M1}) did not produce integer k and cost")
    return int(k_opt), int(val_opt)


def QI(L: int) -> tuple[int, int]:
    """Optimal ``k`` and minimal cost of an inverse QROM over ``L`` values."""
    k = 0.5 * np.log2(L)
    if k < 0:
        k = 0
    value = lambda k: L / np.power(2.0, k) + np.power(2.0, k) - 1  # noqa: E731
    k_int = [np.floor(k), np.ceil(k)]  # restrict optimal k to integers
    k_opt = k_int[np.argmin(value(k_int))]  # obtain optimal k
    val_opt = np.ceil(value(k_opt))  # obtain ceiling of optimal value given k
    if not (k_opt.is_integer() and val_opt.is_integer()):
        raise ValueError(f"QI({L}) did not produce integer k and cost")
    return int(k_opt), int(val_opt)


@dataclass(frozen=True)
class SpinFreeData_V1:  # noqa: N801 (name kept from the cost-model source)
    """Outer and inner state-preparation costs of the spin-free block encoding.

    Args:
        R: rank (number of ``rho``).
        B: number of basis vectors per ``rho``.
        C: ensemble rank (number of ``c``).
        N: number of spatial orbitals.
        chi: bits of precision of the keep values.
        beta: bits of precision of the rotations (``brot``).
        optimize_qubits: trade a few Toffolis for fewer temporary qubits.
    """

    R: int
    B: int
    C: int
    N: int
    chi: int
    beta: int
    optimize_qubits: bool = True

    def find_qroam_size_to_minimize_global_temp_ancilla(self, b2: int) -> int:
        """QROAM size for the inner preparation whose temporary qubits fit in
        the rotations' persistent ancilla, so they cost nothing extra."""
        k2_opt = QR(self.R * self.C * self.B, b2)[0]
        if self.optimize_qubits:
            for j in range(k2_opt + 1):  # start from zero in case k2_opt is already optimal
                k2_opt_new = k2_opt - j
                if math.ceil(math.log2(self.R * self.C * math.ceil(self.B / 2**k2_opt_new))) + ((2**k2_opt_new) - 1) * b2 < self.beta * (self.N - 1):
                    k2_opt = k2_opt_new
                    break
            else:
                raise ValueError(
                    "Could not find k2_opt that lowers temp inner-qroam costs below "
                    "rotation persistent ancilla"
                )
        return k2_opt

    # Toffoli costs.

    def outer_state_prep(self) -> int:
        """Toffolis of the state preparation over the linear combination of T_2."""
        X_o = self.N + self.R * self.C
        uniform = 4 * math.ceil(math.log2(X_o))
        uniform_dag = uniform
        b_k1 = self.chi
        b1 = math.ceil(math.log2(X_o)) + b_k1
        # The additional b_k1 is for the inequality test and ceil(log2(X_o)) for swaps.
        alias_sampling = QR(X_o, b1)[1] + b1
        alias_sampling_dag = QI(X_o)[1] + b1 + 1
        return uniform + uniform_dag + alias_sampling + alias_sampling_dag

    def inner_state_prep(self) -> int:
        """Toffolis of the inner state preparation."""
        b_k2 = self.chi
        b2 = math.ceil(math.log2(self.B)) + b_k2 + 1
        k2_opt = QR(self.R * self.C * self.B, b2)[0]

        if self.optimize_qubits:
            k2_opt = self.find_qroam_size_to_minimize_global_temp_ancilla(b2)

        if self.B < 2**k2_opt:
            for ii in range(k2_opt):
                k2_opt -= 1
                if self.B >= 2**k2_opt:
                    break
        if not self.B >= 2**k2_opt:
            raise ValueError(f"inner_state_prep needs B >= 2**k2_opt, got B={self.B}, k2_opt={k2_opt}")
        RC = self.R * self.C
        for_qroam = RC * math.ceil((self.B + 1) / (2**k2_opt)) + (2**k2_opt) * b2

        # QR gives ceil(RC / 2^k) + (2^k - 1) (B + 1), so B is added below.
        k4_opt, QI_cost = QR(self.R * self.C, self.B + 1)
        for_qroam_dag = QI_cost + (self.B + 1) + self.N + b2
        uniform_b = 4 * math.ceil(math.log2(self.B + 1))
        uniform_b_dag = uniform_b
        return for_qroam + for_qroam_dag + uniform_b + uniform_b_dag

    def givens_rotations(self) -> int:
        """Toffolis of the ``N - 1`` Givens rotations across the forward and reverse passes.

        Each Givens rotation uses a ``beta``-bit controlled adder into the
        phase-gradient register, costing ``2 * beta - 1`` Toffolis per pass.
        """
        return 2 * (self.N - 1) * (2 * self.beta - 1)

    # Qubit costs.

    def outer_state_prep_qubit_cost(self) -> dict[str, int]:
        X_o = self.N + self.R * self.C
        b_k1 = self.chi
        b1 = math.ceil(math.log2(X_o)) + b_k1
        uniform_persistent = math.ceil(math.log2(X_o)) + 2
        uniform_temp = max(0, math.ceil(math.log2(X_o)) - 2)
        persistent_qrom_out_superposition_reg = b1 + b_k1
        k = QR(X_o, b1)[0]
        qrom_temp = math.ceil(math.log2(X_o / 2**k)) + 2**k * b1
        return {
            "persistent": persistent_qrom_out_superposition_reg + uniform_persistent,
            "temporary": qrom_temp + uniform_temp,
            "qrom_temp": qrom_temp,
            "qrom_persistent": persistent_qrom_out_superposition_reg,
            "uniform_temp": uniform_temp,
            "uniform_persistent": uniform_persistent,
        }

    def inner_state_prep_qubit_cost(self) -> dict[str, int]:
        b_k2 = self.chi
        b2 = math.ceil(math.log2(self.B)) + b_k2 + 1
        k2_opt = QR(self.R * self.C * self.B, b2)[0]

        if self.optimize_qubits:
            k2_opt = self.find_qroam_size_to_minimize_global_temp_ancilla(b2)

        RC = self.R * self.C
        persistent_uniform = math.ceil(math.log2(self.B + 1)) + 2
        temporary_uniform = max(0, math.ceil(math.log2(self.B + 1)) - 2)
        persistent_for_qroam = b2 + b_k2 + math.ceil(math.log2(self.R)) + 2
        temporary_for_qroam = math.ceil(math.log2(RC * math.ceil((self.B + 1) / 2**k2_opt))) + ((2**k2_opt) - 1) * b2

        return {
            "persistent": persistent_for_qroam + persistent_uniform,
            "temporary": temporary_uniform + temporary_for_qroam,
            "uniform_persistant": persistent_uniform,
            "uniform_temporary": temporary_uniform,
            "persistent_for_qroam": persistent_for_qroam,
            "temporary_for_qroam": temporary_for_qroam,
        }


__all__ = ["QI", "QR", "SpinFreeData_V1"]

```

### `dfthcsos/scoreinfra/dfthc_math.py`
```python
"""DFTHC verifier metrics in plain numpy: error_1, error_2, Lambda, E_SOS, lambda_eff.

Copied from ``dfthc/verify_dfthc.py`` and the parts of ``dfthc/verify_angle_k.py``
and ``dfthc/df_thc_sga.py`` they use, so that the verifier does not import
``dfthc`` (and through it JAX, Optax, Qualtran or OpenFermion). Function names
and signatures are kept; the three JAX kernels are rewritten in numpy:

* ``reconstruct_x``: ``df_thc_sga.Compute_H2_sqrt`` (float64 here; the
  original is float64 only while ``jax_enable_x64`` is on).
* ``lambda_h2``: ``df_thc_sga.Compute_df_thc_sga_lambda_H2``.
* ``symmetric_from_lower``: ``df_thc_sga.H1_from_lower``. It rounds to float32
  like the original; the score depends on that rounding, so keep it.

Parameters follow Qaggle Eq. (36)::

    w_b_rho_c[rho, b, c] : lowercase weights, shape (R, B, C)
    W_rho_c[rho, c]      : identity offsets, shape (R, C)
    S[p, q]              : symmetric particle-number shift, shape (N, N)
    beta_1               : scalar particle-number shift

``ref`` holds the original FCIDUMP inputs (``dfthcsos.scoreinfra.reference.load_reference``)::

    ref = {"oei": oei, "tei": tei, "electrons": num_electrons, "ecore": ecore, ...}

``oei`` has shape (N, N); ``tei`` has shape (N, N, N, N) in chemist order,
``tei[p, q, r, s] = (pq|rs)``. The one-body coefficient of ``E_pq`` is built
here::

    H1_THC[p, q] = oei[p, q] - 0.5 * sum_r tei[p, r, r, q].

The vector table has shape (N + R*B, N): N one-body rows, then the R*B
two-body rows in (rho, b) order. Each row is normalized independently. The
integer table has shape (N + R*B, N - 1): raw angle words, ``theta / pi`` with
one integer bit and ``brot - 1`` fractional bits.

Both entry points return error_1, error_2, Lambda, E_SOS, E_gap, lambda_eff
and gap_in_domain. Outside ``0 < E_gap < 2 * Lambda`` the errors are kept
but ``lambda_eff`` is NaN.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal, localcontext
import math
from operator import index
from typing import Any

import numpy as np
import numpy.typing as npt
from scipy.optimize import linear_sum_assignment

FloatArray = npt.NDArray[np.float64]


# ---------------------------------------------------------------------------
# Kernels (numpy versions of dfthc.df_thc_sga)
# ---------------------------------------------------------------------------


def symmetric_from_lower(lower: npt.ArrayLike, num_orbitals: int) -> npt.NDArray[np.float32]:
    """Symmetric ``(N, N)`` matrix from its row-major packed lower triangle.

    Same as ``df_thc_sga.H1_from_lower``, including its float32 rounding.
    """
    n = int(num_orbitals)
    lower = np.asarray(lower)
    if lower.shape != (n * (n + 1) // 2,):
        raise ValueError(f"packed lower triangle must have shape ({n * (n + 1) // 2},)")
    matrix = np.zeros((n, n), dtype=np.float32)
    rows, cols = np.tril_indices(n)
    matrix[rows, cols] = lower.astype(np.float32)
    return matrix + matrix.T - np.diag(np.diag(matrix))


def reconstruct_x(u_b_rho: npt.ArrayLike, w_b_rho_c: npt.ArrayLike) -> FloatArray:
    """``X^(rho c) = sum_b w_b^(rho c) u_b^(rho) u_b^(rho)^T``, shape (R, C, N, N).

    The ``u_b^(rho)`` rows are normalized first, as in
    ``df_thc_sga.Compute_H2_sqrt``.
    """
    u = np.asarray(u_b_rho, dtype=np.float64)
    w = np.asarray(w_b_rho_c, dtype=np.float64)
    u = u / np.linalg.norm(u, ord=2, axis=2)[:, :, None]
    return np.einsum("tjp,tjq,tjl->tlpq", u, u, w, optimize=True)


def lambda_h2(w_b_rho_c: npt.ArrayLike, W_rho_c: npt.ArrayLike) -> float:
    """Two-body LCU one-norm ``1/4 sum_(rho c) (|w_B| + sum_b |w_b|)**2``.

    ``w_B^(rho c) = W^(rho c) + sum_b w_b^(rho c)``
    (``df_thc_sga.Compute_df_thc_sga_lambda_H2``).
    """
    w = np.asarray(w_b_rho_c, dtype=np.float64)
    w_B = np.asarray(W_rho_c, dtype=np.float64) + np.sum(w, axis=1)
    return float(0.25 * np.sum(np.square(np.linalg.norm(w, ord=1, axis=1) + np.abs(w_B))))


# ---------------------------------------------------------------------------
# Vectors, X and h1_prime (from dfthc.verify_angle_k)
# ---------------------------------------------------------------------------


def reconstruct_u_vectors(
    theta_over_pi: npt.ArrayLike,
    tree_edges: npt.ArrayLike,
) -> FloatArray:
    """Apply the ordered Givens-tree rotations to e_0 for every vector."""
    angles = np.asarray(theta_over_pi, dtype=np.float64)
    edges = np.asarray(tree_edges, dtype=np.int64)
    num_vectors, num_angles = angles.shape
    if edges.shape != (num_angles, 2):
        raise ValueError("tree_edges must have shape (N - 1, 2)")

    vectors = np.zeros((num_vectors, num_angles + 1), dtype=np.float64)
    vectors[:, 0] = 1.0
    for angle_index, (parent, child) in enumerate(edges):
        parent_value = vectors[:, parent].copy()
        child_value = vectors[:, child].copy()
        theta = np.pi * angles[:, angle_index]
        cosine = np.cos(theta)
        sine = np.sin(theta)
        vectors[:, parent] = cosine * parent_value - sine * child_value
        vectors[:, child] = sine * parent_value + cosine * child_value
    return vectors


def split_u_vectors(
    u_all: npt.ArrayLike,
    w_b_rho_c: npt.ArrayLike,
) -> tuple[FloatArray, FloatArray]:
    """Split the N one-body rows from the following R*B two-body rows."""
    vectors = np.asarray(u_all, dtype=np.float64)
    w_b_rho_c = np.asarray(w_b_rho_c, dtype=np.float64)
    num_vectors, num_orbitals = vectors.shape
    rank_r, bases_b, _ = w_b_rho_c.shape
    expected_num_vectors = num_orbitals + rank_r * bases_b
    if num_vectors != expected_num_vectors:
        raise ValueError(
            f"expected A=N+R*B={expected_num_vectors} vectors, got A={num_vectors}"
        )
    return (
        vectors[:num_orbitals],
        vectors[num_orbitals:].reshape(rank_r, bases_b, num_orbitals),
    )


def build_h1_prime(
    h1_thc: npt.ArrayLike,
    S: npt.ArrayLike,
    beta_1: float,
    num_electrons: int,
    W_rho_c: npt.ArrayLike,
    X_rho_c: npt.ArrayLike,
) -> FloatArray:
    """``h1_prime = H1_THC - (eta/2) S + beta_1 I - sum_(rho c) W X`` (Eq. (38))."""
    h1_thc = np.asarray(h1_thc, dtype=np.float64)
    return (
        h1_thc
        - 0.5 * num_electrons * np.asarray(S, dtype=np.float64)
        + beta_1 * np.eye(h1_thc.shape[0])
        - np.einsum("rc,rcpq->pq", W_rho_c, X_rho_c, optimize=True)
    )


def reconstruct_h1_thc(
    qrom_h1_prime_eigenvectors: npt.ArrayLike,
    h1_thc: npt.ArrayLike,
    S: npt.ArrayLike,
    beta_1: float,
    num_electrons: int,
    W_rho_c: npt.ArrayLike,
    X_rho_c: npt.ArrayLike,
) -> FloatArray:
    """H1_THC rebuilt from the submitted one-body rows and the exact eigenvalues.

    The rows may be permuted or sign-flipped: each is paired with an exact
    eigenvector of ``h1_prime`` by a one-to-one assignment on ``|overlap|``
    and gets that eigenvector's eigenvalue.
    """
    qrom_eigenvectors = np.asarray(qrom_h1_prime_eigenvectors, dtype=np.float64)
    ideal_h1_prime = build_h1_prime(h1_thc, S, beta_1, num_electrons, W_rho_c, X_rho_c)
    ideal_eigenvalues, ideal_eigenvector_columns = np.linalg.eigh(ideal_h1_prime)

    overlaps = np.abs(qrom_eigenvectors @ ideal_eigenvector_columns)
    qrom_indices, ideal_indices = linear_sum_assignment(-overlaps)
    matched_eigenvalues = np.empty_like(ideal_eigenvalues)
    matched_eigenvalues[qrom_indices] = ideal_eigenvalues[ideal_indices]

    h1_prime_qrom = np.einsum(
        "j,jp,jq->pq",
        matched_eigenvalues,
        qrom_eigenvectors,
        qrom_eigenvectors,
        optimize=True,
    )

    # Invert h1_prime = H1_THC - eta*S/2 + beta_1*I - sum_(rho,c) W*X.
    return (
        h1_prime_qrom
        + 0.5 * num_electrons * np.asarray(S, dtype=np.float64)
        - beta_1 * np.eye(ideal_h1_prime.shape[0])
        + np.einsum("rc,rcpq->pq", W_rho_c, X_rho_c, optimize=True)
    )


def h1_thc_reconstruction_error(
    qrom_h1_prime_eigenvectors: npt.ArrayLike,
    h1_thc: npt.ArrayLike,
    S: npt.ArrayLike,
    beta_1: float,
    num_electrons: int,
    W_rho_c: npt.ArrayLike,
    X_rho_c: npt.ArrayLike,
) -> float:
    """``error_1 = ||H1_THC(submitted) - H1_THC||_F``."""
    reconstructed = reconstruct_h1_thc(
        qrom_h1_prime_eigenvectors, h1_thc, S, beta_1, num_electrons, W_rho_c, X_rho_c
    )
    return float(np.linalg.norm(reconstructed - np.asarray(h1_thc)))


def reconstruct_h2(X_rho_c: npt.ArrayLike) -> FloatArray:
    """The Gram tensor ``sum_(rho c) X (x) X``, before the S shift is undone."""
    factors = np.asarray(X_rho_c, dtype=np.float64)
    return np.einsum("rcpq,rcst->pqst", factors, factors, optimize=True)


# ---------------------------------------------------------------------------
# Evaluation (from dfthc.verify_dfthc)
# ---------------------------------------------------------------------------


def _exact_lambda_eff(
    eigenvalues: np.ndarray,
    w_b_rho_c: np.ndarray,
    W_rho_c: np.ndarray,
    beta_1: float,
    ecore: float,
    electrons: int,
    energy_upper: float,
) -> float | None:
    """High-precision ``Decimal`` check for ``lambda_eff`` to detect cancellation."""
    dec = Decimal.from_float
    rank_r, _, copies_c = w_b_rho_c.shape
    with localcontext() as ctx:
        ctx.prec = 100
        lam_h1 = sum((abs(dec(float(ev))) for ev in eigenvalues), Decimal(0))
        tr_h1 = sum((dec(float(ev)) for ev in eigenvalues), Decimal(0))
        lam_h2 = Decimal("0.25") * sum(
            (
                (
                    sum((abs(dec(float(x))) for x in w_b_rho_c[r, :, c]), Decimal(0))
                    + abs(
                        dec(float(W_rho_c[r, c]))
                        + sum((dec(float(x)) for x in w_b_rho_c[r, :, c]), Decimal(0))
                    )
                )
                ** 2
                for r in range(rank_r)
                for c in range(copies_c)
            ),
            Decimal(0),
        )
        Lambda_d = lam_h1 + lam_h2
        w2_sum = sum((dec(float(x)) ** 2 for x in W_rho_c.ravel()), Decimal(0))
        e_sos = (
            dec(float(ecore))
            - Decimal(int(electrons)) * dec(float(beta_1))
            - (lam_h1 - tr_h1)
            - Decimal("0.5") * w2_sum
        )
        e_gap = dec(float(energy_upper)) - e_sos
        rad = e_gap * (Decimal(2) * Lambda_d - e_gap)
        if e_gap <= 0 or rad <= 0:
            return None
        return float(rad.sqrt())


def evaluate_dfthc_vectors(
    u_all: npt.ArrayLike,
    w_b_rho_c: npt.ArrayLike,
    W_rho_c: npt.ArrayLike,
    S: npt.ArrayLike,
    beta_1: float,
    ref: Mapping[str, Any],
    *,
    energy_upper: float,
) -> dict[str, float | bool]:
    """Evaluate all N+RB submitted vector rows, without angle quantization.

    Eigenvalues are derived from the target h1_prime and matched internally
    to the submitted one-body rows.
    """
    vectors = np.asarray(u_all, dtype=np.float64)
    w_b_rho_c = np.asarray(w_b_rho_c, dtype=np.float64)
    W_rho_c = np.asarray(W_rho_c, dtype=np.float64)
    S = np.asarray(S, dtype=np.float64)
    oei = np.asarray(ref["oei"], dtype=np.float64)
    tei = np.asarray(ref["tei"], dtype=np.float64)
    if oei.ndim != 2 or oei.shape[0] != oei.shape[1]:
        raise ValueError("ref['oei'] must have shape (N, N)")
    num_orbitals = oei.shape[0]
    if tei.shape != (num_orbitals,) * 4:
        raise ValueError("ref['tei'] must have shape (N, N, N, N) in chemist order")
    if w_b_rho_c.ndim != 3 or min(w_b_rho_c.shape) < 1:
        raise ValueError("w_b_rho_c must have shape (R, B, C) with positive sizes")
    rank_r, bases_b, copies_c = w_b_rho_c.shape
    if vectors.shape != (num_orbitals + rank_r * bases_b, num_orbitals):
        raise ValueError("u_all must have shape (N + R*B, N)")
    if W_rho_c.shape != (rank_r, copies_c):
        raise ValueError("W_rho_c must have shape (R, C)")
    if S.shape != (num_orbitals, num_orbitals) or not np.allclose(S, S.T):
        raise ValueError("S must be a symmetric (N, N) matrix")
    if not all(np.all(np.isfinite(a)) for a in (vectors, w_b_rho_c, W_rho_c, S)):
        raise ValueError("vectors, w, W, and S must contain finite values")
    if not np.isfinite(beta_1) or not np.isfinite(energy_upper):
        raise ValueError("beta_1 and energy_upper must be finite scalars")
    row_norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if np.any(row_norms == 0.0) or not np.all(np.isfinite(row_norms)):
        raise ValueError("submitted vector rows must have finite, nonzero norms")
    one_body_vectors, u_b_rho = split_u_vectors(vectors / row_norms, w_b_rho_c)

    X_rho_c = reconstruct_x(u_b_rho, w_b_rho_c)
    # Symmetrize from the lower triangle, and use this same X in the target and
    # both error checks.
    X_rho_c = np.tril(X_rho_c) + np.swapaxes(np.tril(X_rho_c, k=-1), -1, -2)
    # Converting the raw FCIDUMP Hamiltonian to E_pq E_rs contributes this
    # one-body contraction of the original, unshifted chemist ERIs.
    h1_thc = oei - 0.5 * np.einsum("prrq->pq", tei)
    h1_prime = build_h1_prime(h1_thc, S, beta_1, ref["electrons"], W_rho_c, X_rho_c)
    eigenvalues = np.linalg.eigvalsh(h1_prime)
    error_1 = h1_thc_reconstruction_error(
        one_body_vectors, h1_thc, S, beta_1, ref["electrons"], W_rho_c, X_rho_c
    )
    # error_2 = ||sum_rc X_rc tensor X_rc - (S tensor I + I tensor S)/2 - tei||_F.
    # Subtract the identity terms on their diagonal pairs without allocating
    # additional N^4 symmetry-shift tensors or modifying the input integrals.
    h2_delta = reconstruct_h2(X_rho_c)
    h2_delta -= tei
    diagonal = np.arange(num_orbitals)
    h2_delta[:, :, diagonal, diagonal] -= 0.5 * S[:, :, None]
    h2_delta[diagonal, diagonal, :, :] -= 0.5 * S[None, :, :]
    error_2 = float(np.linalg.norm(h2_delta.ravel()))

    # Qaggle Eq. (42): retain the signed generator weights even when the
    # submitted one-body rows are not orthogonal after finite-bit encoding.
    lambda_h1 = float(np.sum(np.abs(eigenvalues)))
    Lambda = lambda_h1 + lambda_h2(w_b_rho_c, W_rho_c)

    # Eq. (43): every submitted vector has unit norm, so Tr(h1_prime_decoded)
    # equals sum_j lambda_j even if the vectors are not mutually orthogonal.
    E_SOS = float(
        ref["ecore"]
        - ref["electrons"] * beta_1
        - (lambda_h1 - np.sum(eigenvalues))
        - 0.5 * np.sum(W_rho_c**2)
    )
    E_gap = float(energy_upper - E_SOS)
    gap_in_domain = 0.0 < E_gap <= 2.0 * Lambda
    lambda_eff = (
        float(np.sqrt(E_gap * (2.0 * Lambda - E_gap)))
        if gap_in_domain else float("nan")
    )
    if gap_in_domain:
        exact_lambda_eff = _exact_lambda_eff(
            eigenvalues, w_b_rho_c, W_rho_c, beta_1, ref["ecore"], ref["electrons"], energy_upper
        )
        if exact_lambda_eff is None or not math.isclose(
            lambda_eff, exact_lambda_eff, rel_tol=1e-6
        ):
            gap_in_domain = False
            lambda_eff = float("nan")
    return {
        "error_1": error_1,
        "error_2": error_2,
        "Lambda": Lambda,
        "E_SOS": E_SOS,
        "E_gap": E_gap,
        "lambda_eff": lambda_eff,
        "gap_in_domain": gap_in_domain,
    }


def evaluate_dfthc_angle_words(
    angle_words: npt.ArrayLike,
    w_b_rho_c: npt.ArrayLike,
    W_rho_c: npt.ArrayLike,
    S: npt.ArrayLike,
    beta_1: float,
    ref: Mapping[str, Any],
    *,
    brot: int,
    tree_edges: npt.ArrayLike,
    energy_upper: float,
) -> dict[str, float | bool]:
    """Decode recovered integer words on ``tree_edges`` and evaluate the vectors.

    ``angle_words`` has N+RB rows and N-1 columns; simulation and rounding
    happen before this call.
    """
    words = np.asarray(angle_words)
    oei = np.asarray(ref["oei"])
    if oei.ndim != 2 or oei.shape[0] != oei.shape[1]:
        raise ValueError("ref['oei'] must have shape (N, N)")
    num_orbitals = oei.shape[0]
    try:
        brot = index(brot)
    except TypeError as exc:
        raise ValueError("brot must be an integer between 1 and 63") from exc
    if not 1 <= brot <= 63:
        raise ValueError("brot must be an integer between 1 and 63")
    if words.ndim != 2 or words.shape[1] != num_orbitals - 1:
        raise ValueError("angle_words must have shape (N + R*B, N - 1)")
    if not np.issubdtype(words.dtype, np.integer):
        raise ValueError("angle_words must contain integers")
    if np.any(words < 0) or np.any(words >= 1 << brot):
        raise ValueError("angle_words must lie in [0, 2**brot)")
    edges = np.asarray(tree_edges)
    if edges.shape != (num_orbitals - 1, 2) or not np.issubdtype(edges.dtype, np.integer):
        raise ValueError("tree_edges must contain N-1 ordered integer vertex pairs")
    if np.any(edges < 0) or np.any(edges >= num_orbitals):
        raise ValueError("tree_edges vertices must lie in [0, N)")
    visited = {0}
    for parent, child in edges:
        if parent not in visited or child in visited:
            raise ValueError("tree_edges must form a tree rooted at 0 in parent-before-child order")
        visited.add(child)

    u_all = reconstruct_u_vectors(words / (1 << (brot - 1)), edges)
    return evaluate_dfthc_vectors(
        u_all, w_b_rho_c, W_rho_c, S, beta_1, ref, energy_upper=energy_upper
    )


__all__ = [
    "build_h1_prime",
    "evaluate_dfthc_angle_words",
    "evaluate_dfthc_vectors",
    "h1_thc_reconstruction_error",
    "lambda_h2",
    "reconstruct_h1_thc",
    "reconstruct_h2",
    "reconstruct_u_vectors",
    "reconstruct_x",
    "split_u_vectors",
    "symmetric_from_lower",
]

```

### `dfthcsos/scoreinfra/reference.py`
```python
"""Verifier inputs: the FeMoCo76o113e system, its reference integrals and factorizations.

The competition is scored against one system, FeMoCo76o113e (76 spatial
orbitals, 113 electrons). Its constants live here, and its reference
integrals ship with the package as ``FeMoCo76o113e.fcidump`` (128 MB), so
nothing has to be installed.

Nothing here imports ``dfthc``. The FCIDUMP reader reproduces
``dfthc.load_integrals.fci_from_fcidump`` value for value, and the
factorization loader replaces ``dfthc.dfthc_u_to_tei.load_solution``. It reads
``.npz`` archives only, never pickles, because ``pickle.load`` on a submitted
file would run arbitrary code.

FCIDUMP
-------
The verifier always scores against the packaged ``FeMoCo76o113e.fcidump``
(``PACKAGED_FCIDUMP``); there is no option to use another file.
``FCIDUMP_SHA256`` is the checksum of that file; ``check_fcidump`` compares a
file (by default the packaged one) against it.

Factorization ``.npz``
----------------------
The arrays of the trainer's ``params_best`` (``U`` (R, B, N), ``W`` (R, B, C),
``H2_I`` (R, C), ``H1_I`` (scalar), ``Hsym_lower`` (N(N+1)/2,)); other keys
are ignored. Write one with ``numpy.savez(path, U=..., W=..., H2_I=...,
H1_I=..., Hsym_lower=...)``; the starter trainer writes NPZ directly.
No legacy pickle reader or converter is provided.

Fixed symmetry shifts
---------------------
The symmetry shift ``(S, beta_1)`` is not an optimization variable: the
verifier scores every submission with the shift of the provided baseline,
whose ``H1_I`` and ``Hsym_lower`` ship as ``FeMoCo76o113e.fixed_shifts.npz``
(``PACKAGED_FIXED_SHIFTS``, checksum ``FIXED_SHIFTS_SHA256``).
``load_fixed_shifts`` reads them; the submitted ``H1_I`` and ``Hsym_lower``
are ignored.
"""

from __future__ import annotations

from collections.abc import Mapping
import hashlib
import io
import os
from pathlib import Path
from typing import Any
import zipfile

import numpy as np
import numpy.typing as npt

# The competition system (dfthc-sos ``data/systems.toml`` entry "FeMoCo76o113e").
SYSTEM = "FeMoCo76o113e"
ORBITALS = 76  # N, spatial orbitals
ELECTRONS = 113  # eta
UPPER_ENERGY = -22140.27335  # E_upper (Hartree), upper bound on the ground-state energy
BASELINE_SHAPE = (65, 60, 60)  # (R, B, C) of the provided baseline factorization

FCIDUMP_NAME = "FeMoCo76o113e.fcidump"
FCIDUMP_BYTES = 128128348
FCIDUMP_SHA256 = "e5a48af746fd075026dec9e8f5df2d363802a121e8c53af9a0b984bde695e1bd"
# Shipped at the top of the dfthcsos package, one level above this module.
PACKAGED_FCIDUMP = Path(__file__).resolve().parents[1] / FCIDUMP_NAME

FACTORIZATION_KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower")

FIXED_SHIFTS_NAME = f"{SYSTEM}.fixed_shifts.npz"
FIXED_SHIFTS_SHA256 = "7b7facf63fe35a9d9d3d00787ffdb700c863fa845fe4724d7f7c54778151cd87"
PACKAGED_FIXED_SHIFTS = Path(__file__).resolve().parents[1] / FIXED_SHIFTS_NAME
FIXED_SHIFTS_KEYS = ("H1_I", "Hsym_lower")


# ---------------------------------------------------------------------------
# The reference FCIDUMP
# ---------------------------------------------------------------------------


def fcidump_sha256(path: str | Path) -> tuple[str, int]:
    """SHA-256 and size in bytes of an FCIDUMP (under 1 s)."""
    digest = hashlib.sha256()
    size = 0
    with Path(path).open("rb") as stream:
        while chunk := stream.read(1 << 24):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def check_fcidump(path: str | Path = PACKAGED_FCIDUMP) -> Path:
    """``path`` (by default the packaged FCIDUMP), after checking it is the reference file.

    Raises ``FileNotFoundError`` if it is missing and ``ValueError`` if its
    size or SHA-256 differs from ``FCIDUMP_BYTES`` / ``FCIDUMP_SHA256``.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"FCIDUMP not found: {path}")
    if fcidump_sha256(path) != (FCIDUMP_SHA256, FCIDUMP_BYTES):
        raise ValueError(f"{path} is not the {SYSTEM} reference FCIDUMP (sha256 {FCIDUMP_SHA256})")
    return path


# ---------------------------------------------------------------------------
# The fixed symmetry shifts
# ---------------------------------------------------------------------------


def load_fixed_shifts(path: str | Path = PACKAGED_FIXED_SHIFTS) -> dict[str, np.ndarray]:
    """The baseline's ``H1_I`` and ``Hsym_lower``, after checking the file's SHA-256.

    Raises ``ValueError`` if the bytes of ``path`` (by default the packaged
    file) do not match ``FIXED_SHIFTS_SHA256``.
    """
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIXED_SHIFTS_SHA256:
        raise ValueError(f"{path} is not the {SYSTEM} fixed shifts file (sha256 {FIXED_SHIFTS_SHA256})")
    with np.load(io.BytesIO(raw), allow_pickle=False) as data:
        return {key: np.array(data[key]) for key in FIXED_SHIFTS_KEYS}


# ---------------------------------------------------------------------------
# Reference integrals
# ---------------------------------------------------------------------------


def _pair_index(i: int, j: int) -> int:
    """Row-major index of the pair (max(i, j), min(i, j)) in a packed triangle."""
    high, low = max(i, j), min(i, j)
    return high * (high + 1) // 2 + low


def _parse_header(header: str) -> dict[str, str]:
    """Key-value pairs of an ``&FCI ... &END`` header (``FCIDumpFileContent``)."""
    rest_header = header[4:-4]
    values = {}
    while (ind := rest_header.find("=")) > -1:
        key = rest_header[0:ind].strip()
        rest_header = rest_header[ind + 1:]
        # The value runs to the next comma, or to the next space for ORBSYM.
        ind = rest_header.find("," if key != "ORBSYM" else " ")
        value = rest_header[0:ind].strip()
        rest_header = rest_header[ind + 1:]
        if key == "ORBSYM":
            value = value[:-1]
        values[key] = value
    return values


def _h2_full_from_lower(h2_lower: np.ndarray, num_orbitals: int) -> np.ndarray:
    """Expand packed-pair ``(pq|rs)`` to the full chemist-order N^4 tensor."""
    n = num_orbitals
    rows, cols = np.tril_indices(n)
    sym = np.zeros((n * (n + 1) // 2, n, n))
    sym[:, rows, cols] = np.array(h2_lower)
    sym[:, cols, rows] = np.array(h2_lower)
    h2_full = np.zeros((n, n, n, n))
    h2_full[rows, cols, :, :] = sym
    h2_full[cols, rows, :, :] = sym
    return h2_full


def load_reference(fcidump: str | Path) -> dict[str, Any]:
    """Read an FCIDUMP into the reference used by the verifier.

    Returns ``orbitals`` (N), ``electrons`` (eta), ``ecore``, ``oei`` (N, N),
    ``tei`` (N, N, N, N) in chemist order and ``h1_thc``
    (``oei - 1/2 sum_r (pr|rq)``).

    Like ``dfthc.load_integrals``, the two-electron integrals are stored as
    float32 before they are expanded, so ``tei`` holds float32-rounded values
    (``oei`` is float64). The score depends on this rounding; keep it.
    """
    path = Path(fcidump)
    with path.open("r", encoding="utf-8") as stream:
        first = stream.readline().strip()
        if not first.startswith("&FCI"):
            raise ValueError(f"{path} is not an FCIDUMP file: it does not start with &FCI")
        header = ""
        line = first
        while True:
            header += line + " "
            if line.endswith("&END"):
                break
            line = stream.readline()
            if not line:
                raise ValueError(f"{path}: the FCIDUMP header has no &END")
            line = line.strip()
        values = _parse_header(header)
        num_orbitals = int(values["NORB"])
        num_electrons = int(values["NELEC"])

        num_pairs = num_orbitals * (num_orbitals + 1) // 2
        oei = np.zeros((num_orbitals, num_orbitals))
        h2_lower = np.zeros((num_pairs, num_pairs), dtype=np.float32)
        ecore = 0.0
        for line in stream:
            tokens = line.split()
            if not tokens:
                continue
            coefficient = float(tokens[0])
            indices = [int(token) - 1 for token in tokens[1:] if token != "0"]
            if len(indices) == 2:
                i, j = sorted(indices)
                oei[i, j] = coefficient
                oei[j, i] = coefficient
            elif len(indices) == 4:
                # Mulliken (ij|kl) to Dirac order, then the canonical member of
                # the eightfold permutation group.
                i, j, k, l = indices[0], indices[2], indices[3], indices[1]
                i, j, k, l = min(
                    [i, j, k, l], [j, i, l, k], [k, l, i, j], [l, k, j, i],
                    [i, k, j, l], [k, i, l, j], [j, l, i, k], [l, j, k, i],
                )
                ii, jj = _pair_index(i, l), _pair_index(j, k)
                h2_lower[ii, jj] = coefficient
                h2_lower[jj, ii] = coefficient
            elif not indices:
                ecore = coefficient

    tei = _h2_full_from_lower(h2_lower, num_orbitals)
    h1_thc = np.array(oei - 0.5 * np.einsum("pqqs->ps", tei))
    return {
        "orbitals": num_orbitals,
        "electrons": num_electrons,
        "ecore": ecore,
        "oei": oei,
        "tei": tei,
        "h1_thc": h1_thc,
    }


# ---------------------------------------------------------------------------
# Factorizations
# ---------------------------------------------------------------------------


def load_factorization(
    factorization: str | Path | Mapping[str, npt.ArrayLike],
) -> dict[str, np.ndarray]:
    """Read and validate a factorization: an ``.npz`` path or a mapping of arrays.

    Returns the five arrays of ``FACTORIZATION_KEYS`` with their stored
    dtypes. ``.npz`` files are opened with ``allow_pickle=False``.
    """
    if isinstance(factorization, (str, os.PathLike)):
        path = Path(factorization)
        if path.suffix.lower() != ".npz":
            raise ValueError(
                f"{path}: factorizations require .npz files, not pickles or other formats; save the "
                f"arrays {FACTORIZATION_KEYS} with numpy.savez (the starter trainer "
                "writes NPZ directly)"
            )
        if not path.is_file():
            raise FileNotFoundError(f"no such factorization file: {path}")
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as zf:
                names = zf.namelist()
            if len(names) != len(set(names)):
                raise ValueError(f"{path} contains duplicate archive entries")
        try:
            loaded = np.load(path, allow_pickle=False)
        except ValueError as error:
            raise ValueError(f"{path} is not an .npz archive of arrays: {error}") from error
        if isinstance(loaded, np.ndarray):
            raise ValueError(f"{path} holds a single array; expected an .npz with {FACTORIZATION_KEYS}")
        with loaded as archive:
            missing = [key for key in FACTORIZATION_KEYS if key not in archive.files]
            if missing:
                raise KeyError(f"{path} has no {missing} entries")
            params = {key: np.array(archive[key]) for key in FACTORIZATION_KEYS}
        source = str(path)
    elif isinstance(factorization, Mapping):
        missing = [key for key in FACTORIZATION_KEYS if key not in factorization]
        if missing:
            raise KeyError(f"factorization has no {missing} entries")
        params = {key: np.array(factorization[key]) for key in FACTORIZATION_KEYS}
        source = "factorization"
    else:
        raise TypeError("factorization must be an .npz path or a mapping of arrays")

    for key, value in params.items():
        if not (np.issubdtype(value.dtype, np.floating) or np.issubdtype(value.dtype, np.integer)):
            raise ValueError(f"{source}: {key} must be a real numeric array, got {value.dtype}")
        if not np.all(np.isfinite(value)):
            raise ValueError(f"{source}: {key} must contain finite values")
    U, W = params["U"], params["W"]
    if U.ndim != 3 or W.ndim != 3:
        raise ValueError(f"{source}: U and W must have shapes (R, B, N) and (R, B, C)")
    if U.shape[:2] != W.shape[:2]:
        raise ValueError(f"{source}: U and W must have the same (R, B) leading dimensions")
    rank_r, bases_b, copies_c = W.shape
    if min(rank_r, bases_b, copies_c, U.shape[-1]) <= 0:
        raise ValueError(f"{source}: factorization dimensions must be positive")
    if params["H2_I"].shape != (rank_r, copies_c):
        raise ValueError(f"{source}: H2_I must have shape (R, C) = {(rank_r, copies_c)}")
    if params["H1_I"].size != 1:
        raise ValueError(f"{source}: H1_I must be a scalar")
    params["H1_I"] = params["H1_I"].reshape(())
    orbitals = U.shape[-1]
    if params["Hsym_lower"].shape != (orbitals * (orbitals + 1) // 2,):
        raise ValueError(f"{source}: Hsym_lower has the wrong packed-pair dimension")
    return params


__all__ = [
    "BASELINE_SHAPE",
    "ELECTRONS",
    "FACTORIZATION_KEYS",
    "FCIDUMP_BYTES",
    "FCIDUMP_NAME",
    "FCIDUMP_SHA256",
    "ORBITALS",
    "PACKAGED_FCIDUMP",
    "SYSTEM",
    "UPPER_ENERGY",
    "check_fcidump",
    "fcidump_sha256",
    "load_factorization",
    "load_reference",
]

```

### `dfthcsos/verify.py`
```python
"""Score a DFTHC-SOS submission: ANGLE_k kickmix circuits plus the factorization.

``verify(circuits, factorization) -> dict`` scores a FeMoCo76o113e submission:
``score = lambda_eff * T_total * Q_total`` (lower is better) with a summary of
the costs and metrics, or raises if it is rejected. Everything the score
needs is in this package; this module builds on ``dfthcsos.scoreinfra``: the
reference integrals (``scoreinfra.reference``), the circuit simulation
(``scoreinfra.circuits``), the DF-THC metrics (``scoreinfra.dfthc_math``) and
the state-preparation cost model (``scoreinfra.costs_prepare``).

Usage::

    from dfthcsos.verify import verify

    verify("run_dir/")
    verify("run_dir/", "run_dir/submission.npz")
    verify(["a.kmx", "b.kmx"], "factorization.npz", tree_edges=edges)

    python dfthcsos/verify.py run_dir/ [--salt STR] [--seed N]
    python dfthcsos/verify.py run_dir/submission.npz run_dir/
    python dfthcsos/verify.py factorization.npz a.kmx b.kmx --tree-edges edges.npy

Inputs
------
* ``circuits``: a directory with ``angle_k_0.kmx``, ``angle_k_1.kmx``, ... (or
  ``.kmb``), or the circuit files in order. They must follow the register rules in
  ``dfthcsos/scoreinfra/circuits.py``; ``brot`` and ``J`` are read from the
  circuits.
* ``factorization``: an ``.npz`` with the trainer's ``U``, ``W``, ``H2_I``,
  ``H1_I`` and ``Hsym_lower`` (``dfthcsos/scoreinfra/reference.py``). It
  supplies the weights; the circuits only load the angle words. The symmetry
  shift ``(S, beta_1)`` is fixed to the provided baseline's: the submitted
  ``H1_I`` and ``Hsym_lower`` are ignored. Optional when
  ``circuits`` is a directory containing ``submission.npz``. Pickles are not accepted:
  save the arrays with ``numpy.savez``. The starter trainer writes NPZ
  directly, and the
  ``submission.npz`` written by its ``build_circuits.py`` also holds them.
* ``tree_edges``: the ``(N - 1, 2)`` Givens tree the words are defined on, as
  an array or a ``.npy``/``.npz`` file. Optional if the circuits directory
  contains ``submission.npz`` with ``tree_edges``.

The reference integrals are not an input: the score always uses the
FeMoCo76o113e FCIDUMP packaged with ``dfthcsos``, after checking its SHA-256.
Measurement outcomes (``HMR`` and ``R``) are seeded with
``initial_seed(submission_sha256(...), salt)``: the SHA-256 of the whole
submission (circuits, factorization and tree), merged with ``--salt`` when
given, or overridden by ``--seed``.

Score
-----
::

    score      = lambda_eff * T_total * Q_total
    lambda_eff = sqrt(E_gap * (2 Lambda - E_gap))       of the words the circuits load
    T_total    = ANGLES Toffolis                        mean per shot in kickmix, U_T and U_T^dagger
               + outer_state_prep + inner_state_prep    Toffolis, SpinFreeData_V1 (incl. _dag)
               + 2 * (N - 1) * (2 * brot - 1)           Toffolis, Givens rotations (U_T and U_T^dagger)
    Q_total    = outer_persistent + inner_persistent    persistent state-prep qubits, SpinFreeData_V1
               + J * brot                               persistent angle-word registers
               + max(outer_temp, inner_temp, ang_temp)  shared temporary workspace

The ANGLE_k circuits run sequentially and share their workspace with the outer
and inner state preparations, so temporary workspace is the maximum across
stages, not the sum. ``SpinFreeData_V1`` uses ``R, B, C, N``,
``chi = KEEP_BITS`` and ``beta = brot``. The metrics behind ``lambda_eff``
are defined in ``evaluate_words``.

Rejected (``verify`` raises ``AssertionError`` or ``InvalidCircuits``; the
command line prints ``{"status": "FAIL", "error": ...}`` and exits 1) if
* ``error_1`` or ``error_2`` of the words the circuits load exceeds 20 mHa;
* the SOS gap is outside ``(0, 2 * Lambda)``;
* raw ``Lambda <= 49.0`` or ``E_gap <= 3.914898`` Ha;
* any ANGLE_k circuit uses more than 128 qubits;
* the circuits break the register contract or do not load consistent words
  (``dfthcsos.scoreinfra.circuits.InvalidCircuits``).
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np
import numpy.typing as npt

# Development shim: allow `python dfthcsos/verify.py` without installing.
_REPOSITORY_ROOT = str(Path(__file__).resolve().parents[1])
if _REPOSITORY_ROOT not in sys.path:
    sys.path.insert(0, _REPOSITORY_ROOT)

# The verifier is self-contained: it imports nothing from dfthc and needs only
# numpy, scipy and kickmix.
from dfthcsos.scoreinfra.circuits import (  # noqa: E402
    FORMATS,
    SHOTS_PER_ADDRESS,
    InvalidCircuits,
    initial_seed,
    load_circuits,
    recover_words_from_circuits,
    register_layout,
    submission_sha256,
)
from dfthcsos.scoreinfra.costs_prepare import SpinFreeData_V1  # noqa: E402
from dfthcsos.scoreinfra.dfthc_math import evaluate_dfthc_angle_words, symmetric_from_lower  # noqa: E402
from dfthcsos.scoreinfra.reference import (  # noqa: E402
    ORBITALS,
    SYSTEM,
    UPPER_ENERGY,
    check_fcidump,
    load_factorization,
    load_fixed_shifts,
    load_reference,
)

# Qaggle Eq. (48): 20 mHa Frobenius-norm bound on the two-body residual. The
# same bound is applied to the one-body residual after quantization.
ERROR_2_THRESHOLD = 0.020
ERROR_1_THRESHOLD = 0.020

# Strict floors on the raw LCU normalization Lambda and the SOS gap.
# Equality fails; computed values are never clamped. lambda_eff remains the
# score factor and has no separate acceptance floor. E_GAP_FLOOR is the
# difference between the supplied active-space DMRG and SOS-SDP energies.
LAMBDA_FLOOR = 49.0
E_GAP_FLOOR = 3.914898  # Hartree

# Hard limit on the ANGLE_k circuit width: if any ANGLE_k circuit uses more
# qubits than this, the score is inf.
QUBIT_CAP = 128

# Keep-value bits (chi) of the outer and inner alias-sampling state
# preparations in the heuristic cost model. Fixed by the competition: it is
# not a verifier option, since a smaller value would lower every score.
KEEP_BITS = 10

# The file next to a family's .kmx files that build_circuits.py writes; the
# verifier reads tree_edges from it when none are given.
SUBMISSION_FILE = "submission.npz"


# ---------------------------------------------------------------------------
# Inputs: the factorization and the reference integrals
# ---------------------------------------------------------------------------


def native_inputs(
    params: Mapping[str, Any],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Convert optimizer coordinates to the native Qaggle (w, W, S, beta_1).

    The factorization stores lowercase w as ``W``, ``w_B = W + sum_b w`` as
    ``H2_I``, ``S`` through its lower triangle ``Hsym_lower``, and
    ``beta_1 + Tr(S)/2`` as ``H1_I``. ``S`` is rounded to float32 first, as
    the trainer's ``H1_from_lower`` does.
    """
    w = np.asarray(params["W"], dtype=np.float64)
    W = np.asarray(params["H2_I"], dtype=np.float64) - np.sum(w, axis=1)
    S = np.asarray(
        symmetric_from_lower(params["Hsym_lower"], np.shape(params["U"])[-1]),
        dtype=np.float64,
    )
    beta_1 = float(params["H1_I"]) - 0.5 * float(np.trace(S))
    return w, W, S, beta_1


@dataclass(frozen=True)
class SubmissionInputs:
    """A factorization together with the FeMoCo76o113e reference data.

    ``ref`` is ``dfthcsos.scoreinfra.reference.load_reference`` of the FCIDUMP:
    ``{orbitals, electrons, ecore, oei, tei, h1_thc}``. ``factorization_file``
    is the ``.npz`` the arrays came from, or ``None`` for in-memory arrays.
    """

    factorization_file: Path | None
    params: dict[str, np.ndarray]
    ref: dict[str, Any]
    w: np.ndarray
    W: np.ndarray
    S: np.ndarray
    beta_1: float
    energy_upper: float

    @property
    def num_orbitals(self) -> int:
        return int(self.ref["orbitals"])

    @property
    def num_vectors(self) -> int:
        """``N + R*B``: the one-body rows followed by the two-body rows."""
        rank_r, bases_b, _ = self.w.shape
        return self.num_orbitals + rank_r * bases_b


def load_inputs(
    factorization: str | Path | Mapping[str, npt.ArrayLike],
) -> SubmissionInputs:
    """Load a factorization and the FeMoCo76o113e FCIDUMP and E_upper.

    ``factorization`` is an ``.npz`` path or a mapping of arrays
    (``dfthcsos.scoreinfra.reference.load_factorization``). The integrals are
    always the packaged reference FCIDUMP; ``check_fcidump`` confirms its size
    and SHA-256 before it is read, and raises if the file was modified. The
    symmetry shift is always the baseline's (``load_fixed_shifts``): the
    submitted ``H1_I`` and ``Hsym_lower`` are replaced before ``S`` and
    ``beta_1`` are derived.
    """
    params = load_factorization(factorization)
    if np.shape(params["U"])[-1] != ORBITALS:
        raise ValueError(
            f"factorization has {np.shape(params['U'])[-1]} orbitals, {SYSTEM} has {ORBITALS}"
        )
    params.update(load_fixed_shifts())
    ref = load_reference(check_fcidump())
    w, W, S, beta_1 = native_inputs(params)
    return SubmissionInputs(
        factorization_file=None if isinstance(factorization, Mapping) else Path(factorization),
        params=params,
        ref=ref,
        w=w,
        W=W,
        S=S,
        beta_1=beta_1,
        energy_upper=UPPER_ENERGY,
    )


def load_tree_edges(
    tree_edges: npt.ArrayLike | str | Path | None, circuits: Any
) -> np.ndarray:
    """Resolve ``tree_edges``: an array, a ``.npy``/``.npz`` path, or ``None``.

    With ``None`` the edges are read from ``submission.npz`` next to the
    circuits, which requires ``circuits`` to be a directory.
    """
    if tree_edges is None:
        if not (isinstance(circuits, (str, Path)) and Path(circuits).is_dir()):
            raise ValueError(
                "tree_edges is required unless circuits is a directory with "
                f"{SUBMISSION_FILE}"
            )
        tree_edges = Path(circuits) / SUBMISSION_FILE
        if not tree_edges.is_file():
            raise FileNotFoundError(
                f"no {SUBMISSION_FILE} in {circuits}; pass tree_edges explicitly"
            )
    if isinstance(tree_edges, (str, Path)):
        loaded = np.load(tree_edges, allow_pickle=False)
        if isinstance(loaded, np.ndarray):
            tree_edges = loaded
        else:
            with loaded as data:
                tree_edges = np.array(data["tree_edges"])
    edges = np.asarray(tree_edges)
    if edges.ndim != 2 or edges.shape[1] != 2 or not np.issubdtype(edges.dtype, np.integer):
        raise ValueError(f"tree_edges must be an (N - 1, 2) integer array, got {edges.shape}")
    return edges.astype(np.int64)


# ---------------------------------------------------------------------------
# Metrics of the words the circuits load
# ---------------------------------------------------------------------------


def evaluate_words(
    inputs: SubmissionInputs,
    angle_words: npt.ArrayLike,
    tree_edges: npt.ArrayLike,
    brot: int,
) -> dict[str, float | bool]:
    """The DF-THC metrics of an angle-word table.

    What is evaluated
    -----------------
    Each row of the ``(N + R*B, N - 1)`` integer table is decoded on the
    Givens tree ``tree_edges``, with ``theta / pi = word / 2**(brot - 1)``,
    into a unit vector of length ``N``:

    * rows ``0 .. N-1``: the one-body vectors, meant to be the eigenvectors of
      ``h1_prime`` (below);
    * rows ``N .. N+R*B-1``: the two-body vectors ``u_b^(rho)`` in
      ``(rho, b)`` order.

    The verifier (``dfthcsos.scoreinfra.dfthc_math.evaluate_dfthc_vectors``) combines
    them with the scalars and tensors ``w`` (R, B, C), ``W`` (R, C), ``S``
    (N, N) and ``beta_1`` from the factorization (see ``native_inputs``) and
    the original FCIDUMP integrals ``oei = h^(1)`` and ``tei = (pq|rs)``.

    Intermediate quantities (from the decoded two-body vectors)
    -----------------------------------------------------------
    ::

        X^(rho c)_pq = sum_b w_b^(rho c) u_b^(rho)_p u_b^(rho)_q
                       (symmetrized from the lower triangle)
        H1_THC       = oei_pq - 1/2 sum_r (pr|rq)
        h1_prime     = H1_THC - (eta/2) S + beta_1 I - sum_(rho c) W^(rho c) X^(rho c)
                       (qaggle.tex Eq. exact-one-body-absorption)
        lambda_j     = eigenvalues of h1_prime

    ``h1_prime`` is always built from the *decoded* ``X``, so rounding the
    two-body angles changes ``h1_prime`` (and hence ``lambda_j``) consistently.
    It never shows up as a one-body error.

    Returned metrics (all energies in Hartree)
    ------------------------------------------
    ``error_1``
        One-body residual, ``||H1_THC(submitted) - H1_THC||_F``. The verifier
        pairs each submitted one-body row ``v_j`` with an exact eigenvector of
        ``h1_prime`` (a one-to-one assignment on ``|overlap|``, so row order and
        signs do not matter). It gives that row the matching eigenvalue
        ``lambda_j`` and rebuilds ``sum_j lambda_j v_j v_j^T``. Undoing the
        shifts gives ``H1_THC(submitted)``. The shifts cancel, so this equals
        ``||sum_j lambda_j v_j v_j^T - h1_prime||_F``: how well the one-body
        rows encode ``h1_prime``. It shrinks with ``brot`` and is compared
        with the 20 mHa bound (``ERROR_1_THRESHOLD``). This is the "residual
        of the 1-electron component" in qaggle.tex.
    ``error_2``
        Two-body residual ``epsilon_fro``, the Frobenius norm over all ``N**4``
        chemist-order entries::

            || sum_(rho c) X^(rho c) (x) X^(rho c) - (S (x) I + I (x) S)/2 - (pq|rs) ||_F

        This is compared with the 20 mHa bound (``ERROR_2_THRESHOLD``). It
        includes the rounding error of the two-body rows.
    ``Lambda``
        LCU one-norm (qaggle.tex Eq. dfthc-normalization)::

            sum_j |lambda_j| + 1/4 sum_(rho c) (|w_B^(rho c)| + sum_b |w_b^(rho c)|)**2,
            w_B^(rho c) = W^(rho c) + sum_b w_b^(rho c)
    ``E_SOS``
        Sum-of-squares lower bound on the DFTHC Hamiltonian's energy,
        including the FCIDUMP core energy::

            ecore - eta beta_1 - (sum_j |lambda_j| - sum_j lambda_j) - 1/2 sum_(rho c) W^(rho c)**2
    ``E_gap``
        ``E_upper - E_SOS``, where ``E_upper`` is the reference energy
        ``dfthcsos.scoreinfra.reference.UPPER_ENERGY``. It stands in for the ground-state
        energy, so this is an estimate; the many-body Hamiltonian is not
        diagonalized.
    ``gap_in_domain``
        ``0 < E_gap < 2 * Lambda``, including the high-precision radicand check.
    ``lambda_eff``
        Spectrum-amplified one-norm ``sqrt(E_gap * (2 Lambda - E_gap))``
        (qaggle.tex Eq. effective-normalization). It is ``nan`` when the gap is
        out of domain. It is the first factor of the score.

    ``score_from_metrics`` turns these into the score: ``inf`` if
    ``error_1`` or ``error_2`` exceeds 20 mHa, the gap is out of domain,
    ``Lambda <= LAMBDA_FLOOR`` or ``E_gap <= E_GAP_FLOOR``, otherwise
    ``lambda_eff`` times the Toffoli and qubit counts (see ``resource_costs``).
    """
    return evaluate_dfthc_angle_words(
        angle_words, inputs.w, inputs.W, inputs.S, inputs.beta_1, inputs.ref,
        brot=brot, tree_edges=tree_edges, energy_upper=inputs.energy_upper,
    )


def _floor_rejection_reasons(metrics: Mapping[str, Any]) -> list[str]:
    """Reject missing/nonfinite values and equality at either strict floor."""
    reasons = []
    for name, floor in (("Lambda", LAMBDA_FLOOR), ("E_gap", E_GAP_FLOOR)):
        value = float(metrics.get(name, np.nan))
        if not np.isfinite(value) or value <= floor:
            reasons.append(f"{name} = {value:.17g} must be finite and > {floor} (strict floor)")
    return reasons


def passes_accuracy(metrics: Mapping[str, Any]) -> bool:
    """Check both 20 mHa limits, the valid domain, and strict Lambda/gap floors."""
    return bool(
        metrics["error_1"] <= ERROR_1_THRESHOLD
        and metrics["error_2"] <= ERROR_2_THRESHOLD
        and metrics["gap_in_domain"]
        and np.isfinite(metrics["lambda_eff"])
        and not _floor_rejection_reasons(metrics)
    )


# ---------------------------------------------------------------------------
# Costs: T_total and Q_total
# ---------------------------------------------------------------------------


def angles_costs(circuits: Iterable[Any], toffoli: float) -> dict[str, int | float]:
    """Toffoli and qubit counts of an ANGLE_k family of kickmix circuits.

    ``toffoli`` is the simulator's count from ``recover_words_from_circuits``:
    the mean number of Toffoli-like gates executed per shot over the forward
    (``U_T``) and reverse (``U_T^dagger``) pass; ``toffoli_per_pass`` is half of
    it. ``qubits`` is the maximum over k of ``Circuit.num_qubits`` (workspace
    included). In the block encoding, ``selection`` is the address register from
    the state preparations, the ``J`` word registers (``J * brot`` qubits) stay
    live across the Givens rotations (``persistent_qubits``), and the remaining
    workspace qubits return to ``|0>`` after each circuit (``temporary_qubits``).
    """
    circuits = tuple(circuits)
    if not circuits:
        raise ValueError("circuits must be nonempty")
    layout = register_layout(circuits)
    qubits = max(int(circuit.num_qubits) for circuit in circuits)
    selection_qubits = len(layout.selection)
    persistent_qubits = layout.batch_size * layout.brot
    temporary_qubits = qubits - selection_qubits - persistent_qubits
    return {
        "toffoli_per_pass": toffoli / 2,
        "toffoli": toffoli,
        "qubits": qubits,
        "selection_qubits": selection_qubits,
        "persistent_qubits": persistent_qubits,
        "temporary_qubits": temporary_qubits,
    }


def heuristic_costs(
    num_orbitals: int,
    rank_r: int,
    bases_b: int,
    ensemble_c: int,
    brot: int,
) -> dict[str, int]:
    """State-preparation and Givens-rotation costs from ``SpinFreeData_V1``.

    Toffoli counts are ``outer_state_prep()``, ``inner_state_prep()`` and
    ``givens_rotations()`` (one block-encoding pass ``O_x``: each state prep
    already includes its uncomputation, and the ``N - 1`` Givens rotations run
    in ``U_T`` and ``U_T^dagger``). Qubit counts share temporary workspace
    between the sequential outer and inner state preparations:
    ``persistent_qubits + max(outer_temporary, inner_temporary)``. ``chi = KEEP_BITS``
    (fixed) and ``beta = brot``.
    """
    model = SpinFreeData_V1(
        R=int(rank_r),
        B=int(bases_b),
        C=int(ensemble_c),
        N=int(num_orbitals),
        chi=KEEP_BITS,
        beta=int(brot),
    )
    outer_qubits = model.outer_state_prep_qubit_cost()
    inner_qubits = model.inner_state_prep_qubit_cost()
    outer_persistent = int(outer_qubits["persistent"])
    outer_temporary = int(outer_qubits["temporary"])
    inner_persistent = int(inner_qubits["persistent"])
    inner_temporary = int(inner_qubits["temporary"])
    costs = {
        "outer_state_prep_toffoli": int(model.outer_state_prep()),
        "inner_state_prep_toffoli": int(model.inner_state_prep()),
        "givens_rotations_toffoli": int(model.givens_rotations()),
        "outer_state_prep_persistent_qubits": outer_persistent,
        "outer_state_prep_temporary_qubits": outer_temporary,
        "outer_state_prep_qubits": outer_persistent + outer_temporary,
        "inner_state_prep_persistent_qubits": inner_persistent,
        "inner_state_prep_temporary_qubits": inner_temporary,
        "inner_state_prep_qubits": inner_persistent + inner_temporary,
    }
    costs["persistent_qubits"] = outer_persistent + inner_persistent
    costs["temporary_qubits"] = max(outer_temporary, inner_temporary)
    costs["toffoli"] = (
        costs["outer_state_prep_toffoli"]
        + costs["inner_state_prep_toffoli"]
        + costs["givens_rotations_toffoli"]
    )
    costs["qubits"] = costs["persistent_qubits"] + costs["temporary_qubits"]
    return costs


def resource_costs(
    inputs: SubmissionInputs,
    circuits: Iterable[Any],
    brot: int,
    angles_toffoli: float,
) -> dict[str, int | float | bool]:
    """``T_total`` and ``Q_total`` of the score (see the module docstring).

    ``angles_toffoli`` is the simulator's Toffoli count of the ANGLES family
    (``recover_words_from_circuits``).

    Returns the ANGLES and heuristic parts, the shared-workspace qubit breakdown
    (``persistent_qubits`` and ``temporary_qubits``), their totals ``toffoli``
    and ``qubits``, and ``angles_within_cap`` (``angles_qubits <= QUBIT_CAP``).
    """
    rank_r, bases_b, ensemble_c = inputs.w.shape
    angles = angles_costs(circuits, angles_toffoli)
    heuristic = heuristic_costs(inputs.num_orbitals, rank_r, bases_b, ensemble_c, brot)
    toffoli = angles["toffoli"] + heuristic["toffoli"]
    persistent_qubits = heuristic["persistent_qubits"] + angles["persistent_qubits"]
    temporary_qubits = max(heuristic["temporary_qubits"], angles["temporary_qubits"])
    qubits = persistent_qubits + temporary_qubits
    return {
        "brot": int(brot),
        "keep_bits": KEEP_BITS,
        "angles_toffoli_per_pass": angles["toffoli_per_pass"],
        "angles_toffoli": angles["toffoli"],
        "angles_qubits": angles["qubits"],
        "angles_selection_qubits": angles["selection_qubits"],
        "angles_persistent_qubits": angles["persistent_qubits"],
        "angles_temporary_qubits": angles["temporary_qubits"],
        **{
            name: value
            for name, value in heuristic.items()
            if name.startswith(("outer", "inner", "givens"))
        },
        "heuristic_persistent_qubits": heuristic["persistent_qubits"],
        "heuristic_temporary_qubits": heuristic["temporary_qubits"],
        "heuristic_toffoli": heuristic["toffoli"],
        "heuristic_qubits": heuristic["qubits"],
        "persistent_qubits": persistent_qubits,
        "temporary_qubits": temporary_qubits,
        "toffoli": toffoli,
        "qubits": qubits,
        "angles_within_cap": angles["qubits"] <= QUBIT_CAP,
    }


# ---------------------------------------------------------------------------
# The score
# ---------------------------------------------------------------------------


def rejection_reason(metrics: Mapping[str, Any], resources: Mapping[str, Any]) -> str | None:
    """Why ``score_from_metrics`` returns ``inf``, or ``None`` if it does not."""
    reasons = []
    if not metrics["error_1"] <= ERROR_1_THRESHOLD:
        reasons.append(
            f"error_1 = {1e3 * metrics['error_1']:.4f} mHa > {1e3 * ERROR_1_THRESHOLD:g} mHa"
        )
    if not metrics["error_2"] <= ERROR_2_THRESHOLD:
        reasons.append(
            f"error_2 = {1e3 * metrics['error_2']:.4f} mHa > {1e3 * ERROR_2_THRESHOLD:g} mHa"
        )
    if not metrics["gap_in_domain"] or not np.isfinite(metrics["lambda_eff"]):
        reasons.append("the SOS gap E_gap lies outside (0, 2 * Lambda) or its calculation is invalid")
    reasons.extend(_floor_rejection_reasons(metrics))
    if int(resources["angles_qubits"]) > QUBIT_CAP:
        reasons.append(
            f"an ANGLE_k circuit uses {resources['angles_qubits']} qubits > {QUBIT_CAP}"
        )
    return "; ".join(reasons) or None


def score_from_metrics(metrics: Mapping[str, Any], resources: Mapping[str, Any]) -> float:
    """``inf`` if rejected, else ``lambda_eff * toffoli * qubits``.

    Rejected means: an accuracy gate fails (``passes_accuracy``), or the
    ANGLES circuits use more than ``QUBIT_CAP`` qubits. ``rejection_reason``
    says why a result is ``inf``.
    """
    if not passes_accuracy(metrics) or int(resources["angles_qubits"]) > QUBIT_CAP:
        return np.inf
    return float(metrics["lambda_eff"]) * float(resources["toffoli"]) * int(resources["qubits"])


def evaluate_circuits(
    inputs: SubmissionInputs,
    circuits: Any,
    tree_edges: npt.ArrayLike,
    *,
    format: str = "auto",
    shots_per_address: int = SHOTS_PER_ADDRESS,
    seed: int | None = None,
    salt: str = "",
) -> dict[str, Any]:
    """Simulate an ANGLE_k family, evaluate the words it loads and score it.

    ``circuits`` is anything ``dfthcsos.scoreinfra.circuits.load_circuits`` accepts: a
    directory holding ``angle_k_0.kmx``, ``angle_k_1.kmx``, ... (or ``.kmb``), a
    single circuit file, or an ordered sequence of circuit paths or
    ``kickmix.Circuit`` objects. ``recover_words_from_circuits`` checks the
    register contract and recovers the words; ``brot`` and ``J`` are the width
    and the number of the ``word_j`` registers. Raises
    ``dfthcsos.scoreinfra.circuits.InvalidCircuits`` if the circuits break the contract.
    The simulator seed is ``seed``, or ``initial_seed(submission_sha256(...), salt)``.

    Returns ``angle_words``, ``brot``, ``batch_size``, ``metrics``,
    ``resources``, ``score``, ``submission_sha256`` and ``verified_shots``.
    """
    circuits = load_circuits(circuits, format=format)
    digest = submission_sha256(circuits, inputs.factorization_file or inputs.params, tree_edges)
    words, layout, toffoli = recover_words_from_circuits(
        circuits,
        num_vectors=inputs.num_vectors,
        num_angles=inputs.num_orbitals - 1,
        shots_per_address=shots_per_address,
        seed=initial_seed(digest, salt) if seed is None else seed,
    )
    brot = layout.brot
    metrics = evaluate_words(inputs, words, tree_edges, brot)
    resources = resource_costs(inputs, circuits, brot, toffoli)
    return {
        "angle_words": words,
        "brot": brot,
        "batch_size": layout.batch_size,
        "metrics": metrics,
        "resources": resources,
        "score": score_from_metrics(metrics, resources),
        "submission_sha256": digest,
        "verified_shots": inputs.num_vectors * shots_per_address,
    }


def verify(
    circuits: Any,
    factorization: str | Path | Mapping[str, npt.ArrayLike] | None = None,
    tree_edges: npt.ArrayLike | str | Path | None = None,
    *,
    format: str = "auto",
    shots_per_address: int = SHOTS_PER_ADDRESS,
    seed: int | None = None,
    salt: str = "",
) -> dict[str, Any]:
    """Verify and score a submission; return a summary dict or raise if rejected.

    Args:
        circuits: the Task 3 output: a directory with ``angle_k_*.kmx`` (or
            ``.kmb``), or the circuit files (or ``kickmix.Circuit`` objects)
            in order.
        factorization: the Task 1 output as an ``.npz`` with ``U``, ``W``,
            ``H2_I``, ``H1_I`` and ``Hsym_lower`` (or a mapping of those arrays).
            ``H1_I`` and ``Hsym_lower`` are ignored: the shift is the baseline's.
            Optional if the circuits directory has ``submission.npz``.
            Pickles are not accepted.
        tree_edges: the Task 2 Givens tree (array or ``.npy``/``.npz``).
            Optional if the circuits directory has ``submission.npz``.
        format: ``'auto'`` (default), ``'kmb'`` or ``'kmx'``.
        shots_per_address: shots simulated per address (default 64).
        seed: explicit simulator seed, overriding ``submission_sha256`` and ``salt``.
        salt: merged with ``submission_sha256`` to derive the simulator seed.

    The reference integrals are always the packaged FeMoCo76o113e FCIDUMP.

    Returns:
        A JSON-serializable dict: ``status`` (``"PASS"``), ``score``,
        ``lambda_eff``, ``toffoli_count``, ``num_qubits``, ``brot``,
        ``batch_size``, ``num_circuits``, ``reaction_depth``, ``num_ops``,
        ``verified_shots``, ``submission_sha256``, and the ``resources`` and
        ``metrics`` breakdowns.

    Raises:
        InvalidCircuits: the circuits break the register contract or do not
            load consistent words.
        AssertionError: an accuracy, gap, floor or 128-qubit gate fails.
    """
    if factorization is None:
        if not (isinstance(circuits, (str, Path)) and Path(circuits).is_dir()):
            raise ValueError(f"factorization is required unless circuits is a directory with {SUBMISSION_FILE}")
        factorization = Path(circuits) / SUBMISSION_FILE
    edges = load_tree_edges(tree_edges, circuits)
    inputs = load_inputs(factorization)
    family = load_circuits(circuits, format=format)
    result = evaluate_circuits(
        inputs, family, edges, shots_per_address=shots_per_address, seed=seed, salt=salt
    )
    reason = rejection_reason(result["metrics"], result["resources"])
    if reason is not None:
        raise AssertionError(reason)
    return {
        "status": "PASS",
        "score": float(result["score"]),
        "lambda_eff": result["metrics"]["lambda_eff"],
        "toffoli_count": result["resources"]["toffoli"],
        "num_qubits": result["resources"]["qubits"],
        "brot": result["brot"],
        "batch_size": result["batch_size"],
        "num_circuits": len(family),
        "reaction_depth": sum(c.reaction_depth() for c in family),
        "num_ops": sum(len(c) for c in family),
        "verified_shots": result["verified_shots"],
        "submission_sha256": result["submission_sha256"],
        "resources": result["resources"],
        "metrics": result["metrics"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=f"Verify {SYSTEM} ANGLE_k kickmix circuits and print the competition score as JSON."
    )
    parser.add_argument(
        "inputs", nargs="+", type=Path,
        help="a submission directory (submission.npz and angle_k_*), or a factorization .npz "
        "followed by a directory with angle_k_*.kmb/.kmx or the circuit files in order",
    )
    parser.add_argument(
        "--tree-edges", type=Path,
        help=f".npy or .npz with the Givens tree (default: {SUBMISSION_FILE} in the directory)",
    )
    parser.add_argument("--format", choices=FORMATS, default="auto",
                        help="circuit file format (default: auto-detect .kmb or .kmx)")
    parser.add_argument("--shots-per-address", type=int, default=SHOTS_PER_ADDRESS,
                        help=f"shots simulated per address (default: {SHOTS_PER_ADDRESS})")
    parser.add_argument("--salt", type=str, default="",
                        help="optional salt merged with submission_sha256 to derive the seed (default: empty)")
    parser.add_argument("--seed", type=int, default=None,
                        help="explicit simulator seed overriding submission_sha256 and --salt")
    args = parser.parse_args()
    if len(args.inputs) == 1:
        factorization, circuits = None, args.inputs[0]
    else:
        factorization, *circuits = args.inputs
        circuits = circuits[0] if len(circuits) == 1 else circuits
    try:
        summary = verify(
            circuits, factorization, args.tree_edges, format=args.format,
            shots_per_address=args.shots_per_address, seed=args.seed, salt=args.salt,
        )
    except (AssertionError, ValueError, RuntimeError, OSError, KeyError) as ex:
        print(json.dumps({"status": "FAIL", "error": str(ex)}, indent=2))
        sys.exit(1)
    print(json.dumps(summary, indent=2))


__all__ = [
    "ERROR_1_THRESHOLD",
    "ERROR_2_THRESHOLD",
    "E_GAP_FLOOR",
    "InvalidCircuits",
    "KEEP_BITS",
    "LAMBDA_FLOOR",
    "QUBIT_CAP",
    "SUBMISSION_FILE",
    "SubmissionInputs",
    "angles_costs",
    "evaluate_circuits",
    "evaluate_words",
    "heuristic_costs",
    "load_inputs",
    "load_tree_edges",
    "main",
    "native_inputs",
    "passes_accuracy",
    "rejection_reason",
    "resource_costs",
    "score_from_metrics",
    "verify",
]


if __name__ == "__main__":
    main()

```

### `dqi/__init__.py`
```python
"""DQI benchmark: reversible Reed-Solomon MBUC decoder circuits (arXiv:2510.10967)."""

```

### `dqi/dqi_reference_circuit.py`
```python
"""Reversible Reed-Solomon syndrome decoder for Decoded Quantum Interferometry (DQI).

Implements the measurement-based uncomputation (MBUC) Reed-Solomon decoder
circuit described in https://arxiv.org/pdf/2510.10967. Given quantum registers
holding the syndromes `S_0, ..., S_{n-1}` over `GF(2^b)` and classical registers
`error_mbuc` holding the X-basis measurement outcomes of each codeword position,
the circuit applies the phase

    (-1) ** sum_j popcount(error[j] & error_mbuc[j])

where `error = decode(syndromes)`, and restores all syndrome and ancilla qubits.

The circuit runs in three stages:
1. Forward synchronized Extended Euclidean Algorithm (EEA) to compute the error
   locator polynomial `sigma` and error evaluator polynomial `omega`.
2. Chien search and Forney's formula to evaluate the error at each position and
   kick back the MBUC phase.
3. Reverse synchronized EEA to uncompute `sigma` and `omega` and restore the
   syndrome registers.

Usage (writes a Benchmark II submission for `verify_submission_dqi.py`):
    python dqi/dqi_reference_circuit.py decoder.kmb [--m 4095] [--n 70] [--degree 12] [--format kmb|kmx]
"""

from __future__ import annotations

import argparse
from typing import Sequence

import kickmix as km

# Out-of-range address value used to park unary iteration cursors with match_qubit = |0>.
_UNREACHABLE = 1 << 63


def _active(cursor: km.UnaryIterationCursor, address_value: int, limit: int):
    """Moves `cursor` to `address_value` and returns `control and (x == address_value)`.

    When `address_value > limit` (outside the caller's upper bound `x <= limit`),
    parks `cursor` out of range and returns `False` so controlled operations
    become no-ops.
    """
    if address_value > limit:
        cursor.move_to(_UNREACHABLE)
        return False
    cursor.move_to(address_value)
    return cursor.match_qubit


def _xor_threshold(builder: km.CircuitBuilder, cursor: km.UnaryIterationCursor,
                   limit: int, target, control, value: int, *,
                   at_least: bool, lowest: int = 0) -> None:
    """Initializes or clears `target ^= control and (x >= value)` (or `x < value`)."""
    if value > limit:
        if not at_least:
            builder.cx(control, target)
        return
    if at_least:
        builder.cx(control, target)
    for u in range(lowest, value):
        builder.cx(_active(cursor, u, limit), target)


class ProosAndZalkaDecoder:
    """Builds the reversible Reed-Solomon MBUC decoder circuit (arXiv:2510.10967)."""

    def __init__(self, n_syndromes: int, field: km.GF2Field):
        if n_syndromes < 2:
            raise ValueError(f'n_syndromes must be at least 2, got {n_syndromes}.')
        self.n_syndromes = n_syndromes
        self.field = field

    def build_syndrome_decoding_mbuc(self, builder: km.CircuitBuilder, *,
                                     syndromes: Sequence[km.array],
                                     error_mbuc: Sequence[km.array],
                                     n_iters: int) -> None:
        """Appends the syndrome-decoding MBUC phase circuit to `builder`.

        Args:
            builder: Circuit builder receiving the instructions.
            syndromes: `n_syndromes` quantum registers of width `field.degree`.
                Restored to their initial state on completion.
            error_mbuc: Classical bit registers of width `field.degree`, one per
                codeword position, holding X-basis measurement outcomes.
            n_iters: Number of synchronized EEA iterations (`default_n_iters(n)`).
        """
        gf = self.field
        n = self.n_syndromes
        degree = gf.degree
        if len(syndromes) != n:
            raise ValueError(f'Expected {n} syndrome registers, got {len(syndromes)}.')
        if not (n <= len(error_mbuc) <= (1 << degree) - 1):
            raise ValueError(
                f'Expected between {n} and {(1 << degree) - 1} error_mbuc registers, '
                f'got {len(error_mbuc)}.'
            )
        if any(len(s) != degree for s in syndromes):
            raise ValueError(f'Every syndrome register must have length {degree}.')
        if any(len(e) != degree for e in error_mbuc):
            raise ValueError(f'Every error_mbuc register must have length {degree}.')
        m = n + 3

        reg_a = [builder.alloc_qubits(degree) if i < 3 else syndromes[i - 3] for i in range(m)]
        reg_b = [builder.alloc_qubits(degree) for _ in range(m)]

        logm = m.bit_length() + 1
        n_A = builder.alloc_qubits(logm)
        n_B = builder.alloc_qubits(logm)
        n_a = builder.alloc_qubits(logm)
        n_b = builder.alloc_qubits(logm)
        n_q = builder.alloc_qubits(logm)
        flag = builder.alloc_qubits(1)[0]
        counter = builder.alloc_qubits(2)
        halting_counter = builder.alloc_qubits(n_iters.bit_length())
        eea = (reg_a, reg_b, n_A, n_B, n_a, n_b, n_q, flag, counter, halting_counter)

        init_ones = km.array([reg_a[0][0], reg_b[m - 1][0], n_a[0], flag])
        builder.x(init_ones)
        builder.gf2_iadd(n, target=n_A)
        builder.gf2_iadd(n + 1, target=n_B)

        with builder.mark('initial_shift'):
            self._initial_shift_loop(builder, reg_a, n_A, is_adjoint=False)
        with builder.mark('forward_eea'):
            self._synchronized_eea(builder, *eea, n_iters=n_iters, is_adjoint=False)
        with builder.mark('chien_forney_mbuc'):
            self._chien_search_and_forney_mbuc(builder, reg_b, error_mbuc, n_b, n_B)
        with builder.mark('reverse_eea'):
            self._synchronized_eea(builder, *eea, n_iters=n_iters, is_adjoint=True)
        with builder.mark('uncompute_initial_shift'):
            self._initial_shift_loop(builder, reg_a, n_A, is_adjoint=True)

        builder.gf2_iadd(n + 1, target=n_B)
        builder.gf2_iadd(n, target=n_A)
        builder.x(init_ones)

        for reg in (halting_counter, counter, flag, n_q, n_b, n_a, n_B, n_A, *reg_a[:3], *reg_b):
            builder.free(reg)

    def _initial_shift_loop(self, builder: km.CircuitBuilder,
                            reg_a: Sequence[km.array], n_A: km.array, *,
                            is_adjoint: bool) -> None:
        """Left-aligns the syndrome polynomial in `reg_a` and updates `n_A`."""
        n = self.n_syndromes
        m = len(reg_a)
        shift_step = builder.mark('shift_step')
        for step in (range(n - 2, -1, -1) if is_adjoint else range(n - 1)):
            with shift_step:
                ctrl = builder.alloc_qubits(1)[0]
                if is_adjoint:
                    builder.flip_if_less_than(n_A, n - step, target=ctrl)
                    builder.iadd(1, target=n_A, control=ctrl)
                    for b in range(self.field.degree):
                        lane = km.array([r[b] for r in reg_a[3 + step:m]])
                        builder.right_rotate(lane, 1, control=ctrl)
                    builder.flip_if_equal(reg_a[m - 1], 0, target=ctrl)
                else:
                    builder.flip_if_equal(reg_a[m - 1], 0, target=ctrl)
                    for b in range(self.field.degree):
                        lane = km.array([r[b] for r in reg_a[3 + step:m]])
                        builder.left_rotate(lane, 1, control=ctrl)
                    builder.isub(1, target=n_A, control=ctrl)
                    builder.flip_if_less_than(n_A, n - step, target=ctrl)
                builder.free(ctrl)

    def _synchronized_eea(self, builder: km.CircuitBuilder,
                          reg_a: Sequence[km.array], reg_b: Sequence[km.array],
                          n_A: km.array, n_B: km.array, n_a: km.array,
                          n_b: km.array, n_q: km.array, flag,
                          counter: km.array, halting_counter: km.array, *,
                          n_iters: int, is_adjoint: bool) -> None:
        """Runs `n_iters` steps of the reversible synchronized EEA."""
        eea_step = builder.mark('eea_step')
        for it in (range(n_iters - 1, -1, -1) if is_adjoint else range(n_iters)):
            with eea_step:
                if is_adjoint:
                    self._update_counter(builder, counter, flag, is_adjoint=True)

                is_c3 = builder.alloc_qubits(1)[0]
                builder.init_and(counter[0], counter[1], is_c3)
                if is_adjoint:
                    self._update_halting_counter(builder, n_A, n_B, n_b, halting_counter,
                                                 flag, is_c3, is_adjoint=True)

                is_hc_zero = builder.alloc_qubits(1)[0]
                builder.flip_if_equal(halting_counter, 0, target=is_hc_zero)
                ctrl = self._counter_controls(builder, counter, is_c3, is_hc_zero)

                steps = [
                    lambda: self._update_flag(builder, reg_b, n_A, n_B, n_a, n_b, n_q,
                                              flag, ctrl),
                    lambda: self._multiply_and_add_or_sub(builder, reg_a, reg_b, n_A, n_a,
                                                          n_q, ctrl, it,
                                                          is_adjoint=is_adjoint),
                    lambda: self._shift_b_array_right(builder, reg_b, n_B, n_b, flag, ctrl,
                                                      it, is_adjoint=is_adjoint),
                    lambda: self._update_metadata(builder, n_B, n_b, n_q, flag, ctrl,
                                                  is_adjoint=is_adjoint),
                    lambda: self._swap_a_and_b(builder, reg_a, reg_b, n_A, n_B, n_a, n_b,
                                               flag, ctrl),
                ]
                for step in (reversed(steps) if is_adjoint else steps):
                    step()

                self._del_counter_controls(builder, counter, is_c3, is_hc_zero, ctrl)
                builder.flip_if_equal(halting_counter, 0, target=is_hc_zero)
                builder.free(is_hc_zero)

                if not is_adjoint:
                    self._update_halting_counter(builder, n_A, n_B, n_b, halting_counter,
                                                 flag, is_c3, is_adjoint=False)
                builder.del_and(counter[0], counter[1], is_c3)
                builder.free(is_c3)
                if not is_adjoint:
                    self._update_counter(builder, counter, flag, is_adjoint=False)

    @staticmethod
    def _counter_controls(builder: km.CircuitBuilder, counter: km.array, is_c3,
                          is_hc_zero) -> km.array:
        """One-hot decodes `counter == 0..3` gated by `is_hc_zero` using 3 Toffolis."""
        ctrl = builder.alloc_qubits(4)
        c0, c1, c2, c3 = ctrl
        builder.init_and(is_hc_zero, km.array([counter[0], is_c3]), km.array([c1, c3]))
        builder.cx(km.array([is_hc_zero, c1]), c0)
        builder.init_and(c0, counter[1], c2)
        builder.cx(km.array([c2, c3]), km.array([c0, c1]))
        return ctrl

    @staticmethod
    def _del_counter_controls(builder: km.CircuitBuilder, counter: km.array, is_c3,
                              is_hc_zero, ctrl: km.array) -> None:
        c0, c1, c2, c3 = ctrl
        builder.cx(km.array([c2, c3]), km.array([c0, c1]))
        builder.del_and(c0, counter[1], c2)
        builder.cx(km.array([is_hc_zero, c1]), c0)
        builder.del_and(is_hc_zero, km.array([counter[0], is_c3]), km.array([c1, c3]))
        builder.free(ctrl)

    @staticmethod
    def _update_counter(builder: km.CircuitBuilder, counter: km.array, flag, *,
                        is_adjoint: bool) -> None:
        """Increments the 2-bit `counter` mod 4 when `flag` is set."""
        if is_adjoint:
            builder.cx(flag, counter[0])
            builder.ccx(flag, counter[0], counter[1])
        else:
            builder.ccx(flag, counter[0], counter[1])
            builder.cx(flag, counter[0])

    def _update_flag(self, builder: km.CircuitBuilder, reg_b: Sequence[km.array],
                     n_A: km.array, n_B: km.array, n_a: km.array, n_b: km.array,
                     n_q: km.array, flag, ctrl) -> None:
        """Toggles `flag` when the active EEA sub-step reaches its termination condition."""
        with builder.mark('update_flag'):
            c0, c1, c2, c3 = ctrl
            m = len(reg_b)
            aux = builder.alloc_qubits(1)[0]

            # Sub-step 0 finishes when deg(A) < deg(B) (if n_q == 0) or deg(A) == deg(B).
            builder.flip_if_less_than(n_A, n_B, target=aux, control=c0)
            builder.flip_if_equal(n_q, 0, target=flag, control=aux)
            builder.flip_if_less_than(n_A, n_B, target=aux, control=c0)
            builder.flip_if_equal(n_A, n_B, target=flag, control=c0)

            # Sub-step 1 finishes once B's leading coefficient is aligned.
            builder.flip_if_equal(n_A, n_B, target=flag, control=c1)
            builder.cx(c1, flag)
            builder.flip_if_equal(n_B, 1, target=aux, control=c1)
            builder.cx(c1, aux)
            builder.flip_if_equal(reg_b[m - 2], 0, target=flag, control=aux)
            builder.cx(c1, aux)
            builder.flip_if_equal(n_B, 1, target=aux, control=c1)

            # Sub-step 2 finishes once the auxiliary polynomial is aligned.
            builder.cx(c2, flag)
            builder.flip_if_equal(n_b, 0, target=aux, control=c2)
            builder.cx(c2, aux)
            builder.flip_if_equal(reg_b[0], 0, target=flag, control=aux)
            builder.cx(c2, aux)
            builder.flip_if_equal(n_b, 0, target=aux, control=c2)
            builder.iadd(1, target=n_b)
            builder.flip_if_equal(n_a, n_b, target=flag, control=c2)
            builder.isub(1, target=n_b)

            # Sub-step 3 finishes once all quotient terms are applied.
            builder.flip_if_equal(n_a, n_b, target=flag, control=c3)
            builder.flip_if_equal(n_q, 1, target=flag, control=c3)

            builder.free(aux)

    def _multiply_and_add_or_sub(self, builder: km.CircuitBuilder,
                                 reg_a: Sequence[km.array], reg_b: Sequence[km.array],
                                 n_A: km.array, n_a: km.array, n_q: km.array,
                                 ctrl, it: int, *, is_adjoint: bool) -> None:
        """Computes the leading-coefficient ratio `q_i` and updates `reg_b ^= q_i * reg_a`."""
        c0_hc, _, _, c3_hc = ctrl
        gf = self.field
        m = len(reg_b)

        def accumulate_quotient(index: int, control) -> None:
            with builder.mark('quotient_div'):
                ratio, scaffold = builder.init_gf2_div_with_scaffold(
                    reg_b[index], reg_a[index], field=gf)
                builder.gf2_iadd(ratio, target=q_i, field=gf, control=control)
                builder.del_gf2_div_with_scaffold(
                    reg_b[index], reg_a[index], target=ratio, scaffold=scaffold, field=gf)
                builder.free(scaffold + ratio)

        def sweep_positions() -> None:
            with builder.mark('sweep_positions'):
                lim_q = min(m - 1, 1 + it)
                lim_q1 = min(m, 1 + it)
                lim_a = min(m - 2, it // 2 + 1)
                lim_A = m - 2
                order = range(m) if is_adjoint else range(m - 1, -1, -1)

                with (
                    builder.unary_iteration(n_q, control=c0_hc) as eq_i,
                    builder.unary_iteration(n_q, control=c3_hc) as eq_ip1,
                    builder.unary_iteration(n_a, control=c3_hc) as cur_a,
                    builder.unary_iteration(n_A, control=c0_hc) as cur_A,
                ):
                    mul = builder.alloc_qubits(1)[0]

                    def endpoint(i: int) -> None:
                        _xor_threshold(builder, cur_a, lim_a, mul, c3_hc, i + 1,
                                       at_least=True, lowest=1)
                        _xor_threshold(builder, cur_A, lim_A, mul, c0_hc, m - i,
                                       at_least=True, lowest=1)

                    prev = None
                    for i in order:
                        if prev is None:
                            endpoint(i)
                        else:
                            builder.cx(
                                km.array([
                                    _active(cur_a, min(prev, i) + 1, lim_a),
                                    _active(cur_A, m - max(prev, i), lim_A),
                                ]),
                                mul,
                            )
                        prev = i

                        swaps = [a for a in (_active(eq_i, i, lim_q),
                                             _active(eq_ip1, i + 1, lim_q1))
                                 if a is not False]
                        multiplies = i < lim_a or i >= 2

                        if is_adjoint and multiplies:
                            builder.ixor_gf2_mul(q_i, reg_a[i], target=reg_b[i], field=gf,
                                                 control=mul)
                        if len(swaps) == 1:
                            builder.cswap(swaps[0], q_i, reg_a[i])
                        elif swaps:
                            both = builder.alloc_qubits(1)[0]
                            builder.cx(km.array(swaps), both)
                            builder.cswap(both, q_i, reg_a[i])
                            builder.cx(km.array(swaps), both)
                            builder.free(both)
                        if not is_adjoint and multiplies:
                            builder.ixor_gf2_mul(q_i, reg_a[i], target=reg_b[i], field=gf,
                                                 control=mul)

                    endpoint(prev)
                    builder.free(mul)

        with builder.mark('multiply_and_add_or_sub'):
            q_i = builder.alloc_qubits(gf.degree)
            leading, trailing = (0, m - 1) if is_adjoint else (m - 1, 0)
            accumulate_quotient(leading, c3_hc if is_adjoint else c0_hc)
            builder.iadd(n_a, target=n_q)
            sweep_positions()
            builder.isub(n_a, target=n_q)
            accumulate_quotient(trailing, c0_hc if is_adjoint else c3_hc)
            builder.free(q_i)

    def _shift_b_array_right(self, builder: km.CircuitBuilder,
                             reg_b: Sequence[km.array], n_B: km.array, n_b: km.array,
                             flag, ctrl, it: int, *, is_adjoint: bool) -> None:
        """Shifts the active slice of `reg_b` by one slot."""
        with builder.mark('shift_b_array_right'):
            c0_hc, c1_hc, c2_hc, c3_hc = ctrl
            m = len(reg_b)
            lim_B = m - 2
            lim_b = min(m - 2, it // 2 + 1)

            builder.x(flag)
            nf = builder.alloc_qubits(2)
            builder.init_and(km.array([c0_hc, c3_hc]), flag, nf)
            builder.x(flag)
            c0_nf, c3_nf = nf

            ctrl_nB = builder.alloc_qubits(1)[0]
            builder.cx(km.array([c0_nf, c1_hc]), ctrl_nB)

            order = range(1, m) if is_adjoint else range(m - 1, 0, -1)
            with (
                builder.unary_iteration(n_B, control=ctrl_nB) as cur_B_ge,
                builder.unary_iteration(n_b, control=c2_hc) as cur_b_ge,
                builder.unary_iteration(n_B, control=c3_nf) as cur_B_lt,
            ):
                do_shift = builder.alloc_qubits(1)[0]

                def endpoint(i: int) -> None:
                    _xor_threshold(builder, cur_B_ge, lim_B, do_shift, ctrl_nB, m - i + 1,
                                   at_least=True)
                    _xor_threshold(builder, cur_b_ge, lim_b, do_shift, c2_hc, i,
                                   at_least=True)
                    _xor_threshold(builder, cur_B_lt, lim_B, do_shift, c3_nf, m - i,
                                   at_least=False)

                prev = None
                for i in order:
                    if prev is None:
                        endpoint(i)
                    else:
                        builder.cx(
                            km.array([
                                _active(cur_B_ge, m - max(prev, i) + 1, lim_B),
                                _active(cur_b_ge, min(prev, i), lim_b),
                                _active(cur_B_lt, m - max(prev, i), lim_B),
                            ]),
                            do_shift,
                        )
                    prev = i
                    builder.cswap(do_shift, reg_b[i - 1], reg_b[i])

                endpoint(prev)
                builder.free(do_shift)

            builder.cx(km.array([c0_nf, c1_hc]), ctrl_nB)
            builder.free(ctrl_nB)
            builder.x(flag)
            builder.del_and(km.array([c0_hc, c3_hc]), flag, nf)
            builder.x(flag)
            builder.free(nf)

    @staticmethod
    def _update_metadata(builder: km.CircuitBuilder, n_B: km.array, n_b: km.array,
                         n_q: km.array, flag, ctrl, *, is_adjoint: bool) -> None:
        """Updates the polynomial degree registers `(n_B, n_b, n_q)`."""
        with builder.mark('update_metadata'):
            c0_hc, c1_hc, c2_hc, c3_hc = ctrl
            builder.x(flag)
            nf = builder.alloc_qubits(2)
            builder.init_and(km.array([c0_hc, c3_hc]), flag, nf)
            builder.x(flag)
            c0_nf, c3_nf = nf

            sign = -1 if is_adjoint else 1
            updates = [
                [(n_q, 1, c0_hc), (n_B, -1, c0_nf)],
                [(n_B, -1, c1_hc)],
                [(n_b, 1, c2_hc)],
                [(n_b, 1, c3_nf), (n_q, -1, c3_hc)],
            ]
            for step in (reversed(updates) if is_adjoint else updates):
                for target, offset, control in (reversed(step) if is_adjoint else step):
                    builder.iadd(sign * offset, target=target, control=control)

            builder.x(flag)
            builder.del_and(km.array([c0_hc, c3_hc]), flag, nf)
            builder.x(flag)
            builder.free(nf)

    @staticmethod
    def _swap_a_and_b(builder: km.CircuitBuilder, reg_a: Sequence[km.array],
                      reg_b: Sequence[km.array], n_A: km.array, n_B: km.array,
                      n_a: km.array, n_b: km.array, flag, ctrl) -> None:
        """Swaps `(reg_a, n_A, n_a)` and `(reg_b, n_B, n_b)` at the end of a division round."""
        with builder.mark('swap_a_and_b'):
            c3_hc = ctrl[3]
            swap_ctrl = builder.alloc_qubits(1)[0]
            builder.init_and(c3_hc, flag, swap_ctrl)
            lhs = km.array([q for r in (n_A, n_a, *reg_a) for q in r])
            rhs = km.array([q for r in (n_B, n_b, *reg_b) for q in r])
            builder.cswap(swap_ctrl, lhs, rhs)
            builder.del_and(c3_hc, flag, swap_ctrl)
            builder.free(swap_ctrl)

    @staticmethod
    def _update_halting_counter(builder: km.CircuitBuilder, n_A: km.array,
                                n_B: km.array, n_b: km.array,
                                halting_counter: km.array, flag, is_c3, *,
                                is_adjoint: bool) -> None:
        """Increments `halting_counter` once the EEA stopping criterion holds."""
        with builder.mark('update_halting_counter'):
            work = builder.alloc_qubits(3)
            ctrl, busy, running = work
            builder.init_and(is_c3, flag, ctrl)
            builder.flip_if_less_than(n_b, n_B, target=busy, control=ctrl)
            builder.cx(busy, running)
            builder.flip_if_equal(n_A, 0, target=running, control=busy)

            builder.cx(running, ctrl)
            if is_adjoint:
                builder.isub(1, target=halting_counter, control=ctrl)
            else:
                builder.iadd(1, target=halting_counter, control=ctrl)
            builder.cx(running, ctrl)

            builder.flip_if_equal(n_A, 0, target=running, control=busy)
            builder.cx(busy, running)
            builder.flip_if_less_than(n_b, n_B, target=busy, control=ctrl)
            builder.del_and(is_c3, flag, ctrl)
            builder.free(work)

    def _pre_align_reg_b(self, builder: km.CircuitBuilder, reg_b: Sequence[km.array],
                         n_b: km.array, n_B: km.array, *, is_adjoint: bool) -> None:
        """Rotates the evaluator slice of `reg_b` by `n_B - n_b` into fixed indices."""
        omega = reg_b[len(reg_b) // 2 + 1:]
        for b in range(self.field.degree):
            lane = km.array([r[b] for r in omega])
            if is_adjoint:
                builder.right_rotate(lane, n_B)
                builder.left_rotate(lane, n_b)
            else:
                builder.right_rotate(lane, n_b)
                builder.left_rotate(lane, n_B)

    def _chien_search_and_forney_mbuc(self, builder: km.CircuitBuilder,
                                      reg_b: Sequence[km.array],
                                      error_mbuc: Sequence[km.array],
                                      n_b: km.array, n_B: km.array) -> None:
        """Evaluates `sigma` and `omega` via Chien search and kicks back the Forney MBUC phase."""
        gf = self.field
        degree = gf.degree
        m = len(reg_b)
        t = self.n_syndromes // 2
        block_length = (1 << degree) - 1
        primitive = gf.primitive_element

        with builder.mark('pre_align_reg_b'):
            self._pre_align_reg_b(builder, reg_b, n_b, n_B, is_adjoint=False)

        sigma = reg_b[0]
        sigma_prime = reg_b[1]
        omega = reg_b[m // 2 + t]
        sigma_prime_inv = builder.alloc_qubits(degree)
        located = builder.alloc_qubits(degree)
        is_sigma_zero = builder.alloc_qubits(1)[0]
        is_error = builder.alloc_bits(1)

        # Fold the Forney prefactor `c_j ** -(m - 2)` (`c_j = primitive ** -j`) into
        # `omega`'s per-step multipliers so each position's polynomial evaluation is
        # a plain XOR sum followed by in-place constant multiplications.
        omega_indices = range(m // 2 + 1, m // 2 + t + 1)
        step_multipliers = [
            (k, gf.pow(primitive, k))
            for k in range(1, t + 1)
        ] + [
            (k, gf.pow(primitive, (m - 2 - k) % block_length))
            for k in omega_indices
            if (m - 2 - k) % block_length != 0
        ]

        sum_pairs = (
            [(reg_b[k], omega) for k in range(m // 2 + 1, m // 2 + t)]
            + [(reg_b[k], sigma_prime) for k in range(3, t + 1, 2)]
            + [(reg_b[k], sigma) for k in range(2, t + 1, 2)]
            + [(sigma_prime, sigma)]
        )
        fwd_src = km.array([q for src, _ in sum_pairs for q in src])
        fwd_dst = km.array([q for _, dst in sum_pairs for q in dst])
        rev_src = km.array([q for src, _ in reversed(sum_pairs) for q in src])
        rev_dst = km.array([q for _, dst in reversed(sum_pairs) for q in dst])

        num_positions = min(block_length, len(error_mbuc))
        forney_step = builder.mark('forney_step')
        for j in range(num_positions):
            with forney_step:
                builder.bit_store(is_error[0], True, control=error_mbuc[j])
                builder.push_condition(is_error[0])

                builder.cx(fwd_src, fwd_dst)
                builder.flip_if_equal(sigma, 0, target=is_sigma_zero)

                _, inverse_chain = builder.init_gf2_inverse_with_scaffold(
                    sigma_prime, target=sigma_prime_inv, field=gf)

                builder.init_and(is_sigma_zero, omega, located)
                builder.gf2_phase_by_product(located, sigma_prime_inv,
                                             mask=error_mbuc[j], field=gf)
                builder.del_and(is_sigma_zero, omega, located)

                builder.del_gf2_inverse_with_scaffold(
                    sigma_prime, target=sigma_prime_inv, scaffold=inverse_chain, field=gf)
                builder.free(inverse_chain)

                builder.flip_if_equal(sigma, 0, target=is_sigma_zero)
                builder.cx(rev_src, rev_dst)

                builder.pop_condition()
                builder.bit_store(is_error, False)

                if j + 1 < num_positions:
                    for k, step in step_multipliers:
                        builder.gf2_imul(step, target=reg_b[k], field=gf)

        if num_positions > 1:
            for k, step in step_multipliers:
                builder.gf2_idiv(
                    gf.pow(step, num_positions - 1), target=reg_b[k], field=gf)

        builder.free(is_error)
        builder.free(located + sigma_prime_inv + km.array([is_sigma_zero]))

        with builder.mark('unalign_reg_b'):
            self._pre_align_reg_b(builder, reg_b, n_b, n_B, is_adjoint=True)


def default_n_iters(n_syndromes: int) -> int:
    """Returns the EEA iteration count `3 * (n_syndromes + 1) + 9`."""
    return 3 * (n_syndromes + 1) + 9


def build_reference_circuit(m: int, n: int, degree: int) -> km.Circuit:
    """Builds the standalone reference Reed-Solomon MBUC decoder circuit."""
    builder = km.CircuitBuilder()
    syndromes = [builder.create_quantum_register(degree, name=f'S{i}') for i in range(n)]
    error_mbuc = [builder.create_classical_register(degree, name=f'E{j}') for j in range(m)]
    ProosAndZalkaDecoder(n, km.GF2Field(degree)).build_syndrome_decoding_mbuc(
        builder, syndromes=syndromes, error_mbuc=error_mbuc, n_iters=default_n_iters(n))
    return builder.finish_circuit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output', help='Path of the .kmb (or .kmx) file to write.')
    parser.add_argument('--m', type=int, default=4095, help='Codeword length (default: 4095).')
    parser.add_argument('--n', type=int, default=70, help='Number of syndromes (default: 70).')
    parser.add_argument('--degree', type=int, default=12,
                        help='Field degree b for GF(2^b) (default: 12).')
    parser.add_argument('--format', choices=('kmb', 'kmx'), default='kmb',
                        help="Output circuit format: 'kmb' (binary, default) or 'kmx' (text).")
    args = parser.parse_args()

    circuit = build_reference_circuit(args.m, args.n, args.degree)
    circuit.to_file(args.output, format=args.format)
    toffolis = circuit.operation_statistics().num_toffoli_like
    print(f'Wrote {args.output} ({args.format}): {toffolis:,} Toffolis, {circuit.num_qubits} qubits.')


if __name__ == '__main__':
    main()

```

### `dqi/verify_submission_dqi.py`
```python
"""Verifier for Benchmark II: DQI Reed-Solomon MBUC syndrome decoder (arXiv:2408.08292, arXiv:2510.10967).

For parameters `(m, n, b)` (`m` codeword positions, `n` syndromes correcting up to
`l = n // 2` errors over `GF(2^b)` using `km.GF2Field(b)` with primitive element
`alpha = km.GF2Field(b).primitive_element`):

Registers (little-endian, width `b`, pairwise disjoint, no other registers allowed):
    S0..S{n-1}  Quantum syndrome registers (`km.q`). Hold `S_i = sum_j e_j alpha^{(i+1) j}`.
    E0..E{m-1}  Classical MBUC outcome registers (`km.b`). Hold `M_0..M_{m-1}` on input.

Contract: on each shot, `S0..S{n-1}` must be restored, all other qubits must return to |0>,
and the global phase must be multiplied by `(-1) ** sum_j popcount(e_j & M_j)`. `Z_POW` gates
are not allowed. With `k = value_errors + phase_errors` failed shots out of `N = num_shots`,
the one-sided Clopper-Pearson upper bound `eps_plus` at confidence `1 - 2^log2_delta`
(default `log2_delta = -128`, i.e. `delta = 2^{-128}`) must satisfy `eps_plus < 1/16`,
and the score is `R(eps_plus) * Q^2 * T` where `R(eps) = ln(2) / -ln(1/2 + 2 * sqrt(eps))`.

Test distribution: each shot draws error weight `k in {0, ..., l}` with probability `w_k^2`,
where `w` is the principal eigenvector of the `(l + 1) x (l + 1)` DQI matrix `A` with
`A[k, k] = k (q - 2r) / sqrt(r (q - r))` and `A[k - 1, k] = sqrt(k (m - k + 1))` for `q = 2^b`
and `r = |F_i|` (`default_num_accepted_values(b)`), then picks `k` uniform positions in `0..m-1`
with uniform nonzero values in `GF(2^b)` and uniform independent `M_j in GF(2^b)`.

Shots are drawn `batch_size` at a time from `numpy.random.default_rng(seed)`, where `seed` is
derived from the SHA-256 of the circuit's `.kmb` binary representation (merged with `--salt` when
given) unless `--seed` is passed. The same `seed` also seeds `HMR` and `R` outcomes in
`km.Simulator`, so verification and per-shot operation counts (`T` = mean Toffoli-like gates per
shot) are deterministic. `num_shots` must be a multiple of `batch_size`.

Usage:
    python dqi/verify_submission_dqi.py submission.kmb [--m 4095] [--n 70] [--degree 12] [--r 2016] [--log2-delta -128] [--salt STR]
"""

from __future__ import annotations

import argparse
import concurrent.futures
import dataclasses
import hashlib
import io
import json
import math
import multiprocessing as mp
import os
import sys
from typing import Any, Sequence

import numpy as np

import kickmix as km

DEFAULT_M = 4095
DEFAULT_N = 70
DEFAULT_DEGREE = 12
DEFAULT_R = 2016  # Bent-function support size (2^12 - 2^6) // 2 for degree=12.
DEFAULT_NUM_SHOTS = 400 * 256  # 102,400 shots.
DEFAULT_BATCH_SIZE = 256
DEFAULT_LOG2_DELTA = -128.0  # log2(delta) for Clopper-Pearson confidence 1 - 2^log2_delta.
DEFAULT_MAX_WORKERS = 4


# Problem specification.


@dataclasses.dataclass(frozen=True)
class ProblemSpecDQI:
    """Specification of the Benchmark II problem instance."""
    m: int
    n: int
    degree: int
    r: int
    num_shots: int

    @property
    def max_errors(self) -> int:
        """Maximum number of correctable errors `l = n // 2`."""
        return self.n // 2

    @property
    def q(self) -> int:
        """Field size `q = 2^degree`."""
        return 1 << self.degree

    @classmethod
    def benchmark_instance(
        cls,
        *,
        m: int = DEFAULT_M,
        n: int = DEFAULT_N,
        degree: int = DEFAULT_DEGREE,
        r: int | None = None,
        num_shots: int = DEFAULT_NUM_SHOTS,
    ) -> ProblemSpecDQI:
        """Returns the default competition benchmark instance."""
        return cls(
            m=m,
            n=n,
            degree=degree,
            r=default_num_accepted_values(degree) if r is None else r,
            num_shots=num_shots,
        )


# Field and distribution helpers.


class FieldTables:
    """Precomputed log and antilog tables over `GF(2^b)`."""

    def __init__(self, field: km.GF2Field):
        self.degree = field.degree
        self.order = (1 << self.degree) - 1
        primitive = field.primitive_element
        self.antilog = np.array([field.pow(primitive, k) for k in range(self.order)], dtype=np.int64)
        if len(set(self.antilog.tolist())) != self.order:
            raise ValueError(
                f'Element {primitive} is not primitive in GF(2^{self.degree}) '
                f'(generated {len(set(self.antilog.tolist()))} of {self.order} nonzero elements).'
            )
        self.log = np.zeros(1 << self.degree, dtype=np.int64)
        self.log[self.antilog] = np.arange(self.order)


def default_num_accepted_values(degree: int) -> int:
    """Default `r = |F_i| = (2^b - isqrt(2^b)) // 2` (bent-function support size, 2016 for b=12)."""
    q = 1 << degree
    return max(1, (q - math.isqrt(q)) // 2)


def repetition_overhead(eps: float) -> float:
    """Repetition factor `R(eps) = ln(2) / -ln(1/2 + 2 * sqrt(eps))` for `0 <= eps < 1/16`."""
    if not 0.0 <= eps < 1 / 16:
        raise ValueError(f'Effective error rate eps must be in [0, 1/16), got {eps}.')
    if eps == 0.0:
        return 1.0
    return math.log(2.0) / -math.log(0.5 + 2.0 * math.sqrt(eps))


def clopper_pearson_upper_bound(
    k: int, n: int, log2_delta: float = DEFAULT_LOG2_DELTA
) -> float:
    """One-sided Clopper-Pearson upper bound `eps_plus` at confidence `1 - 2^log2_delta`."""
    if n <= 0 or not (0 <= k <= n) or not (math.isfinite(log2_delta) and log2_delta <= 0.0):
        raise ValueError(
            f'Expected 0 <= k <= n, n > 0, and finite log2_delta <= 0, '
            f'got k={k}, n={n}, log2_delta={log2_delta}.'
        )
    if k == n or log2_delta == 0.0:
        return 1.0 if k == n else k / n
    log_delta = log2_delta * math.log(2.0)
    if k == 0:
        return -math.expm1(log_delta / n)
    j = np.arange(k + 1, dtype=np.float64)
    log_comb = np.r_[0.0, np.cumsum(np.log(n - j[1:] + 1.0) - np.log(j[1:]))]

    def log_tail(p: float) -> float:
        terms = log_comb + j * math.log(p) + (n - j) * math.log1p(-p)
        m = float(terms.max())
        return m + math.log(float(np.exp(terms - m).sum()))

    lo = k / n if log_tail(k / n) >= log_delta else 0.0
    hi = 1.0
    for _ in range(64):
        mid = 0.5 * (lo + hi)
        if mid == lo or mid == hi:
            break
        if log_tail(mid) > log_delta:
            lo = mid
        else:
            hi = mid
    return hi


def optimal_dqi_weights(m: int, max_errors: int, degree: int, r: int) -> np.ndarray:
    """Principal unit eigenvector `w_0..w_l` of the DQI tridiagonal matrix (arXiv:2408.08292, Lemma 9.2)."""
    q = 1 << degree
    if not (0 <= max_errors <= m and 0 < r < q):
        raise ValueError(f'Invalid (max_errors={max_errors}, r={r}) for m={m}, q={q}.')
    k = np.arange(max_errors + 1, dtype=np.float64)
    off = np.sqrt(k[1:] * (m - k[1:] + 1))
    d = (q - 2 * r) / math.sqrt(r * (q - r))
    _, vecs = np.linalg.eigh(np.diag(k * d) + np.diag(off, 1) + np.diag(off, -1))
    w = np.abs(vecs[:, -1])
    return w / np.linalg.norm(w)


def sample_error(m: int, max_value: int, weight_probs: Sequence[float],
                 rng: np.random.Generator) -> dict[int, int]:
    """Samples an error word `position -> value` from the DQI error distribution."""
    k = int(rng.choice(len(weight_probs), p=weight_probs))
    positions = rng.choice(m, size=k, replace=False).tolist()
    values = rng.integers(1, max_value, size=k, endpoint=True).tolist()
    return dict(zip(positions, values))


def to_bits(values: np.ndarray, degree: int) -> np.ndarray:
    """Unpacks `(batch, num_regs)` field elements into `(num_regs * degree, batch)` booleans."""
    bits = (values[:, :, None] >> np.arange(degree)) & 1 == 1
    return bits.transpose(1, 2, 0).reshape(-1, len(values))


# Register validation.


def validate_registers(
    circuit: km.Circuit, spec: ProblemSpecDQI
) -> tuple[list[Any], list[Any], km.array]:
    """Validates register names, types, widths, and disjointness."""
    registers = circuit.register_data
    s_names = [f'S{i}' for i in range(spec.n)]
    e_names = [f'E{j}' for j in range(spec.m)]
    if len(registers) != circuit.num_registers or set(registers) != set(s_names) | set(e_names):
        raise ValueError('Registers must be exactly S0..S{n-1} and E0..E{m-1}.')

    def collect(names: list[str], kind: type, label: str) -> list:
        out = []
        for name in names:
            reg = list(registers[name])
            if len(reg) != spec.degree or not all(isinstance(x, kind) for x in reg):
                raise ValueError(f'Register {name!r} must be {spec.degree} {label}, got {len(reg)}.')
            out.extend(reg)
        if len(set(out)) != len(out):
            raise ValueError(f'{label} registers must not overlap.')
        return out

    syndrome_qubits = collect(s_names, km.q, 'qubits')
    mbuc_bits = collect(e_names, km.b, 'classical bits')
    syndrome_set = set(syndrome_qubits)
    ancilla_qubits = km.array([km.q(k) for k in range(circuit.num_qubits) if km.q(k) not in syndrome_set])
    return syndrome_qubits, mbuc_bits, ancilla_qubits


# Shot sampling.


def sample_shots(
    spec: ProblemSpecDQI,
    tables: FieldTables,
    rng: np.random.Generator,
    num_shots: int,
    weight_probs: Sequence[float] | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Returns `(syndromes, mbuc, phases)` for `num_shots` DQI test cases drawn from `rng`."""
    if weight_probs is None:
        weight_probs = optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    max_value = (1 << tables.degree) - 1
    weights = rng.choice(len(weight_probs), size=num_shots, p=weight_probs)
    mbuc = rng.integers(0, max_value, size=(num_shots, spec.m), endpoint=True, dtype=np.int64)
    syndromes = np.zeros((num_shots, spec.n), dtype=np.int64)
    phases = np.zeros(num_shots, dtype=bool)
    rows = np.arange(1, spec.n + 1, dtype=np.int64)[:, None]

    for shot in np.flatnonzero(weights):
        k = int(weights[shot])
        pos = rng.choice(spec.m, size=k, replace=False)
        vals = rng.integers(1, max_value, size=k, endpoint=True, dtype=np.int64)
        exps = (tables.log[vals][None, :] + rows * pos[None, :]) % tables.order
        syndromes[shot] = np.bitwise_xor.reduce(tables.antilog[exps], axis=1)
        phases[shot] = sum(int(x).bit_count() for x in vals & mbuc[shot, pos]) & 1 == 1
    return syndromes, mbuc, phases


# Simulation and verification.


def _validate_inputs(
    spec: ProblemSpecDQI,
    batch_size: int,
    log2_delta: float,
    shots: tuple[np.ndarray, np.ndarray, np.ndarray] | None,
) -> int:
    """Validates `spec`, `batch_size`, `log2_delta`, and `shots`, returning the total `num_shots`."""
    if not (1 <= spec.degree and 2 <= spec.n < spec.m <= (1 << spec.degree) - 1):
        raise ValueError(
            f'Expected 1 <= degree and 2 <= n < m <= 2^degree - 1, '
            f'got m={spec.m}, n={spec.n}, degree={spec.degree}.'
        )
    if batch_size <= 0:
        raise ValueError(f'batch_size must be positive, got {batch_size}.')
    if not (math.isfinite(log2_delta) and log2_delta <= 0.0):
        raise ValueError(f'Expected finite log2_delta <= 0, got {log2_delta}.')
    num_shots = spec.num_shots if shots is None else len(shots[0])
    if num_shots <= 0 or num_shots % batch_size:
        raise ValueError(f'num_shots must be a positive multiple of batch_size={batch_size}, got {num_shots}.')
    if shots is not None and not (
            shots[0].shape == (num_shots, spec.n)
            and shots[1].shape == (num_shots, spec.m)
            and shots[2].shape == (num_shots,)):
        raise ValueError('shots must be (syndromes[N, n], mbuc[N, m], phases[N]).')
    return num_shots


def _circuit_sha256(circuit: km.Circuit) -> str:
    """Returns the SHA-256 hex digest of the canonical `.kmb` serialization of `circuit`."""
    buf = io.BytesIO()
    circuit.to_file(buf, format='kmb')
    return hashlib.sha256(buf.getvalue()).hexdigest()


def _initial_seed(circuit_hash: str, salt: str) -> int:
    """Computes the initial RNG seed from `circuit_hash` and optional `salt`."""
    if not salt:
        return int(circuit_hash, 16)
    return int(hashlib.sha256(f'{circuit_hash}{salt}'.encode('utf-8')).hexdigest(), 16)


_WORKER_FN = None


def _call_worker(task):
    return _WORKER_FN(task)


def _run_parallel(fn, tasks: list, max_workers: int | None) -> list:
    global _WORKER_FN
    if max_workers is not None and max_workers <= 0:
        raise ValueError(f'max_workers must be positive, got {max_workers}.')
    cpus = getattr(os, 'process_cpu_count', os.cpu_count)() or 1
    workers = min(len(tasks), min(cpus, DEFAULT_MAX_WORKERS) if max_workers is None else max_workers)
    if workers <= 1 or 'fork' not in mp.get_all_start_methods():
        return [fn(t) for t in tasks]
    _WORKER_FN = fn
    try:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context('fork')) as pool:
            try:
                return list(pool.map(_call_worker, tasks))
            except Exception:
                pool.shutdown(wait=True, cancel_futures=True)
                raise
    finally:
        _WORKER_FN = None


def verify(
    circuit: km.Circuit,
    spec: ProblemSpecDQI,
    *,
    seed: int | None = None,
    salt: str = '',
    batch_size: int = DEFAULT_BATCH_SIZE,
    log2_delta: float = DEFAULT_LOG2_DELTA,
    max_workers: int | None = None,
    shots: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None,
) -> dict[str, Any]:
    """Verifies `circuit` on `spec.num_shots` DQI test cases (or pre-generated `shots`)."""
    num_shots = _validate_inputs(spec, batch_size, log2_delta, shots)

    circuit_stats = circuit.operation_statistics()
    if 'Z_POW' in circuit_stats:
        raise ValueError('Z_POW gates are not allowed in Benchmark II.')
    circuit_hash = _circuit_sha256(circuit)

    syndrome_qubits, mbuc_bits, ancilla_qubits = validate_registers(circuit, spec)
    syndrome_array, mbuc_array = km.array(syndrome_qubits), km.array(mbuc_bits)

    weight_probs = optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    tables = FieldTables(km.GF2Field(spec.degree))
    base_seed = _initial_seed(circuit_hash, salt) if seed is None else int(seed)

    def run_batch(task: tuple[int, int, int]) -> tuple[int, int, int, dict[str, int]]:
        start, rng_seed, sim_seed = task
        stop = start + batch_size
        if shots is None:
            rng = np.random.default_rng(rng_seed)
            syndromes, mbuc, phases = sample_shots(spec, tables, rng, batch_size, weight_probs)
        else:
            syndromes, mbuc, phases = (a[start:stop] for a in shots)

        sim = km.Simulator(
            batch_size=batch_size,
            debug_print=False,
            counting_operations=True,
            seed=sim_seed,
        )
        sim.use_same_registers_as(circuit)
        input_syndromes = to_bits(syndromes, spec.degree)
        sim.write_across_shots(syndrome_array, input_syndromes)
        sim.write_across_shots(mbuc_array, to_bits(mbuc, spec.degree))
        sim.do(circuit)

        phase_flipped = sim.read_phase_flipped_across_shots()
        reg_diff = sim.read_across_shots(syndrome_array) ^ input_syndromes
        junk = (
            sim.read_across_shots(ancilla_qubits)
            if len(ancilla_qubits)
            else np.zeros((0, batch_size), dtype=bool)
        )

        val_err = reg_diff.any(axis=0) | junk.any(axis=0)
        phase_err = (phase_flipped ^ phases) & ~val_err
        stats = sim.operation_statistics()
        return int(val_err.sum()), int(phase_err.sum()), int(stats.num_toffoli_like), dict(stats)

    starts = range(0, num_shots, batch_size)
    seeds = np.random.SeedSequence(base_seed, pool_size=8).generate_state(8 * len(starts), dtype=np.uint64).reshape(-1, 2, 4)
    tasks = [(s, int.from_bytes(seeds[i, 0], 'little'), int.from_bytes(seeds[i, 1], 'little')) for i, s in enumerate(starts)]
    results = _run_parallel(run_batch, tasks, max_workers)

    value_errors = sum(r[0] for r in results)
    phase_errors = sum(r[1] for r in results)
    shot_operation_counts: dict[str, int] = {}
    for _, _, _, op_counts in results:
        for op, count in op_counts.items():
            shot_operation_counts[op] = shot_operation_counts.get(op, 0) + count

    total_errors = value_errors + phase_errors
    eps_hat = total_errors / num_shots
    eps_plus = clopper_pearson_upper_bound(total_errors, num_shots, log2_delta=log2_delta)
    if eps_plus >= 1 / 16:
        raise AssertionError(
            f'Effective error rate {eps_plus:.4f} >= 1/16 at log2_delta={log2_delta} '
            f'(empirical={eps_hat:.4f}, value_errors={value_errors}/{num_shots}, '
            f'phase_errors={phase_errors}/{num_shots})'
        )
    rep_factor = repetition_overhead(eps_plus)
    toffolis = sum(r[2] for r in results) / num_shots
    num_qubits = circuit.num_qubits
    return {
        'status': 'PASS',
        'score': rep_factor * (num_qubits ** 2) * toffolis,
        'm': spec.m,
        'n': spec.n,
        'degree': spec.degree,
        'r': spec.r,
        'verified_shots': num_shots,
        'value_errors': value_errors,
        'phase_errors': phase_errors,
        'empirical_error_rate': eps_hat,
        'effective_error_rate': eps_plus,
        'log2_delta': log2_delta,
        'repetition_factor': rep_factor,
        'mean_error_weight': float(np.arange(len(weight_probs)) @ weight_probs),
        'toffoli_count': toffolis,
        'max_toffoli_count': circuit.operation_statistics().num_toffoli_like,
        'reaction_depth': circuit.reaction_depth(),
        'num_ops': len(circuit),
        'shot_operation_counts': shot_operation_counts,
        'num_qubits': num_qubits,
        'num_bits': circuit.num_bits,
        'circuit_sha256': circuit_hash,
    }


# CLI.


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('circuit_file', help='Path to a submitted .kmb or .kmx circuit file.')
    parser.add_argument('--format', choices=('auto', 'kmb', 'kmx'), default='auto',
                        help="Input circuit file format (default: 'auto', auto-detects .kmb or .kmx).")
    parser.add_argument('--m', type=int, default=DEFAULT_M, help=f'Codeword length (default: {DEFAULT_M}).')
    parser.add_argument('--n', type=int, default=DEFAULT_N, help=f'Number of syndromes (default: {DEFAULT_N}).')
    parser.add_argument('--degree', type=int, default=DEFAULT_DEGREE,
                        help=f'Field degree b for GF(2^b) (default: {DEFAULT_DEGREE}).')
    parser.add_argument('--r', type=int, default=None,
                        help=f'Accepted values per constraint |F_i| (default: {DEFAULT_R}).')
    parser.add_argument('--num-shots', type=int, default=DEFAULT_NUM_SHOTS,
                        help=f'Number of verification shots; must be a multiple of --batch-size '
                             f'(default: {DEFAULT_NUM_SHOTS}).')
    parser.add_argument('--batch-size', type=int, default=DEFAULT_BATCH_SIZE,
                        help=f'Simulator batch size (default: {DEFAULT_BATCH_SIZE}).')
    parser.add_argument('--log2-delta', type=float, default=DEFAULT_LOG2_DELTA,
                        help=f'Base-2 log of Clopper-Pearson delta (confidence 1 - 2^log2_delta; '
                             f'default: {DEFAULT_LOG2_DELTA}).')
    parser.add_argument('--salt', type=str, default='',
                        help='Optional salt merged with circuit_sha256 to derive the initial seed (default: empty).')
    parser.add_argument('--seed', type=int, default=None,
                        help='Explicit RNG seed overriding circuit_sha256 and --salt.')
    parser.add_argument('--max-workers', type=int, default=DEFAULT_MAX_WORKERS,
                        help=f'Maximum worker processes (default: {DEFAULT_MAX_WORKERS}, matching 4-core / 30 GB '
                             f'Kaggle notebooks; each worker needs ~6 GB of RAM for the reference decoder).')
    args = parser.parse_args()

    r = default_num_accepted_values(args.degree) if args.r is None else args.r
    spec = ProblemSpecDQI(
        m=args.m,
        n=args.n,
        degree=args.degree,
        r=r,
        num_shots=args.num_shots,
    )
    try:
        summary = verify(
            km.Circuit.from_file(args.circuit_file, format=args.format),
            spec,
            seed=args.seed,
            salt=args.salt,
            batch_size=args.batch_size,
            log2_delta=args.log2_delta,
            max_workers=args.max_workers,
        )
    except (AssertionError, ValueError, RuntimeError, OSError) as ex:
        print(json.dumps({'status': 'FAIL', 'error': str(ex)}, indent=2))
        sys.exit(1)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()

```

### `invsqrt/__init__.py`
```python
"""Benchmark I: pairwise Coulomb phasing by `beta / sqrt(x)` (arXiv:2308.12352)."""

```

### `invsqrt/nr_reference_circuit.py`
```python
"""Reference Newton-Raphson circuit for Benchmark I (see `verify_submission_invsqrt.py`).

Implements the three-step algorithm of the paper with kickmix arithmetic, for `beta = 1`:

1. Normalize. Count the leading zero *pairs* `s` of `x` into a unary register and shift
   `x` in place to `x_norm = x 2^(2s)`, so that `M = x_norm / 2^(2 n_p)` lies in `[1, 4)`
   and `1 / sqrt(x) = 2^(s - n_p) / sqrt(M)`.
2. Initial guess. `y0 ~ 1 / sqrt(M)` from one of four cubic polynomials, chosen by the top
   three bits of `x_norm` (coefficients loaded by a Clifford network from two AND bits),
   evaluated by Horner's rule on `delta = M - {1, 1.5, 2, 3}` with column-truncated
   multipliers: `r1 = c2 - T(c3 delta)`, `r2 = c1 - T(r1 delta)`, `y0 = c0 - T(r2 delta)`.
3. Newton-Raphson. `p = T(y0 (3 - T(M T(y0^2)))) = 2 / sqrt(M)`, then de-normalize with
   a unary-controlled shift: `y1 = p 2^s`, so `y1 / 2^F = 1 / sqrt(x)` with
   `F = wp + n_p + 1` fractional bits of a turn.

`y1` is then used to phase with one `Z_POW` per bit and steps 1-3 are uncomputed in
reverse. `T(.)` drops every partial-product bit below the output register's least
significant bit, so all arithmetic is exactly reproduced by `fixed_point_model`, which
the tests compare against the simulated circuit and which `main` uses to report the
worst-case relative error over the whole domain.

Usage:
    python invsqrt/nr_reference_circuit.py nr.kmb [--n-p 10] [--format kmb|kmx]
"""

from __future__ import annotations

import argparse
import dataclasses
import math
from fractions import Fraction

import kickmix as km
import numpy as np

# Cubic coefficients of the paper for 1/sqrt(x) on [1, 1.5] (`A`, around 1) and
# [1.5, 2] (`B`, around 1.5), with alternating signs supplied by the circuit.
POLY_A = (0.99994132489119882162, 0.49609891915903542303, 0.33261112772430493331, 0.14876762006038398086)
POLY_B = (0.81648515205385221995, 0.27136515484240234115, 0.12756148214815175348, 0.044753028579153842218)


@dataclasses.dataclass(frozen=True)
class Precision:
    """Fractional bit widths of the pipeline's registers.

    The defaults were tuned with `fixed_point_model` for `n_p = 10`: worst case relative
    error `2.84e-8` (`2^-24` is `5.96e-8`) at ~3.9k Toffolis per direction.
    """
    delta_bits: int = 14  # Bits of `delta = M - {1, 1.5, 2, 3}` used by the Horner multipliers (M has 2 n_p).
    coef_bits: int = 17  # Coefficients and Horner intermediates `r1`, `r2`, `y0`.
    square_bits: int = 28  # `y0^2`.
    product_bits: int = 28  # `M y0^2` and `3 - M y0^2` (plus two integer bits).
    result_bits: int = 29  # `p = y0 (3 - M y0^2)` (plus one integer bit).

    def coefficient_table(self) -> list[list[int]]:
        """`table[case][j]` = coefficient magnitude `j` for interval `case`, times `2^coef_bits`.

        Cases are `[1, 1.5)`, `[1.5, 2)`, `[2, 3)`, `[3, 4)`; the last two reuse the
        polynomials on `M / 2` with `delta` left unscaled, which divides coefficient `j` by
        `2^j sqrt(2)`. Coefficients are rounded to nearest.
        """
        cases = [POLY_A, POLY_B,
                 [a / (2**j * math.sqrt(2)) for j, a in enumerate(POLY_A)],
                 [b / (2**j * math.sqrt(2)) for j, b in enumerate(POLY_B)]]
        return [[round(c * 2**self.coef_bits) for c in case] for case in cases]

    def output_bits(self, n_p: int) -> int:
        return self.result_bits + n_p + 1


# Classical model.


def fixed_point_model(n_p: int, prec: Precision, xs: np.ndarray) -> np.ndarray:
    """`y1` as computed by `build_nr_circuit` for each `x` in `xs` (`1 <= x < 2^(2 n_p + 2)`).

    `y1 / 2^prec.output_bits(n_p)` approximates `1 / sqrt(x)`. Raises if an intermediate
    would overflow its register, which the circuit would silently wrap.
    """
    width, d, wc, wsq, wz, wp = 2 * n_p + 2, *dataclasses.astuple(prec)
    xs = np.asarray(xs, dtype=np.int64)
    if not ((1 <= xs) & (xs < 2**width)).all():
        raise ValueError('x must lie in [1, 2^(width - 1)).')

    def bit(v: np.ndarray, i: int) -> np.ndarray:
        return (v >> i) & 1

    def product(rows: list[tuple[np.ndarray, int]], operand: np.ndarray, out_bits: int,
                operand_bits: int, limit: int) -> np.ndarray:
        """`T(sum_rows ctl 2^weight operand)` in units of `2^-out_bits`, checked `< 2^limit`."""
        acc = np.zeros_like(xs)
        for ctl, weight in rows:
            e = out_bits - operand_bits + weight
            acc += ctl * (operand << e if e >= 0 else operand >> -e)
        if (acc >= 2**limit).any():
            raise OverflowError('Intermediate register overflow.')
        return acc

    # 1. Normalize: s leading zero pairs, M = x_norm / 2^(width - 2) in [1, 4).
    s = (width - (np.floor(np.log2(xs)).astype(np.int64) + 1)) // 2
    x_norm = xs << (2 * s)
    top, second, third = bit(x_norm, width - 1), bit(x_norm, width - 2), bit(x_norm, width - 3)

    # 2. Initial guess: coefficients by case, delta bits of weight 2^-m for m = 1..d.
    table = np.array(prec.coefficient_table(), dtype=np.int64)
    c0, c1, c2, c3 = (table[np.where(top == 0, third, 2 + second), j] for j in range(4))
    delta = [(top & third, -1)] + [(bit(x_norm, width - 2 - m), -m) for m in range(2, min(d, width - 2) + 1)]
    y0, mult = c0, c3
    for acc in (c2, c1, c0):  # r1, r2, y0.
        y0 = mult = acc - product(delta, mult, wc, wc, wc)
        if ((y0 <= 0) | (y0 >= 2**wc)).any():
            raise OverflowError('Horner intermediate does not fit its register.')

    # 3. Newton-Raphson: y0^2 as diagonal bits plus doubled cross terms.
    y = {k: bit(y0, wc - k) for k in range(1, wc + 1)}  # Bit of weight 2^-k.
    square = np.zeros_like(xs)
    for k in range(1, wc + 1):
        if 2 * k <= wsq:
            square += y[k] << (wsq - 2 * k)
        for l in range(k + 1, wc + 1):
            if k + l - 1 <= wsq:
                square += (y[k] & y[l]) << (wsq - (k + l - 1))
    m_rows = [(bit(x_norm, i), i - width + 2) for i in range(width)]
    z = product(m_rows, square, wz, wsq, wz + 2)
    correction = (3 << wz) - z
    p = product([(y[k], -k) for k in range(1, wc + 1)], correction, wp, wz, wp + 1)
    return p << s


def relative_error(n_p: int, prec: Precision, xs: np.ndarray) -> np.ndarray:
    """`|y1 / 2^F - 1 / sqrt(x)| sqrt(x)` of the model for each `x` in `xs`."""
    exact = 1 / np.sqrt(np.asarray(xs, dtype=np.float64))
    approx = fixed_point_model(n_p, prec, xs) / 2.0**prec.output_bits(n_p)
    return np.abs(approx - exact) / exact


# Circuit construction. Each stage takes `inverse` and emits its own uncomputation:
# additions become subtractions, `init_and` becomes `del_and` (free), and the steps whose
# order matters run backwards.


def _and(builder: km.CircuitBuilder, inverse: bool, control1: km.q | km.array,
         control2: km.q | km.array, target: km.q | km.array) -> None:
    if inverse:
        builder.del_and(control1, control2, target)
    else:
        builder.init_and(control1, control2, target)


def _add_row(builder: km.CircuitBuilder, inverse: bool, control: km.q,
             terms: list[tuple[km.q, int]], target: km.array, scratch: km.array,
             subtract: bool = False) -> None:
    """`target += control * sum(2^index source)` for `(source, index)` in `terms`.

    ANDs `control` with the sources into `scratch` (aligned with `target`), adds the
    scratch slice from the lowest index up (its higher bits are clean), and uncomputes the
    ANDs by measurement.
    """
    sources = km.array([q for q, _ in terms])
    products = km.array([scratch[i] for _, i in terms])
    low = min(i for _, i in terms)
    builder.init_and(control, sources, products)
    if subtract != inverse:
        builder.isub(scratch[low:len(target)], target=target[low:])
    else:
        builder.iadd(scratch[low:len(target)], target=target[low:])
    builder.del_and(control, sources, products)


def _flag_zero_pair(builder: km.CircuitBuilder, inverse: bool, x: km.array, flag: km.q) -> None:
    """`flag := top pair of x == 00`."""
    top_pair = x[-2:]
    builder.x(top_pair)
    _and(builder, inverse, top_pair[0], top_pair[1], flag)
    builder.x(top_pair)


def _normalize(builder: km.CircuitBuilder, inverse: bool, x: km.array, flags: km.array) -> None:
    """`x := x 2^(2s)`, with `flags` the unary count `s` of leading zero pairs.

    Flag k is set iff the top pair is zero after k shifts (then the k lowest pairs are
    already zero), in which case the live even and odd bit lanes each rotate left by one.
    """
    for k in (reversed(range(len(flags))) if inverse else range(len(flags))):
        lanes = (x[2 * k::2], x[2 * k + 1::2])
        if inverse:
            for lane in lanes:
                builder.right_rotate(lane, 1, control=flags[k])
            _flag_zero_pair(builder, inverse, x, flags[k])
        else:
            _flag_zero_pair(builder, inverse, x, flags[k])
            for lane in lanes:
                builder.left_rotate(lane, 1, control=flags[k])


def _select_interval(builder: km.CircuitBuilder, inverse: bool, x: km.array, selectors: km.array) -> None:
    """`selectors := (t_a, t_b, half) = (!top & third, top & second, top & third)`.

    `t_a` and `t_b` select the coefficient set; `half` is the 1/2 bit of `delta`.
    """
    width = len(x)
    top, second, third = x[width - 1], x[width - 2], x[width - 3]
    builder.x(top)
    _and(builder, inverse, top, third, selectors[0])
    builder.x(top)
    _and(builder, inverse, top, km.array([second, third]), selectors[1:])


def _load_coefficients(builder: km.CircuitBuilder, prec: Precision, x: km.array,
                       selectors: km.array, coefs: list[km.array]) -> None:
    """XORs the coefficients of the interval selected by `(top, t_a, t_b)` into `coefs`.

    Clifford, and its own inverse.
    """
    top, t_a, t_b = x[len(x) - 1], selectors[0], selectors[1]
    table = prec.coefficient_table()
    for j, reg in enumerate(coefs):
        for control, value in ((True, table[0][j]), (top, table[0][j] ^ table[2][j]),
                               (t_a, table[0][j] ^ table[1][j]), (t_b, table[2][j] ^ table[3][j])):
            builder.gf2_iadd(value, target=reg, control=control)


def _horner(builder: km.CircuitBuilder, inverse: bool, prec: Precision, x: km.array,
            selectors: km.array, coefs: list[km.array], scratch: km.array) -> None:
    """`c2 -= T(c3 delta)`, `c1 -= T(c2 delta)`, `c0 -= T(c1 delta)`, leaving `y0` in `c0`."""
    width, wc = len(x), len(coefs[0])
    delta = [(selectors[2], 1)]  # (qubit, m) with weight 2^-m: the half bit, then bits of M.
    delta += [(x[width - 2 - m], m) for m in range(2, min(prec.delta_bits, width - 2) + 1)]
    c0, c1, c2, c3 = coefs
    steps = ((c2, c3), (c1, c2), (c0, c1))
    horner_step = builder.mark('horner_step')
    for acc, mult in (reversed(steps) if inverse else steps):
        with horner_step:
            for control, m in delta:
                _add_row(builder, inverse, control, [(mult[i], i - m) for i in range(m, wc)], acc,
                         scratch, subtract=True)


def _square(builder: km.CircuitBuilder, inverse: bool, y0: km.array, square: km.array,
            scratch: km.array) -> None:
    """`square := T(y0^2)`: diagonal bits by CNOT into the clean register, cross terms doubled."""
    wc, wsq = len(y0), len(square)
    y = {k: y0[wc - k] for k in range(1, wc + 1)}  # Bit of weight 2^-k.
    diagonal = [k for k in range(1, wc + 1) if 2 * k <= wsq]
    controls = km.array([y[k] for k in diagonal])
    targets = km.array([square[wsq - 2 * k] for k in diagonal])
    if not inverse:
        builder.cx(controls, targets)
    for k in range(1, wc + 1):
        terms = [(y[l], wsq - (k + l - 1)) for l in range(k + 1, wc + 1) if k + l - 1 <= wsq]
        if terms:
            _add_row(builder, inverse, y[k], terms, square, scratch)
    if inverse:
        builder.cx(controls, targets)


def _multiply_m(builder: km.CircuitBuilder, inverse: bool, x: km.array, square: km.array,
                z: km.array, scratch: km.array) -> None:
    """`z := T(M square)`, where bit i of `x_norm` has weight `2^(i - width + 2)` in `M`."""
    width, wsq, wz = len(x), len(square), len(z) - 2
    for i in range(width):
        e = wz - wsq + i - width + 2
        _add_row(builder, inverse, x[i], [(square[j], j + e) for j in range(max(0, -e), wsq)], z, scratch)


def _correct(builder: km.CircuitBuilder, inverse: bool, z: km.array) -> None:
    """`z := 3 - z`, in two's complement."""
    constant = (3 << (len(z) - 2)) + 1
    if inverse:
        builder.isub(constant, target=z)
        builder.x(z)
    else:
        builder.x(z)
        builder.iadd(constant, target=z)


def _multiply_y0(builder: km.CircuitBuilder, inverse: bool, y0: km.array, z: km.array,
                 p: km.array, scratch: km.array) -> None:
    """`p := T(y0 z)`."""
    wc, wz, wp = len(y0), len(z) - 2, len(p) - 1
    for k in range(1, wc + 1):  # Bit of weight 2^-k.
        e = wp - wz - k
        _add_row(builder, inverse, y0[wc - k], [(z[j], j + e) for j in range(max(0, -e), wz + 2)], p, scratch)


def _denormalize(builder: km.CircuitBuilder, inverse: bool, flags: km.array, y1: km.array) -> None:
    """`y1 := y1 2^s`, one unary-controlled shift per flag."""
    wp = len(y1) - len(flags) - 1
    for k in (reversed(range(len(flags))) if inverse else range(len(flags))):
        lane = y1[k:k + wp + 2]
        if inverse:
            builder.right_rotate(lane, 1, control=flags[k])
        else:
            builder.left_rotate(lane, 1, control=flags[k])


def _compute_y1(builder: km.CircuitBuilder, inverse: bool, prec: Precision, x: km.array,
                flags: km.array, selectors: km.array, coefs: list[km.array], square: km.array,
                z: km.array, y1: km.array, scratch: km.array) -> None:
    """Computes `y1 = 2^F / sqrt(x)` from `x` (`x` ends holding `x_norm`), or uncomputes it."""
    y0, p = coefs[0], y1[:len(y1) - len(flags)]
    with builder.mark('uncompute_y1' if inverse else 'compute_y1'):
        if inverse:
            with builder.mark('denormalize'):
                _denormalize(builder, inverse, flags, y1)
            with builder.mark('multiply_y0'):
                _multiply_y0(builder, inverse, y0, z, p, scratch)
            with builder.mark('correct'):
                _correct(builder, inverse, z)
            with builder.mark('multiply_m'):
                _multiply_m(builder, inverse, x, square, z, scratch)
            with builder.mark('square'):
                _square(builder, inverse, y0, square, scratch)
            with builder.mark('horner'):
                _horner(builder, inverse, prec, x, selectors, coefs, scratch)
            with builder.mark('load_coefficients'):
                _load_coefficients(builder, prec, x, selectors, coefs)
            with builder.mark('select_interval'):
                _select_interval(builder, inverse, x, selectors)
            with builder.mark('normalize'):
                _normalize(builder, inverse, x, flags)
        else:
            with builder.mark('normalize'):
                _normalize(builder, inverse, x, flags)
            with builder.mark('select_interval'):
                _select_interval(builder, inverse, x, selectors)
            with builder.mark('load_coefficients'):
                _load_coefficients(builder, prec, x, selectors, coefs)
            with builder.mark('horner'):
                _horner(builder, inverse, prec, x, selectors, coefs, scratch)
            with builder.mark('square'):
                _square(builder, inverse, y0, square, scratch)
            with builder.mark('multiply_m'):
                _multiply_m(builder, inverse, x, square, z, scratch)
            with builder.mark('correct'):
                _correct(builder, inverse, z)
            with builder.mark('multiply_y0'):
                _multiply_y0(builder, inverse, y0, z, p, scratch)
            with builder.mark('denormalize'):
                _denormalize(builder, inverse, flags, y1)


def _phase_by_bits(builder: km.CircuitBuilder, y: km.array) -> None:
    """Applies `y / 2^len(y)` turns via per-bit `Z_POW`."""
    f = len(y)
    with builder.mark('phase_by_bits'):
        for j in range(f):
            builder.z_pow(y[j], Fraction(2) ** (j - f + 1))  # 2^(j - f) turns.


def build_nr_circuit(n_p: int, *, prec: Precision = Precision(),
                     compute_only: bool = False) -> km.Circuit:
    """The reference circuit; `compute_only` stops after step 3 with `y1` named (for tests)."""
    if n_p < 1:
        raise ValueError(f'n_p must be positive, got {n_p}.')
    width = 2 * n_p + 2
    out_bits = prec.output_bits(n_p)
    builder = km.CircuitBuilder()

    def alloc(length: int, name: str) -> km.array:  # Named in compute_only mode, for tests.
        if compute_only:
            return builder.create_quantum_register(length, name=name)
        return builder.alloc_qubits(length)

    x = builder.create_quantum_register(width, name='x')
    y1, flags, selectors = alloc(out_bits, 'y1'), alloc(n_p, 'flags'), alloc(3, 'selectors')
    coefs = [alloc(prec.coef_bits, f'c{j}') for j in range(4)]
    square, z = alloc(prec.square_bits, 'square'), alloc(prec.product_bits + 2, 'z')
    scratch = alloc(max(prec.square_bits, prec.product_bits + 2, prec.result_bits + 1), 'scratch')
    registers = (x, flags, selectors, coefs, square, z, y1, scratch)
    _compute_y1(builder, False, prec, *registers)
    if not compute_only:
        _phase_by_bits(builder, y1)
        _compute_y1(builder, True, prec, *registers)
        for reg in (y1, flags, selectors, *coefs, square, z, scratch):
            builder.free(reg)
    return builder.finish_circuit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output', help='Path of the .kmb (or .kmx) file to write.')
    parser.add_argument('--n-p', type=int, default=10, help='Bits per momentum component (default: 10).')
    parser.add_argument('--format', choices=('kmb', 'kmx'), default='kmb',
                        help="Output circuit format: 'kmb' (binary, default) or 'kmx' (text).")
    args = parser.parse_args()

    max_x = 3 * (2**args.n_p - 2)**2
    prec = Precision()
    error = relative_error(args.n_p, prec, np.arange(1, max_x + 1))
    print(f'Model: max relative error 2^{math.log2(error.max()):.2f} at x={error.argmax() + 1} '
          f'(tolerance 2^-24).')
    circuit = build_nr_circuit(args.n_p, prec=prec)
    circuit.to_file(args.output, format=args.format)
    toffolis = circuit.operation_statistics().num_toffoli_like
    print(f'Wrote {args.output} ({args.format}): {toffolis:,} Toffolis, {circuit.num_qubits} qubits.')


if __name__ == '__main__':
    main()

```

### `invsqrt/verify_submission_invsqrt.py`
```python
"""Verifier for Benchmark I: phasing by `beta / sqrt(x)` (arXiv:2308.12352).

A submission is a kickmix circuit implementing, for every `x` in `[1, max_x]`,

    |x>|0...0>  ->  exp(2 pi i beta / sqrt(x)) |x>|0...0>

The benchmark instance has `n_p = 10` bits per momentum component: `x = |nu - nu'|^2` with
`max_x = 3 (2^n_p - 2)^2 = 3,133,452`, `width = 2 n_p + 2 = 22`, and `beta = 1`.

Registers:
    x               `width` qubits, little-endian. Must be restored.
`x` must consist of distinct qubits (not classical bits). All other qubits are scratch and
must return to |0>. No other registers are allowed.

Check: each shot is simulated from a basis state `|x>|0>`. `x` must be restored, scratch must
return to |0>, and the tracked phase `theta` (in turns) must be within
`tol(x) = 2^-24 * beta / sqrt(x)` of `beta / sqrt(x)` (mod 1). Phases are compared in 64-bit
fixed point (units of 2^-64 turns): rounding the tracked phase and the target moves the
pass/fail boundary by less than 2^-63 turns, a negligible fraction of `tol(max_x)` (which must
be at least 2^-48 turns).

Every `x` in `[1, max_x]` is run `shots_per_x` times (64 by default, 200M shots for the
benchmark instance), in passes over `x = 1..max_x`. Repeated shots of each `x` probe the seeded
outcomes of measurement-based uncomputation (`HMR` and `R`). `HMR` and `R` outcomes in
`km.Simulator` are seeded with the SHA-256 of the circuit's `.kmb` binary representation
(merged with `--salt` when given). Shots are simulated across CPU cores in batches of
`batch_size`.

Cost (counted across simulated shots in `km.Simulator`):
    Toffolis     Mean Toffoli-like (`CCX`, `CCZ`, `CSWAP`) gates executed per shot.
    Z_POW        Clifford angles are free, T angles cost 1 T, other angles cost
                 `0.56 log2(1/eps) + 5.3` T each (mixed fallback synthesis,
                 arXiv:2203.10064), with `eps` the synthesis error in operator norm up
                 to global phase. That allows a relative phase error of up to `2 eps`
                 radians per rotation. Synthesis error isn't simulated, so the
                 worst case `n_rot * 2 eps` must fit in the tolerance left over by the
                 simulated error, `2 pi min_x (tol(x) - |error(x)|)` radians. The
                 verifier uses the largest `eps` that fits, split evenly.
    C            Toffolis + T / 4.
    Q            `circuit.num_qubits`.
    score        Q * C.

Usage:
    python invsqrt/verify_submission_invsqrt.py submission.kmb [--shots-per-x N] [--salt STR] [--seed N]
"""

from __future__ import annotations

import argparse
import concurrent.futures
import dataclasses
import hashlib
import io
import json
import math
import multiprocessing as mp
import os
import sys
from fractions import Fraction

import numpy as np

import kickmix as km

T_PER_TOFFOLI = 4
ETA = 218  # Electrons in the benchmark system.
N_P = 10  # Bits per momentum component in the benchmark instance.
MASK64 = (1 << 64) - 1  # The check works in units of 2^-64 turns, as uint64 (mod 1 turn).
DEFAULT_BATCH_SIZE = 256
DEFAULT_SHOTS_PER_X = 64
BATCHES_PER_CHUNK = 64


# Problem specification.


@dataclasses.dataclass(frozen=True)
class ProblemSpecInvSqrt:
    """Specification of the Benchmark I problem instance."""
    width: int
    max_x: int
    beta: Fraction
    precision_bits: int
    shots_per_x: int
    system_qubits: int

    @classmethod
    def for_n_p(
        cls,
        n_p: int,
        *,
        beta: Fraction = Fraction(1),
        precision_bits: int = 24,
        shots_per_x: int = DEFAULT_SHOTS_PER_X,
        eta: int = ETA,
    ) -> ProblemSpecInvSqrt:
        """`x = |nu - nu'|^2` for momenta with components in `[-(2^(n_p-1) - 1), 2^(n_p-1) - 1]`,
        so `x <= 3 (2^n_p - 2)^2 < 2^(2 n_p + 2)`."""
        return cls(
            width=2 * n_p + 2,
            max_x=3 * (2**n_p - 2)**2,
            beta=beta,
            precision_bits=precision_bits,
            shots_per_x=shots_per_x,
            system_qubits=3 * eta * n_p,
        )

    @property
    def num_shots(self) -> int:
        return self.shots_per_x * self.max_x



# Mathematical and cost helpers.


def reference_values(spec: ProblemSpecInvSqrt, xs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """`target mod 1` and `tol(x)` for each `x` in `xs`.

    Both are uint64 in units of 2^-64 turns, and come exactly from
    `r = floor(2^65 |beta| / sqrt(x)) = isqrt(floor(2^130 beta^2 / x))`: the target is `r`
    rounded to nearest at bit 0, the tolerance is floored and capped at 1/2 turn. Costs ~1 us
    per `x`, so `verify` tabulates all `x` once.
    """
    p, q = spec.beta.numerator, spec.beta.denominator
    num, den, shift, sign = p * p << 130, q * q, spec.precision_bits + 1, 1 if p >= 0 else -1
    rs = [math.isqrt(num // (den * x)) for x in xs.tolist()]
    target = [sign * ((r + 1) >> 1) & MASK64 for r in rs]
    tol = ([min(r >> shift, 1 << 63) for r in rs] if shift >= 0
           else [min(r << -shift, 1 << 63) for r in rs])
    return np.array(target, dtype=np.uint64), np.array(tol, dtype=np.uint64)


def half_turns_to_units(half_turns: int | Fraction) -> int:
    """The nearest multiple of 2^-64 turns (mod 1 turn) to a phase in half turns."""
    n, d = half_turns.as_integer_ratio()
    return (((n << 64) // d + 1) >> 1) & MASK64


def z_pow_class(half_turns: Fraction) -> str:
    if half_turns % Fraction(1, 2) == 0:
        return 'clifford'
    if half_turns % Fraction(1, 4) == 0:
        return 't'
    return 'rotation'


def rotation_t_count(eps: float) -> float:
    return 0.56 * math.log2(1 / eps) + 5.3


def _circuit_sha256(circuit: km.Circuit) -> str:
    """Returns the SHA-256 hex digest of the canonical `.kmb` serialization of `circuit`."""
    buf = io.BytesIO()
    circuit.to_file(buf, format='kmb')
    return hashlib.sha256(buf.getvalue()).hexdigest()


def _initial_seed(circuit_hash: str, salt: str) -> int:
    """Computes the initial RNG seed from `circuit_hash` and optional `salt`."""
    if not salt:
        return int(circuit_hash, 16)
    return int(hashlib.sha256(f'{circuit_hash}{salt}'.encode('utf-8')).hexdigest(), 16)



def to_bits(values: np.ndarray, width: int) -> np.ndarray:
    return (values[None, :] >> np.arange(width, dtype=np.uint64)[:, None]) & 1 == 1


def from_bits(bits: np.ndarray) -> np.ndarray:
    return (bits.astype(np.uint64) << np.arange(len(bits), dtype=np.uint64)[:, None]).sum(axis=0)


# Register validation.


def validate_registers(circuit: km.Circuit, spec: ProblemSpecInvSqrt
                       ) -> tuple[km.array, km.array]:
    """Validates the register schema; returns the `x` and scratch qubits."""
    registers = circuit.register_data
    if len(registers) != circuit.num_registers or list(registers) != ['x']:
        raise ValueError(f'Invalid register schema: {list(registers)}')
    x_reg = list(registers['x'])
    for e in x_reg:
        if not isinstance(e, km.q):
            raise ValueError(f"Register 'x' must contain only qubits, but contains {e!r}.")
    if len(x_reg) != spec.width:
        raise ValueError(f'Expected {spec.width} x qubits, got {len(x_reg)}.')
    io = set(x_reg)
    if len(io) != len(x_reg):
        raise ValueError('The x register must consist of distinct qubits.')
    scratch = km.array([km.q(i) for i in range(circuit.num_qubits) if km.q(i) not in io])
    return km.array(x_reg), scratch


# Shot sampling.


def sample_shots(spec: ProblemSpecInvSqrt, start: int, stop: int) -> np.ndarray:
    """The inputs `x` of shots `start..stop-1`: shot `i` is `x = i mod max_x + 1`."""
    return (np.arange(start, stop, dtype=np.uint64) % np.uint64(spec.max_x)) + np.uint64(1)


# Simulation and verification.


_WORKER_FN = None


def _call_worker(task):
    return _WORKER_FN(task)


def _run_parallel(fn, tasks: list, max_workers: int | None) -> list:
    global _WORKER_FN
    if max_workers is not None and max_workers <= 0:
        raise ValueError(f'max_workers must be positive, got {max_workers}.')
    cpus = getattr(os, 'process_cpu_count', os.cpu_count)() or 1
    workers = min(len(tasks), cpus if max_workers is None else max_workers)
    if workers <= 1 or 'fork' not in mp.get_all_start_methods():
        return [fn(t) for t in tasks]
    _WORKER_FN = fn
    try:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context('fork')) as pool:
            try:
                return list(pool.map(_call_worker, tasks))
            except Exception:
                pool.shutdown(wait=True, cancel_futures=True)
                raise
    finally:
        _WORKER_FN = None


def verify(circuit: km.Circuit, spec: ProblemSpecInvSqrt, *, seed: int | None = None,
           salt: str = '', batch_size: int = DEFAULT_BATCH_SIZE,
           max_workers: int | None = None) -> dict:
    """Verifies `circuit` on `spec.shots_per_x` shots of every `x`; raises on failure.

    `batch_size` shots are simulated together; it doesn't affect which shots are run.
    """
    if spec.max_x <= 0 or spec.shots_per_x <= 0:
        raise ValueError(f'max_x and shots_per_x must be positive, got {spec.max_x} and {spec.shots_per_x}.')
    if batch_size <= 0:
        raise ValueError(f'batch_size must be positive, got {batch_size}.')
    num_shots = spec.num_shots
    if num_shots % batch_size:
        raise ValueError(f'num_shots must be a multiple of batch_size={batch_size}, got {num_shots}.')

    circuit_hash = _circuit_sha256(circuit)
    x_reg, scratch = validate_registers(circuit, spec)

    # Reference values for every x, indexed by x - 1.
    target, tol = reference_values(spec, np.arange(1, spec.max_x + 1, dtype=np.uint64))
    if spec.beta and tol[-1] < 1 << 16:
        raise ValueError('The tolerance is too small for 64-bit phase arithmetic.')
    base_seed = _initial_seed(circuit_hash, salt) if seed is None else int(seed)

    def run_chunk(task: tuple[int, int, int]) -> tuple[int, tuple[float, int], int, int, int]:
        chunk_start, chunk_stop, sim_seed = task
        sim = km.Simulator(
            batch_size=batch_size,
            debug_print=False,
            counting_operations=True,
            seed=sim_seed,
        )
        min_margin = 1 << 64
        worst = (-1.0, 0)
        for start in range(chunk_start, chunk_stop, batch_size):
            xs = sample_shots(spec, start, start + batch_size)
            sim.clear_for_shot()
            sim.write_across_shots(x_reg, to_bits(xs, spec.width))
            sim.do(circuit)

            if not np.array_equal(from_bits(sim.read_across_shots(x_reg)), xs):
                raise AssertionError('x was not restored.')
            if len(scratch):
                dirty = sim.read_across_shots(scratch).any(axis=1)
                if dirty.any():
                    raise AssertionError(
                        f'Scratch qubit {scratch[int(np.argmax(dirty))]} did not return to |0>.')

            # Tracked phase as uint64 in units of 2^-64 turns, so arithmetic is mod 1 turn.
            theta = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(batch_size)],
                             dtype=np.uint64)
            allowed = tol[xs - np.uint64(1)]
            error = (theta - target[xs - np.uint64(1)]).view(np.int64)  # In [-1/2, 1/2) turns.
            used = np.abs(error).view(np.uint64)  # |-2^63| wraps to -2^63, i.e. 2^63 as uint64.
            bad = np.flatnonzero(used > allowed)
            if len(bad):
                i = bad[0]
                raise AssertionError(f'x={xs[i]}: phase error {error[i] / 2**64:.3e} turns '
                                     f'exceeds tolerance {allowed[i] / 2**64:.3e}.')
            ratio = np.divide(used, allowed, out=np.zeros(batch_size), where=allowed > 0)
            min_margin = min(min_margin, int((allowed - used).min()))
            worst = max(worst, (float(ratio.max()), -int(xs[ratio == ratio.max()].min())))

        stats = sim.operation_statistics()
        return (
            min_margin,
            worst,
            int(stats.num_toffoli_like),
            int(stats.num_t_like),
            int(stats.num_z_pow(min_clifford_hierarchy_level=4)),
        )

    chunk_shots = BATCHES_PER_CHUNK * batch_size
    starts = range(0, num_shots, chunk_shots)
    seeds = np.random.SeedSequence(base_seed, pool_size=8).generate_state(4 * len(starts), dtype=np.uint64).reshape(-1, 4)
    tasks = [(s, min(s + chunk_shots, num_shots), int.from_bytes(seeds[i], 'little')) for i, s in enumerate(starts)]
    results = _run_parallel(run_chunk, tasks, max_workers)

    min_margin = min(r[0] for r in results)  # Smallest `tol(x) - |error|` seen, in units of 2^-64 turns.
    worst = max(r[1] for r in results)  # `(|error| / tol(x), -x)` of the worst shot.

    # Cost. Each rotation may add `2 eps` radians; `n_rot * 2 eps <= 2 pi min_margin`.
    toffoli_count = sum(r[2] for r in results) / num_shots
    t_base = sum(r[3] for r in results) / num_shots
    n_rot = sum(r[4] for r in results) / num_shots
    eps = math.pi * min_margin / 2**64 / n_rot if n_rot else None
    if n_rot and not eps > 0:
        raise AssertionError('No tolerance left for rotation synthesis error.')
    t_count = t_base + (n_rot * rotation_t_count(eps) if n_rot else 0)
    toffolis = toffoli_count + t_count / T_PER_TOFFOLI
    return {
        'status': 'PASS',
        'score': circuit.num_qubits * toffolis,
        'toffoli_equivalent': toffolis,
        'toffoli_count': toffoli_count,
        'max_toffoli_count': circuit.operation_statistics().num_toffoli_like,
        't_count': t_base,
        'rotation_count': n_rot,
        'rotation_eps': eps,
        'num_qubits': circuit.num_qubits,
        'reaction_depth': circuit.reaction_depth(),
        'num_ops': len(circuit),
        'verified_shots': num_shots,
        'worst_error_over_tolerance': worst[0],
        'worst_x': -worst[1],
        'circuit_sha256': circuit_hash,
    }


# CLI.


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('circuit_file', help='Path to a submitted .kmb or .kmx circuit file.')
    parser.add_argument('--format', choices=('auto', 'kmb', 'kmx'), default='auto',
                        help="Input circuit file format (default: 'auto', auto-detects .kmb or .kmx).")
    parser.add_argument('--n-p', type=int, default=N_P,
                        help=f'Bits per momentum component (default: {N_P}).')
    parser.add_argument('--beta', type=Fraction, default=Fraction(1),
                        help='Phase scaling factor beta (default: 1).')
    parser.add_argument('--precision-bits', type=int, default=24,
                        help='Relative precision bits (default: 24).')
    parser.add_argument('--shots-per-x', type=int, default=DEFAULT_SHOTS_PER_X,
                        help=f'Shots per input value x (default: {DEFAULT_SHOTS_PER_X}).')
    parser.add_argument('--eta', type=int, default=ETA,
                        help=f'Number of electrons for system size (default: {ETA}).')
    parser.add_argument('--width', type=int, default=None,
                        help='Register width in bits (default: 2*n_p + 2).')
    parser.add_argument('--max-x', type=int, default=None,
                        help='Maximum input value (default: 3*(2^n_p - 2)^2).')
    parser.add_argument('--system-qubits', type=int, default=None,
                        help='Accompanying system qubits (default: 3*eta*n_p).')
    parser.add_argument('--salt', type=str, default='',
                        help='Optional salt merged with circuit_sha256 to derive the initial seed (default: empty).')
    parser.add_argument('--seed', type=int, default=None,
                        help='Explicit RNG seed overriding circuit_sha256 and --salt.')
    parser.add_argument('--batch-size', type=int, default=DEFAULT_BATCH_SIZE,
                        help=f'Simulator batch size (default: {DEFAULT_BATCH_SIZE}).')
    parser.add_argument('--max-workers', type=int, default=None,
                        help='Maximum worker processes (default: all available CPU cores).')
    args = parser.parse_args()

    n_p = args.n_p
    width = args.width if args.width is not None else 2 * n_p + 2
    max_x = args.max_x if args.max_x is not None else 3 * (2**n_p - 2)**2
    system_qubits = args.system_qubits if args.system_qubits is not None else 3 * args.eta * n_p
    spec = ProblemSpecInvSqrt(
        width=width,
        max_x=max_x,
        beta=args.beta,
        precision_bits=args.precision_bits,
        shots_per_x=args.shots_per_x,
        system_qubits=system_qubits,
    )
    try:
        summary = verify(km.Circuit.from_file(args.circuit_file, format=args.format), spec,
                         seed=args.seed, salt=args.salt, batch_size=args.batch_size,
                         max_workers=args.max_workers)
    except (AssertionError, ValueError, RuntimeError, OSError) as ex:
        print(json.dumps({'status': 'FAIL', 'error': str(ex)}, indent=2))
        sys.exit(1)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()

```

## 2. Kickmix Interfaces
## 3. Candidate Circuits Anatomy
### Task: `invsqrt`
```json
[
  {
    "path": "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/downloads/top10/01_kozykappa__vqcc-33-62521-sota-apex-tightness-audit/output/_unpacked/submission/invsqrt.kmb",
    "size_bytes": 300783,
    "num_qubits": 36,
    "num_bits": 2142,
    "num_registers": 1,
    "circ_api": [
      "flame_chart_svg",
      "from_file",
      "html_diagram",
      "num_bits",
      "num_qubits",
      "num_registers",
      "operation_statistics",
      "reaction_depth",
      "register_data",
      "text_diagram",
      "to_file"
    ],
    "registers": {
      "x": {
        "count": 22,
        "first": "q0",
        "last": "q21"
      }
    },
    "operation_statistics": {
      "num_toffoli_like": 1762,
      "num_z_pow_lvl0": 46,
      "num_z_pow_lvl3": 41,
      "num_z_pow_lvl4": 33,
      "raw": {
        "NEG": 25,
        "BIT_INVERT": 1255,
        "X": 5697,
        "Z": 858,
        "HMR": 1606,
        "CX": 19812,
        "CZ": 1592,
        "SWAP": 87,
        "CSWAP": 54,
        "CCX": 1700,
        "CCZ": 8,
        "Z_POW": 46,
        "POP_CONDITION": 1343,
        "PUSH_CONDITION": 1343
      }
    },
    "op_counts": {
      "CX": 19812,
      "X": 5697,
      "CCX": 1700,
      "HMR": 1606,
      "CZ": 1592,
      "PUSH_CONDITION": 1343,
      "POP_CONDITION": 1343,
      "BIT_INVERT": 1255,
      "Z": 858,
      "SWAP": 87,
      "CSWAP": 54,
      "Z_POW": 46,
      "NEG": 25,
      "APPEND_TO_REGISTER": 22,
      "CCZ": 8,
      "REGISTER": 1
    },
    "total_ops": 35426,
    "bucket_ccx_deciles": [
      213,
      253,
      183,
      185,
      145,
      146,
      154,
      149,
      170,
      164
    ],
    "bucket_hmr_deciles": [
      174,
      224,
      139,
      134,
      175,
      172,
      156,
      138,
      153,
      141
    ],
    "bucket_push_deciles": [
      0,
      0,
      1,
      235,
      276,
      276,
      293,
      228,
      18,
      16
    ],
    "bucket_r_deciles": [
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0
    ],
    "qubit_ccx_hits": {
      "0": 99,
      "1": 106,
      "2": 112,
      "3": 116,
      "4": 100,
      "5": 99,
      "6": 103,
      "7": 101,
      "8": 89,
      "9": 99,
      "10": 99,
      "11": 93,
      "12": 85,
      "13": 96,
      "14": 91,
      "15": 178,
      "16": 201,
      "17": 207,
      "18": 187,
      "19": 261,
      "20": 192,
      "21": 164,
      "22": 474,
      "23": 238,
      "24": 163,
      "25": 133,
      "26": 65,
      "27": 354,
      "28": 34,
      "29": 120,
      "30": 99,
      "31": 127,
      "32": 31,
      "33": 35,
      "34": 355,
      "35": 180
    },
    "z_pow_unique_angles": 37,
    "z_pow_top_angles": {
      "0.25": 6,
      "0.5": 3,
      "1.5": 2,
      "1.75": 2,
      "1.999999999761584076000000000000000000002886676429924593824263302554105360888330212578399558420727544216788373887538909912109375": 1,
      "1.999999996275105778000000000000000000000328168916711904648291114728077145704695287919093471540321615975699387490749359130859375": 1,
      "1.9999990463267416120000000000000000000022058257361425045571975206895560833460425231400230117184690925569157116115093231201171875": 1,
      "1.99999994039560184499999999999999999999980742844556808515738744235056808577102155886906498238886342733167111873626708984375": 1,
      "1.9997558593724007850000000000000000000007516211141173570130229184197950591561842597254812503582144245228846557438373565673828125": 1,
      "1.9999847412104761829999999999999999999993434893908338859488617906569247993904826755061365783916471627890132367610931396484375": 1,
      "1.937500000633152127999999999999999999998270089950746264455824272419179322619374605135046663040299108615727163851261138916015625": 1,
      "1.9960937499875663410000000000000000000001924040580657218258581058350646338485492054123059124659533836165792308747768402099609375": 1,
      "1.9687500003366994009999999999999999999973947954573781681431295603861163620811505878434310989888444964890368282794952392578125": 1,
      "1.998046874984495004999999999999999999998109008568271532070981374627650326418800208537300544531234436362865380942821502685546875": 1,
      "1.999999999883392159999999999999999999998432003731840289114233176681495891657619888462198154410742745312745682895183563232421875": 1,
      "1.9999999981352164159999999999999999999976659408155727446156848864370659969362242837126637795552852594482828862965106964111328125": 1,
      "1.999999523158665195999999999999999999999565962272532325879676100371689197317574558155663100311727475855150260031223297119140625": 1,
      "1.9999999701975256549999999999999999999991726280189819034022804879133632262845101423332817847100528751980164088308811187744140625": 1,
      "1.9998779296831855690000000000000000000026932078926477277331425645224573050198381762919234982955885016053798608481884002685546875": 1,
      "1.9999923706032397540000000000000000000013723356296363047795626845490507618568628729334261950878470770476269535720348358154296875": 1
    },
    "z_pow_sites": [
      {
        "idx": 10174,
        "q": "q19",
        "ht": "1.5"
      },
      {
        "idx": 10365,
        "q": "q19",
        "ht": "0.5"
      },
      {
        "idx": 10600,
        "q": "q31",
        "ht": "1.999999999761584076000000000000000000002886676429924593824263302554105360888330212578399558420727544216788373887538909912109375"
      },
      {
        "idx": 10607,
        "q": "q19",
        "ht": "1.999999996275105778000000000000000000000328168916711904648291114728077145704695287919093471540321615975699387490749359130859375"
      },
      {
        "idx": 10624,
        "q": "q19",
        "ht": "1.9999990463267416120000000000000000000022058257361425045571975206895560833460425231400230117184690925569157116115093231201171875"
      },
      {
        "idx": 10637,
        "q": "q18",
        "ht": "1.99999994039560184499999999999999999999980742844556808515738744235056808577102155886906498238886342733167111873626708984375"
      },
      {
        "idx": 10656,
        "q": "q19",
        "ht": "1.9997558593724007850000000000000000000007516211141173570130229184197950591561842597254812503582144245228846557438373565673828125"
      },
      {
        "idx": 10669,
        "q": "q18",
        "ht": "1.9999847412104761829999999999999999999993434893908338859488617906569247993904826755061365783916471627890132367610931396484375"
      },
      {
        "idx": 10689,
        "q": "q19",
        "ht": "1.937500000633152127999999999999999999998270089950746264455824272419179322619374605135046663040299108615727163851261138916015625"
      },
      {
        "idx": 10698,
        "q": "q18",
        "ht": "1.9960937499875663410000000000000000000001924040580657218258581058350646338485492054123059124659533836165792308747768402099609375"
      },
      {
        "idx": 10833,
        "q": "q19",
        "ht": "1.9687500003366994009999999999999999999973947954573781681431295603861163620811505878434310989888444964890368282794952392578125"
      },
      {
        "idx": 10842,
        "q": "q18",
        "ht": "1.998046874984495004999999999999999999998109008568271532070981374627650326418800208537300544531234436362865380942821502685546875"
      },
      {
        "idx": 10859,
        "q": "q25",
        "ht": "1.999999999883392159999999999999999999998432003731840289114233176681495891657619888462198154410742745312745682895183563232421875"
      },
      {
        "idx": 10866,
        "q": "q19",
        "ht": "1.9999999981352164159999999999999999999976659408155727446156848864370659969362242837126637795552852594482828862965106964111328125"
      },
      {
        "idx": 10883,
        "q": "q19",
        "ht": "1.999999523158665195999999999999999999999565962272532325879676100371689197317574558155663100311727475855150260031223297119140625"
      },
      {
        "idx": 10896,
        "q": "q18",
        "ht": "1.9999999701975256549999999999999999999991726280189819034022804879133632262845101423332817847100528751980164088308811187744140625"
      },
      {
        "idx": 10915,
        "q": "q19",
        "ht": "1.9998779296831855690000000000000000000026932078926477277331425645224573050198381762919234982955885016053798608481884002685546875"
      },
      {
        "idx": 10928,
        "q": "q18",
        "ht": "1.9999923706032397540000000000000000000013723356296363047795626845490507618568628729334261950878470770476269535720348358154296875"
      },
      {
        "idx": 10983,
        "q": "q25",
        "ht": "1.9999999999737247830000000000000000000016442886969758440139589009328542867585910161143218644053121124670724384486675262451171875"
      },
      {
        "idx": 10990,
        "q": "q19",
        "ht": "1.9999999995331778460000000000000000000005949309170769708923449712159298919081375269239837788592950573729467578232288360595703125"
      },
      {
        "idx": 11015,
        "q": "q19",
        "ht": "1.9999999925495160410000000000000000000009146711358110119453322098451187959414348879077540088733400125420303083956241607666015625"
      },
      {
        "idx": 11021,
        "q": "q18",
        "ht": "1.9999998807911448450000000000000000000018903859096087470634670111564212764905711108517384622107471159324632026255130767822265625"
      },
      {
        "idx": 11061,
        "q": "q19",
        "ht": "1.9999980926515893919999999999999999999971874171788488767874453969287197659737861821119091210174900652418727986514568328857421875"
      },
      {
        "idx": 11067,
        "q": "q18",
        "ht": "1.9999694824213186620000000000000000000010267210328479414581344712564206360486373845034881180371399977957480587065219879150390625"
      },
      {
        "idx": 11107,
        "q": "q19",
        "ht": "1.87499999891627092100000000000000000000004913314445121855489852434508081476729555027264939592868131512659601867198944091796875"
      },
      {
        "idx": 11120,
        "q": "q19",
        "ht": "1.99218749996480198700000000000000000000074430574263015774680259677608922382147514282789424466812988612218759953975677490234375"
      },
      {
        "idx": 11136,
        "q": "q19",
        "ht": "1.9995117187430062340000000000000000000021148549179128843175180787398341688806806078410917282273118189550586976110935211181640625"
      },
      {
        "idx": 11458,
        "q": "q19",
        "ht": "1.75"
      },
      {
        "idx": 11495,
        "q": "q19",
        "ht": "1.9990234374820622319999999999999999999976552825809140243993391292810498348119748588292039770397678921654005534946918487548828125"
      },
      {
        "idx": 11503,
        "q": "q18",
        "ht": "1.984375000177087817000000000000000000001987146702255292939125439617873662948627610093203788022009348424035124480724334716796875"
      },
      {
        "idx": 11528,
        "q": "q31",
        "ht": "1.9999999999436791690000000000000000000025154446771099216470572685701160010207550439607741832315213059700909070670604705810546875"
      },
      {
        "idx": 11545,
        "q": "q19",
        "ht": "1.9999999990701519740000000000000000000028053205358536218482409247150830433435129905822384699387583850693772546947002410888671875"
      },
      {
        "idx": 11578,
        "q": "q19",
        "ht": "1.9999999850986137370000000000000000000022585242881427098117189560623522974582559307552866167956295839758240617811679840087890625"
      },
      {
        "idx": 11584,
        "q": "q18",
        "ht": "1.99999976158193238899999999999999999999969586492599161398725728483447432641658132843227868580271433529560454189777374267578125"
      },
      {
        "idx": 11636,
        "q": "q19",
        "ht": "1.9999961852997861199999999999999999999977481871345046142072386414173939638246190885102759882130385449272580444812774658203125"
      },
      {
        "idx": 11642,
        "q": "q18",
        "ht": "1.9999389648421853540000000000000000000000578531446102187672462013980062519716331069486413285485326696289121173322200775146484375"
      },
      {
        "idx": 24563,
        "q": "q4",
        "ht": "1.5"
      },
      {
        "idx": 24564,
        "q": "q3",
        "ht": "1.75"
      },
      {
        "idx": 24669,
        "q": "q34",
        "ht": "0.25"
      },
      {
        "idx": 25093,
        "q": "q34",
        "ht": "0.25"
      },
      {
        "idx": 25616,
        "q": "q34",
        "ht": "0.25"
      },
      {
        "idx": 26147,
        "q": "q34",
        "ht": "0.25"
      },
      {
        "idx": 26556,
        "q": "q34",
        "ht": "0.25"
      },
      {
        "idx": 26855,
        "q": "q4",
        "ht": "0.5"
      },
      {
        "idx": 26856,
        "q": "q3",
        "ht": "0.25"
      },
      {
        "idx": 35447,
        "q": "q35",
        "ht": "0.5"
      }
    ],
    "sample_slices": {
      "0": [
        "APPEND_TO_REGISTER q0 r0",
        "APPEND_TO_REGISTER q1 r0",
        "APPEND_TO_REGISTER q2 r0",
        "APPEND_TO_REGISTER q3 r0",
        "APPEND_TO_REGISTER q4 r0",
        "APPEND_TO_REGISTER q5 r0",
        "APPEND_TO_REGISTER q6 r0",
        "APPEND_TO_REGISTER q7 r0",
        "APPEND_TO_REGISTER q8 r0",
        "APPEND_TO_REGISTER q9 r0",
        "APPEND_TO_REGISTER q10 r0",
        "APPEND_TO_REGISTER q11 r0",
        "APPEND_TO_REGISTER q12 r0",
        "APPEND_TO_REGISTER q13 r0",
        "APPEND_TO_REGISTER q14 r0",
        "APPEND_TO_REGISTER q15 r0",
        "APPEND_TO_REGISTER q16 r0",
        "APPEND_TO_REGISTER q17 r0",
        "APPEND_TO_REGISTER q18 r0",
        "APPEND_TO_REGISTER q19 r0",
        "APPEND_TO_REGISTER q20 r0",
        "APPEND_TO_REGISTER q21 r0",
        "REGISTER r0 \"x\"",
        "X q22",
        "X q22",
        "CX q20 q21",
        "SWAP q21 q19",
        "X q19",
        "X q21",
        "CCX q19 q21 q22",
        "X q18",
        "CCX q22 q18 q23",
        "CX q23 q20",
        "CX q23 q18",
        "CX q22 q21"
      ],
      "3542": [
        "CX q24 q25",
        "HMR q24 b123",
        "CX q34 q20",
        "CX q34 q31",
        "CCX q20 q31 q24",
        "CX q34 q31",
        "CX q34 q20",
        "CX q34 q24",
        "CX q20 q31",
        "CX q34 q31",
        "HMR q34 b124",
        "CX q24 q21",
        "CX q24 q0",
        "CCX q21 q0 q34",
        "CX q24 q0",
        "CX q24 q21",
        "CX q24 q34",
        "CX q21 q0",
        "CX q24 q0",
        "HMR q24 b125",
        "CX q34 q1",
        "X q34",
        "CCX q34 q1 q2",
        "X q34",
        "CX q34 q1",
        "CX q34 q2",
        "X q1",
        "CX q34 q1",
        "HMR q34 b126",
        "CX q3 q27",
        "X q27",
        "CX q3 q23",
        "X q23",
        "CX q3 q29",
        "X q29"
      ],
      "10590": [
        "CCX q33 q27 q34",
        "CX q32 q33",
        "CSWAP q32 q25 q31",
        "CSWAP q32 q2 q3",
        "CSWAP q32 q6 q7",
        "CSWAP q32 q10 q11",
        "CSWAP q32 q14 q26",
        "CSWAP q32 q35 q34",
        "X q33",
        "X q31",
        "Z_POW q31 1.999999999761584076000000000000000000002886676429924593824263302554105360888330212578399558420727544216788373887538909912109375",
        "X q31",
        "CX q31 q3",
        "CCX q28 q3 q19",
        "CX q31 q3",
        "CX q3 q19",
        "X q19",
        "Z_POW q19 1.999999996275105778000000000000000000000328168916711904648291114728077145704695287919093471540321615975699387490749359130859375",
        "X q19",
        "CX q3 q19",
        "HMR q19 b494",
        "CZ q28 q31 if b494",
        "CZ q28 q3 if b494",
        "CX q3 q7",
        "CCX q28 q7 q19",
        "CX q3 q7",
        "CX q19 q18",
        "CX q20 q28",
        "CX q3 q11",
        "CCX q28 q11 q19",
        "CX q3 q11",
        "CX q20 q28",
        "CX q11 q19",
        "X q19",
        "Z_POW q19 1.9999990463267416120000000000000000000022058257361425045571975206895560833460425231400230117184690925569157116115093231201171875"
      ],
      "17713": [
        "CX q19 q8",
        "CX q27 q19",
        "CCX q19 q8 q22",
        "CX q27 q19",
        "CX q19 q8",
        "CX q27 q22",
        "CX q20 q9",
        "CX q22 q9",
        "Z q22 if b386",
        "HMR q34 b826",
        "BIT_INVERT b827",
        "BIT_INVERT b827 if b826",
        "CX q20 q9",
        "CX q22 q20",
        "CCX q20 q9 q34 if b827",
        "CX q22 q20",
        "CX q20 q9",
        "CX q22 q34 if b827",
        "CX q21 q10 if b827",
        "CX q34 q10 if b827",
        "PUSH_CONDITION if b827",
        "PUSH_CONDITION if b387",
        "BIT_INVERT b828",
        "POP_CONDITION",
        "POP_CONDITION",
        "Z q34 if b828",
        "CX q27 q22 if b827",
        "CX q19 q8",
        "CX q27 q19",
        "PUSH_CONDITION if b827",
        "HMR q22 b829",
        "CZ q19 q8 if b829",
        "POP_CONDITION",
        "CX q27 q19",
        "CX q19 q8"
      ],
      "31883": [
        "PUSH_CONDITION if b1613",
        "CZ q14 q24 if b1995",
        "POP_CONDITION",
        "CX q27 q14",
        "CX q14 q24",
        "CX q35 q27 if b1613",
        "CX q13 q22",
        "CX q35 q13",
        "HMR q27 b1996",
        "PUSH_CONDITION if b1613",
        "CZ q13 q22 if b1996",
        "POP_CONDITION",
        "CX q35 q13",
        "CX q13 q22",
        "CX q23 q35 if b1613",
        "CX q12 q26",
        "CX q23 q12",
        "HMR q35 b1997",
        "PUSH_CONDITION if b1613",
        "CZ q12 q26 if b1997",
        "POP_CONDITION",
        "CX q23 q12",
        "CX q12 q26",
        "X q26",
        "X q22",
        "X q24",
        "X q25",
        "X q31",
        "X q0",
        "X q1",
        "X q2",
        "X q3",
        "X q4",
        "X q5",
        "X q6"
      ]
    },
    "source": "manifest:kozykappa/vqcc-33-62521-sota-apex-tightness-audit",
    "sha256": "19ac00a3612d"
  }
]
```

### Task: `dqi`
```json
[
  {
    "path": "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/downloads/top10/01_kozykappa__vqcc-33-62521-sota-apex-tightness-audit/output/_unpacked/submission/dqi.kmb",
    "size_bytes": 1014609960,
    "num_qubits": 900,
    "num_bits": 691866,
    "num_registers": 4165,
    "circ_api": [
      "flame_chart_svg",
      "from_file",
      "html_diagram",
      "num_bits",
      "num_qubits",
      "num_registers",
      "operation_statistics",
      "reaction_depth",
      "register_data",
      "text_diagram",
      "to_file"
    ],
    "registers": {
      "S0": {
        "count": 12,
        "first": "q214",
        "last": "q854"
      },
      "S1": {
        "count": 12,
        "first": "q3",
        "last": "q752"
      },
      "S2": {
        "count": 12,
        "first": "q80",
        "last": "q840"
      },
      "S3": {
        "count": 12,
        "first": "q96",
        "last": "q734"
      },
      "S4": {
        "count": 12,
        "first": "q23",
        "last": "q718"
      },
      "S5": {
        "count": 12,
        "first": "q76",
        "last": "q666"
      },
      "S6": {
        "count": 12,
        "first": "q498",
        "last": "q533"
      },
      "S7": {
        "count": 12,
        "first": "q200",
        "last": "q601"
      },
      "S8": {
        "count": 12,
        "first": "q671",
        "last": "q694"
      },
      "S9": {
        "count": 12,
        "first": "q223",
        "last": "q591"
      }
    },
    "operation_statistics": {
      "num_toffoli_like": 318962,
      "num_z_pow_lvl0": 0,
      "num_z_pow_lvl3": 0,
      "num_z_pow_lvl4": 0,
      "raw": {
        "NEG": 309,
        "BIT_INVERT": 54802001,
        "BIT_STORE0": 12238780,
        "BIT_STORE1": 196489,
        "X": 202688,
        "Z": 403839,
        "R": 40741,
        "HMR": 80632,
        "CX": 38856026,
        "CZ": 1773985,
        "SWAP": 557467,
        "CCX": 312246,
        "CCZ": 6716,
        "POP_CONDITION": 11287062,
        "PUSH_CONDITION": 11287062
      }
    },
    "op_counts": {
      "BIT_INVERT": 54802001,
      "CX": 38856026,
      "BIT_STORE0": 12238780,
      "PUSH_CONDITION": 11287062,
      "POP_CONDITION": 11287062,
      "CZ": 1773985,
      "SWAP": 557467,
      "Z": 403839,
      "CCX": 312246,
      "X": 202688,
      "BIT_STORE1": 196489,
      "HMR": 80632,
      "APPEND_TO_REGISTER": 49980,
      "R": 40741,
      "CCZ": 6716,
      "REGISTER": 4165,
      "NEG": 309
    },
    "total_ops": 132046043,
    "bucket_ccx_deciles": [
      0,
      0,
      0,
      0,
      0,
      0,
      68028,
      110386,
      89468,
      51080
    ],
    "bucket_hmr_deciles": [
      0,
      0,
      0,
      0,
      0,
      0,
      11412,
      46027,
      13019,
      10174
    ],
    "bucket_push_deciles": [
      1539079,
      1754473,
      1766385,
      1766402,
      1766390,
      1766374,
      439738,
      55172,
      112924,
      320125
    ],
    "bucket_r_deciles": [
      0,
      0,
      0,
      0,
      0,
      0,
      7768,
      32325,
      409,
      239
    ],
    "qubit_ccx_hits": {
      "q0_839_nonzero": 840,
      "q0_839_sum": 899985,
      "q0_839_min": 313,
      "q0_839_max": 11043,
      "q840_plus": {
        "840": 4002,
        "841": 3940,
        "842": 2706,
        "843": 1515,
        "844": 1375,
        "845": 757,
        "846": 851,
        "847": 671,
        "848": 825,
        "849": 708,
        "850": 663,
        "851": 1004,
        "852": 886,
        "853": 1510,
        "854": 1411,
        "855": 929,
        "856": 1102,
        "857": 581,
        "858": 720,
        "859": 581,
        "860": 851,
        "861": 543,
        "862": 1152,
        "863": 766,
        "864": 1327,
        "865": 955,
        "866": 860,
        "867": 842,
        "868": 1276,
        "869": 1250,
        "870": 1006,
        "871": 513,
        "872": 1172,
        "873": 744,
        "874": 594,
        "875": 711,
        "876": 1279,
        "877": 997,
        "878": 593,
        "879": 606,
        "880": 687,
        "881": 504,
        "882": 575,
        "883": 917,
        "884": 666,
        "885": 661,
        "886": 761,
        "887": 578,
        "888": 780,
        "889": 635,
        "890": 829,
        "891": 448,
        "892": 387,
        "893": 433,
        "894": 666,
        "895": 485,
        "896": 342,
        "897": 1023,
        "898": 387,
        "899": 363
      }
    },
    "z_pow_unique_angles": 0,
    "z_pow_top_angles": {},
    "z_pow_sites": [],
    "sample_slices": {
      "0": [
        "APPEND_TO_REGISTER q214 r0",
        "APPEND_TO_REGISTER q150 r0",
        "APPEND_TO_REGISTER q50 r0",
        "APPEND_TO_REGISTER q302 r0",
        "APPEND_TO_REGISTER q749 r0",
        "APPEND_TO_REGISTER q636 r0",
        "APPEND_TO_REGISTER q571 r0",
        "APPEND_TO_REGISTER q717 r0",
        "APPEND_TO_REGISTER q650 r0",
        "APPEND_TO_REGISTER q600 r0",
        "APPEND_TO_REGISTER q262 r0",
        "APPEND_TO_REGISTER q854 r0",
        "REGISTER r0 \"S0\"",
        "APPEND_TO_REGISTER q3 r1",
        "APPEND_TO_REGISTER q16 r1",
        "APPEND_TO_REGISTER q19 r1",
        "APPEND_TO_REGISTER q46 r1",
        "APPEND_TO_REGISTER q141 r1",
        "APPEND_TO_REGISTER q258 r1",
        "APPEND_TO_REGISTER q317 r1",
        "APPEND_TO_REGISTER q517 r1",
        "APPEND_TO_REGISTER q677 r1",
        "APPEND_TO_REGISTER q818 r1",
        "APPEND_TO_REGISTER q631 r1",
        "APPEND_TO_REGISTER q752 r1",
        "REGISTER r1 \"S1\"",
        "APPEND_TO_REGISTER q80 r2",
        "APPEND_TO_REGISTER q68 r2",
        "APPEND_TO_REGISTER q457 r2",
        "APPEND_TO_REGISTER q104 r2",
        "APPEND_TO_REGISTER q294 r2",
        "APPEND_TO_REGISTER q340 r2",
        "APPEND_TO_REGISTER q326 r2",
        "APPEND_TO_REGISTER q832 r2",
        "APPEND_TO_REGISTER q420 r2"
      ],
      "13204604": [
        "BIT_STORE0 b139859",
        "BIT_INVERT b139859 if b203399",
        "BIT_INVERT b139859 if b203405",
        "BIT_STORE0 b203399",
        "BIT_INVERT b203399 if b189087",
        "BIT_INVERT b203399 if b189094",
        "BIT_STORE0 b203400",
        "BIT_INVERT b203400 if b189088",
        "BIT_INVERT b203400 if b189098",
        "BIT_STORE0 b203401",
        "BIT_INVERT b203401 if b189091",
        "BIT_INVERT b203401 if b189093",
        "BIT_STORE0 b203402",
        "BIT_INVERT b203402 if b189089",
        "BIT_INVERT b203402 if b189095",
        "BIT_STORE0 b203403",
        "BIT_INVERT b203403 if b189090",
        "BIT_INVERT b203403 if b189092",
        "BIT_STORE0 b139860",
        "BIT_INVERT b139860 if b189090",
        "BIT_INVERT b139860 if b189097",
        "BIT_INVERT b139860 if b189098",
        "BIT_STORE0 b139861",
        "BIT_INVERT b139861 if b189087",
        "BIT_INVERT b139861 if b189093",
        "BIT_INVERT b139861 if b203400",
        "BIT_STORE0 b139862",
        "BIT_INVERT b139862 if b189089",
        "BIT_INVERT b139862 if b203399",
        "BIT_INVERT b139862 if b203401",
        "BIT_STORE0 b139863",
        "BIT_INVERT b139863 if b189088",
        "BIT_INVERT b139863 if b189094",
        "BIT_INVERT b139863 if b189095",
        "BIT_INVERT b139863 if b203403"
      ],
      "66023021": [
        "BIT_INVERT b154921 if b146085",
        "POP_CONDITION",
        "BIT_INVERT b146470 if b146086",
        "PUSH_CONDITION if b146470",
        "BIT_STORE0 b154921",
        "BIT_INVERT b154921 if b146086",
        "POP_CONDITION",
        "BIT_INVERT b146471 if b146087",
        "PUSH_CONDITION if b146471",
        "BIT_STORE0 b154921",
        "BIT_INVERT b154921 if b146087",
        "POP_CONDITION",
        "PUSH_CONDITION if b154921",
        "BIT_INVERT b146079 if b146463",
        "BIT_INVERT b146080 if b146464",
        "BIT_INVERT b146081 if b146465",
        "BIT_INVERT b146082 if b146466",
        "BIT_INVERT b146083 if b146467",
        "BIT_INVERT b146084 if b146468",
        "BIT_INVERT b146085 if b146469",
        "BIT_INVERT b146086 if b146470",
        "BIT_INVERT b146087 if b146471",
        "BIT_INVERT b146460 if b146076",
        "BIT_INVERT b146076 if b146460",
        "BIT_INVERT b146460 if b146076",
        "BIT_INVERT b146461 if b146077",
        "BIT_INVERT b146077 if b146461",
        "BIT_INVERT b146461 if b146077",
        "BIT_INVERT b146462 if b146078",
        "BIT_INVERT b146078 if b146462",
        "BIT_INVERT b146462 if b146078",
        "POP_CONDITION",
        "BIT_INVERT b146463 if b146079",
        "BIT_INVERT b146464 if b146080",
        "BIT_INVERT b146465 if b146081"
      ],
      "118841438": [
        "BIT_INVERT b49689 if b53372",
        "BIT_INVERT b49689 if b53479",
        "BIT_INVERT b49689 if b53584",
        "CZ q219 q666 if b49689",
        "CZ q217 q23 if b53958",
        "BIT_STORE0 b49689",
        "BIT_INVERT b49689 if b54037",
        "BIT_INVERT b49689 if b51867",
        "BIT_INVERT b49689 if b52046",
        "BIT_INVERT b49689 if b53797",
        "BIT_INVERT b49689 if b53840",
        "BIT_INVERT b49689 if b53465",
        "CZ q217 q51 if b49689",
        "BIT_STORE0 b49689",
        "BIT_INVERT b49689 if b51867",
        "BIT_INVERT b49689 if b53925",
        "BIT_INVERT b49689 if b51734",
        "BIT_INVERT b49689 if b53840",
        "BIT_INVERT b49689 if b53465",
        "BIT_INVERT b49689 if b53598",
        "CZ q217 q101 if b49689",
        "BIT_STORE0 b49689",
        "BIT_INVERT b49689 if b53925",
        "BIT_INVERT b49689 if b52046",
        "BIT_INVERT b49689 if b53797",
        "BIT_INVERT b49689 if b53465",
        "BIT_INVERT b49689 if b53598",
        "BIT_INVERT b49689 if b53583",
        "CZ q217 q324 if b49689",
        "BIT_STORE0 b49689",
        "BIT_INVERT b49689 if b52046",
        "BIT_INVERT b49689 if b51734",
        "BIT_INVERT b49689 if b53840",
        "BIT_INVERT b49689 if b53598",
        "BIT_INVERT b49689 if b53583"
      ]
    },
    "source": "manifest:kozykappa/vqcc-33-62521-sota-apex-tightness-audit",
    "sha256": "0af13d330e75"
  }
]
```

### Task: `dfthcsos`
```json
[
  {
    "dir": "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/downloads/top10/01_kozykappa__vqcc-33-62521-sota-apex-tightness-audit/output/_unpacked/submission/dfthcsos",
    "arrays": {
      "U": {
        "shape": [
          9,
          127,
          76
        ],
        "dtype": "float64",
        "min": -0.9963907196450745,
        "max": 0.9951905233865023,
        "l1": 3243.019717959972,
        "l2": 33.80828300875393,
        "exact_zeros": 4516,
        "near_zeros_1e_6": 9364
      },
      "W": {
        "shape": [
          9,
          127,
          45
        ],
        "dtype": "float64",
        "min": -0.3063009390438933,
        "max": 0.2771750875011089,
        "l1": 437.6098537836642,
        "l2": 4.732339929151906,
        "exact_zeros": 11051,
        "near_zeros_1e_6": 11138
      },
      "H2_I": {
        "shape": [
          9,
          45
        ],
        "dtype": "float64",
        "min": -1.8320122384347866,
        "max": 1.021072661819163,
        "l1": 190.24718345403446,
        "l2": 10.186838627387464,
        "exact_zeros": 4,
        "near_zeros_1e_6": 4
      },
      "H1_I": {
        "shape": [],
        "dtype": "float32",
        "min": 1.4956111907958984,
        "max": 1.4956111907958984,
        "l1": 1.4956111907958984,
        "l2": 1.4956111907958984,
        "exact_zeros": 0,
        "near_zeros_1e_6": 0
      },
      "Hsym_lower": {
        "shape": [
          2926
        ],
        "dtype": "float32",
        "min": -0.14349080622196198,
        "max": 0.007831507362425327,
        "l1": 7.8605756759643555,
        "l2": 0.838331937789917,
        "exact_zeros": 0,
        "near_zeros_1e_6": 17
      },
      "tree_edges": {
        "shape": [
          75,
          2
        ],
        "dtype": "int64",
        "edges": [
          [
            0,
            4
          ],
          [
            0,
            14
          ],
          [
            14,
            19
          ],
          [
            4,
            63
          ],
          [
            63,
            11
          ],
          [
            0,
            32
          ],
          [
            63,
            59
          ],
          [
            59,
            29
          ],
          [
            4,
            60
          ],
          [
            11,
            49
          ],
          [
            29,
            30
          ],
          [
            32,
            12
          ],
          [
            32,
            34
          ],
          [
            32,
            25
          ],
          [
            34,
            24
          ],
          [
            60,
            5
          ],
          [
            60,
            57
          ],
          [
            57,
            3
          ],
          [
            60,
            2
          ],
          [
            60,
            42
          ],
          [
            32,
            22
          ],
          [
            0,
            33
          ],
          [
            14,
            70
          ],
          [
            33,
            40
          ],
          [
            19,
            15
          ],
          [
            0,
            67
          ],
          [
            5,
            61
          ],
          [
            4,
            56
          ],
          [
            4,
            51
          ],
          [
            49,
            66
          ],
          [
            66,
            9
          ],
          [
            14,
            23
          ],
          [
            15,
            8
          ],
          [
            14,
            72
          ],
          [
            33,
            48
          ],
          [
            11,
            36
          ],
          [
            19,
            37
          ],
          [
            56,
            38
          ],
          [
            11,
            53
          ],
          [
            49,
            6
          ],
          [
            5,
            45
          ],
          [
            61,
            62
          ],
          [
            14,
            13
          ],
          [
            40,
            64
          ],
          [
            67,
            44
          ],
          [
            56,
            58
          ],
          [
            59,
            28
          ],
          [
            33,
            46
          ],
          [
            8,
            17
          ],
          [
            11,
            10
          ],
          [
            12,
            21
          ],
          [
            15,
            75
          ],
          [
            70,
            35
          ],
          [
            63,
            69
          ],
          [
            70,
            7
          ],
          [
            63,
            1
          ],
          [
            23,
            71
          ],
          [
            36,
            52
          ],
          [
            35,
            74
          ],
          [
            38,
            55
          ],
          [
            56,
            54
          ],
          [
            4,
            50
          ],
          [
            4,
            43
          ],
          [
            0,
            47
          ],
          [
            0,
            39
          ],
          [
            19,
            16
          ],
          [
            19,
            18
          ],
          [
            59,
            27
          ],
          [
            21,
            73
          ],
          [
            70,
            68
          ],
          [
            63,
            41
          ],
          [
            69,
            26
          ],
          [
            51,
            65
          ],
          [
            37,
            20
          ],
          [
            12,
            31
          ]
        ]
      },
      "angle_words": {
        "shape": [
          1219,
          75
        ],
        "dtype": "int64"
      }
    },
    "angles": [
      {
        "name": "angle_k_0.kmb",
        "size_bytes": 408314,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 34746,
          "CZ": 5367,
          "Z": 2229,
          "CCX": 245,
          "HMR": 147,
          "X": 121,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 245,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 121,
            "Z": 2229,
            "HMR": 147,
            "CX": 34746,
            "CZ": 5367,
            "CCX": 245
          }
        },
        "sample_slices": {
          "0": [
            "APPEND_TO_REGISTER q0 r0",
            "APPEND_TO_REGISTER q1 r0",
            "APPEND_TO_REGISTER q2 r0",
            "APPEND_TO_REGISTER q3 r0",
            "APPEND_TO_REGISTER q4 r0",
            "APPEND_TO_REGISTER q5 r0",
            "APPEND_TO_REGISTER q6 r0",
            "APPEND_TO_REGISTER q7 r0",
            "APPEND_TO_REGISTER q8 r0",
            "APPEND_TO_REGISTER q9 r0",
            "APPEND_TO_REGISTER q10 r0",
            "REGISTER r0 \"selection\"",
            "APPEND_TO_REGISTER q11 r1",
            "APPEND_TO_REGISTER q12 r1",
            "APPEND_TO_REGISTER q13 r1",
            "APPEND_TO_REGISTER q14 r1",
            "APPEND_TO_REGISTER q15 r1",
            "APPEND_TO_REGISTER q16 r1",
            "APPEND_TO_REGISTER q17 r1",
            "REGISTER r1 \"word_0\"",
            "APPEND_TO_REGISTER q18 r2",
            "APPEND_TO_REGISTER q19 r2",
            "APPEND_TO_REGISTER q20 r2",
            "APPEND_TO_REGISTER q21 r2",
            "APPEND_TO_REGISTER q22 r2",
            "APPEND_TO_REGISTER q23 r2",
            "APPEND_TO_REGISTER q24 r2",
            "REGISTER r2 \"word_1\"",
            "APPEND_TO_REGISTER q25 r3",
            "APPEND_TO_REGISTER q26 r3",
            "APPEND_TO_REGISTER q27 r3",
            "APPEND_TO_REGISTER q28 r3",
            "APPEND_TO_REGISTER q29 r3",
            "APPEND_TO_REGISTER q30 r3",
            "APPEND_TO_REGISTER q31 r3"
          ],
          "4285": [
            "CX q62 q9",
            "CX q61 q9",
            "CX q60 q9",
            "CX q56 q9",
            "CX q55 q9",
            "CX q54 q9",
            "CX q53 q9",
            "CX q51 q9",
            "X q4",
            "CX q108 q4",
            "CX q106 q4",
            "CX q103 q4",
            "CX q99 q4",
            "CX q92 q4",
            "CX q89 q4",
            "CX q88 q4",
            "CX q85 q4",
            "CX q81 q4",
            "CX q80 q4",
            "CX q79 q4",
            "CX q78 q4",
            "CX q74 q4",
            "CX q73 q4",
            "CX q71 q4",
            "CX q70 q4",
            "CX q68 q4",
            "CX q63 q4",
            "CX q59 q4",
            "CX q58 q4",
            "CX q57 q4",
            "CX q56 q4",
            "CX q53 q4",
            "CX q50 q4",
            "CX q49 q4",
            "CX q48 q4"
          ],
          "10590": [
            "CX q91 q0",
            "CX q93 q0",
            "CX q95 q0",
            "CX q97 q0",
            "CX q98 q0",
            "CX q102 q0",
            "CX q103 q0",
            "CX q105 q0",
            "CX q107 q0",
            "CX q111 q0",
            "CX q114 q0",
            "CX q115 q0",
            "CX q117 q0",
            "CX q119 q0",
            "CX q120 q0",
            "CX q121 q0",
            "CX q126 q0",
            "CX q15 q19",
            "CX q15 q20",
            "CX q15 q21",
            "CX q15 q22",
            "CX q15 q26",
            "CX q15 q28",
            "CX q15 q29",
            "CX q15 q34",
            "CX q15 q35",
            "CX q15 q36",
            "CX q15 q37",
            "CX q15 q40",
            "CX q15 q42",
            "CX q15 q44",
            "CCX q2 q0 q15",
            "CX q15 q44",
            "CX q15 q42",
            "CX q15 q40"
          ],
          "21427": [
            "CX q7 q0",
            "CX q10 q0",
            "CX q46 q0",
            "CX q47 q0",
            "CX q48 q0",
            "CX q57 q0",
            "CX q58 q0",
            "CX q60 q0",
            "CX q66 q0",
            "CX q69 q0",
            "CX q72 q0",
            "CX q74 q0",
            "CX q75 q0",
            "CX q77 q0",
            "CX q79 q0",
            "CX q80 q0",
            "CX q84 q0",
            "CX q85 q0",
            "CX q87 q0",
            "CX q90 q0",
            "CX q91 q0",
            "CX q93 q0",
            "CX q94 q0",
            "CX q96 q0",
            "CX q97 q0",
            "CX q98 q0",
            "CX q99 q0",
            "CX q101 q0",
            "CX q102 q0",
            "CX q103 q0",
            "CX q104 q0",
            "CX q106 q0",
            "CX q109 q0",
            "CX q111 q0",
            "CX q114 q0"
          ],
          "38569": [
            "CZ q4 q7 if b0",
            "CZ q4 q72 if b0",
            "CZ q4 q73 if b0",
            "CZ q4 q75 if b0",
            "CZ q4 q76 if b0",
            "CZ q4 q82 if b0",
            "CZ q4 q84 if b0",
            "CX q97 q116",
            "CX q97 q118",
            "CX q97 q119",
            "CX q97 q120",
            "CX q97 q121",
            "CX q97 q122",
            "CX q97 q123",
            "CX q97 q124",
            "CX q97 q126",
            "HMR q97 b0",
            "Z q6 if b0",
            "Z q9 if b0",
            "Z q50 if b0",
            "Z q53 if b0",
            "Z q54 if b0",
            "Z q56 if b0",
            "Z q59 if b0",
            "Z q60 if b0",
            "Z q62 if b0",
            "Z q63 if b0",
            "Z q64 if b0",
            "Z q66 if b0",
            "Z q69 if b0",
            "Z q74 if b0",
            "Z q75 if b0",
            "Z q82 if b0",
            "Z q86 if b0",
            "Z q87 if b0"
          ]
        }
      },
      {
        "name": "angle_k_1.kmb",
        "size_bytes": 406293,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 34788,
          "CZ": 5179,
          "Z": 2262,
          "CCX": 240,
          "HMR": 144,
          "X": 89,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 240,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 89,
            "Z": 2262,
            "HMR": 144,
            "CX": 34788,
            "CZ": 5179,
            "CCX": 240
          }
        }
      },
      {
        "name": "angle_k_2.kmb",
        "size_bytes": 337876,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 36743,
          "X": 413,
          "CCX": 205,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 205,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 413,
            "HMR": 82,
            "CX": 36743,
            "CZ": 82,
            "CCX": 205
          }
        },
        "sample_slices": {
          "0": [
            "APPEND_TO_REGISTER q0 r0",
            "APPEND_TO_REGISTER q1 r0",
            "APPEND_TO_REGISTER q2 r0",
            "APPEND_TO_REGISTER q3 r0",
            "APPEND_TO_REGISTER q4 r0",
            "APPEND_TO_REGISTER q5 r0",
            "APPEND_TO_REGISTER q6 r0",
            "APPEND_TO_REGISTER q7 r0",
            "APPEND_TO_REGISTER q8 r0",
            "APPEND_TO_REGISTER q9 r0",
            "APPEND_TO_REGISTER q10 r0",
            "REGISTER r0 \"selection\"",
            "APPEND_TO_REGISTER q11 r1",
            "APPEND_TO_REGISTER q12 r1",
            "APPEND_TO_REGISTER q13 r1",
            "APPEND_TO_REGISTER q14 r1",
            "APPEND_TO_REGISTER q15 r1",
            "APPEND_TO_REGISTER q16 r1",
            "APPEND_TO_REGISTER q17 r1",
            "REGISTER r1 \"word_0\"",
            "APPEND_TO_REGISTER q18 r2",
            "APPEND_TO_REGISTER q19 r2",
            "APPEND_TO_REGISTER q20 r2",
            "APPEND_TO_REGISTER q21 r2",
            "APPEND_TO_REGISTER q22 r2",
            "APPEND_TO_REGISTER q23 r2",
            "APPEND_TO_REGISTER q24 r2",
            "REGISTER r2 \"word_1\"",
            "APPEND_TO_REGISTER q25 r3",
            "APPEND_TO_REGISTER q26 r3",
            "APPEND_TO_REGISTER q27 r3",
            "APPEND_TO_REGISTER q28 r3",
            "APPEND_TO_REGISTER q29 r3",
            "APPEND_TO_REGISTER q30 r3",
            "APPEND_TO_REGISTER q31 r3"
          ],
          "3752": [
            "CX q66 q8",
            "CX q67 q8",
            "CX q68 q8",
            "CX q70 q8",
            "CX q71 q8",
            "CX q74 q8",
            "CX q75 q8",
            "CX q76 q8",
            "CX q78 q8",
            "CX q81 q8",
            "CX q82 q8",
            "CX q85 q8",
            "CX q86 q8",
            "CX q89 q8",
            "CX q90 q8",
            "CX q92 q8",
            "CX q93 q8",
            "CX q94 q8",
            "CX q5 q4",
            "CX q6 q4",
            "CX q7 q4",
            "CX q9 q4",
            "CX q51 q4",
            "CX q53 q4",
            "CX q55 q4",
            "CX q56 q4",
            "CX q57 q4",
            "CX q58 q4",
            "CX q60 q4",
            "CX q61 q4",
            "CX q62 q4",
            "CX q63 q4",
            "CX q64 q4",
            "CX q66 q4",
            "CX q68 q4"
          ],
          "10590": [
            "CX q12 q40",
            "CX q12 q41",
            "CX q12 q42",
            "CX q12 q43",
            "CCX q0 q1 q12",
            "CX q12 q43",
            "CX q12 q42",
            "CX q12 q41",
            "CX q12 q40",
            "CX q12 q34",
            "CX q12 q33",
            "CX q12 q30",
            "CX q12 q28",
            "CX q12 q20",
            "CX q12 q19",
            "CX q12 q16",
            "CX q12 q14",
            "CX q127 q1",
            "CX q124 q1",
            "CX q122 q1",
            "CX q121 q1",
            "CX q120 q1",
            "CX q117 q1",
            "CX q116 q1",
            "CX q115 q1",
            "CX q114 q1",
            "CX q113 q1",
            "CX q111 q1",
            "CX q105 q1",
            "CX q100 q1",
            "CX q99 q1",
            "CX q97 q1",
            "CX q96 q1",
            "CX q95 q1",
            "CX q94 q1"
          ],
          "18762": [
            "CX q56 q2",
            "CX q57 q2",
            "CX q58 q2",
            "CX q59 q2",
            "CX q61 q2",
            "CX q62 q2",
            "CX q63 q2",
            "CX q64 q2",
            "CX q65 q2",
            "CX q69 q2",
            "CX q70 q2",
            "CX q72 q2",
            "CX q76 q2",
            "CX q77 q2",
            "CX q79 q2",
            "CX q82 q2",
            "CX q84 q2",
            "CX q85 q2",
            "CX q86 q2",
            "CX q87 q2",
            "CX q88 q2",
            "CX q89 q2",
            "CX q90 q2",
            "CX q91 q2",
            "CX q92 q2",
            "CX q93 q2",
            "CX q94 q2",
            "CX q98 q2",
            "CX q99 q2",
            "CX q100 q2",
            "CX q102 q2",
            "CX q103 q2",
            "CX q106 q2",
            "CX q107 q2",
            "CX q108 q2"
          ],
          "33772": [
            "CX q76 q4",
            "CX q75 q4",
            "CX q73 q4",
            "CX q72 q4",
            "CX q68 q4",
            "CX q66 q4",
            "CX q64 q4",
            "CX q63 q4",
            "CX q62 q4",
            "CX q61 q4",
            "CX q60 q4",
            "CX q58 q4",
            "CX q57 q4",
            "CX q56 q4",
            "CX q55 q4",
            "CX q53 q4",
            "CX q51 q4",
            "CX q9 q4",
            "CX q7 q4",
            "CX q6 q4",
            "CX q5 q4",
            "CX q94 q8",
            "CX q93 q8",
            "CX q92 q8",
            "CX q90 q8",
            "CX q89 q8",
            "CX q86 q8",
            "CX q85 q8",
            "CX q82 q8",
            "CX q81 q8",
            "CX q78 q8",
            "CX q76 q8",
            "CX q75 q8",
            "CX q74 q8",
            "CX q71 q8"
          ]
        }
      },
      {
        "name": "angle_k_3.kmb",
        "size_bytes": 330913,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 36126,
          "CCX": 200,
          "X": 144,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 200,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 144,
            "HMR": 82,
            "CX": 36126,
            "CZ": 82,
            "CCX": 200
          }
        }
      },
      {
        "name": "angle_k_4.kmb",
        "size_bytes": 334041,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 36328,
          "X": 393,
          "CCX": 205,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 205,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 393,
            "HMR": 82,
            "CX": 36328,
            "CZ": 82,
            "CCX": 205
          }
        }
      },
      {
        "name": "angle_k_5.kmb",
        "size_bytes": 414805,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 35041,
          "CZ": 5182,
          "Z": 2941,
          "CCX": 240,
          "HMR": 144,
          "X": 106,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 240,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 106,
            "Z": 2941,
            "HMR": 144,
            "CX": 35041,
            "CZ": 5182,
            "CCX": 240
          }
        }
      },
      {
        "name": "angle_k_6.kmb",
        "size_bytes": 341278,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 37116,
          "X": 422,
          "CCX": 205,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 205,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 422,
            "HMR": 82,
            "CX": 37116,
            "CZ": 82,
            "CCX": 205
          }
        }
      },
      {
        "name": "angle_k_7.kmb",
        "size_bytes": 416588,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 34351,
          "CZ": 5184,
          "Z": 3824,
          "CCX": 240,
          "HMR": 144,
          "X": 110,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 240,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 110,
            "Z": 3824,
            "HMR": 144,
            "CX": 34351,
            "CZ": 5184,
            "CCX": 240
          }
        }
      },
      {
        "name": "angle_k_8.kmb",
        "size_bytes": 338912,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 36842,
          "X": 442,
          "CCX": 205,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 205,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 442,
            "HMR": 82,
            "CX": 36842,
            "CZ": 82,
            "CCX": 205
          }
        }
      },
      {
        "name": "angle_k_9.kmb",
        "size_bytes": 330782,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 36104,
          "CCX": 199,
          "X": 160,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 199,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 160,
            "HMR": 82,
            "CX": 36104,
            "CZ": 82,
            "CCX": 199
          }
        }
      },
      {
        "name": "angle_k_10.kmb",
        "size_bytes": 327237,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 35559,
          "X": 432,
          "CCX": 199,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 199,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 432,
            "HMR": 82,
            "CX": 35559,
            "CZ": 82,
            "CCX": 199
          }
        }
      },
      {
        "name": "angle_k_11.kmb",
        "size_bytes": 457173,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 38898,
          "CZ": 5336,
          "Z": 3572,
          "CCX": 238,
          "HMR": 144,
          "X": 106,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 238,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 106,
            "Z": 3572,
            "HMR": 144,
            "CX": 38898,
            "CZ": 5336,
            "CCX": 238
          }
        }
      },
      {
        "name": "angle_k_12.kmb",
        "size_bytes": 341666,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 37173,
          "X": 397,
          "CCX": 205,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 205,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 397,
            "HMR": 82,
            "CX": 37173,
            "CZ": 82,
            "CCX": 205
          }
        }
      },
      {
        "name": "angle_k_13.kmb",
        "size_bytes": 326757,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 35674,
          "CCX": 199,
          "X": 129,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 199,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 129,
            "HMR": 82,
            "CX": 35674,
            "CZ": 82,
            "CCX": 199
          }
        }
      },
      {
        "name": "angle_k_14.kmb",
        "size_bytes": 326605,
        "num_qubits": 128,
        "num_bits": 1,
        "registers": {
          "selection": {
            "count": 11,
            "first": "q0",
            "last": "q10"
          },
          "word_0": {
            "count": 7,
            "first": "q11",
            "last": "q17"
          },
          "word_1": {
            "count": 7,
            "first": "q18",
            "last": "q24"
          },
          "word_2": {
            "count": 7,
            "first": "q25",
            "last": "q31"
          },
          "word_3": {
            "count": 7,
            "first": "q32",
            "last": "q38"
          },
          "word_4": {
            "count": 7,
            "first": "q39",
            "last": "q45"
          }
        },
        "op_counts": {
          "CX": 35666,
          "CCX": 199,
          "X": 113,
          "HMR": 82,
          "CZ": 82,
          "APPEND_TO_REGISTER": 46,
          "REGISTER": 6
        },
        "operation_statistics": {
          "num_toffoli_like": 199,
          "num_z_pow_lvl0": 0,
          "num_z_pow_lvl3": 0,
          "num_z_pow_lvl4": 0,
          "raw": {
            "X": 113,
            "HMR": 82,
            "CX": 35666,
            "CZ": 82,
            "CCX": 199
          }
        }
      }
    ],
    "official_verify_1shot": {
      "status": "PASS",
      "score": 244258684.73074841,
      "lambda_eff": 46.861527858019585,
      "toffoli_count": 12870.0,
      "num_qubits": 405,
      "brot": 7,
      "batch_size": 5,
      "num_circuits": 15,
      "reaction_depth": 1373,
      "num_ops": 591395,
      "verified_shots": 1219,
      "submission_sha256": "dafb776ea535c774fe8a471f8709dca230f2d6094e5ba0db1ad272608560bd8f",
      "resources": {
        "brot": 7,
        "keep_bits": 10,
        "angles_toffoli_per_pass": 3224.0,
        "angles_toffoli": 6448.0,
        "angles_qubits": 128,
        "angles_selection_qubits": 11,
        "angles_persistent_qubits": 35,
        "angles_temporary_qubits": 82,
        "outer_state_prep_toffoli": 335,
        "inner_state_prep_toffoli": 4137,
        "givens_rotations_toffoli": 1950,
        "outer_state_prep_persistent_qubits": 40,
        "outer_state_prep_temporary_qubits": 90,
        "outer_state_prep_qubits": 130,
        "inner_state_prep_persistent_qubits": 43,
        "inner_state_prep_temporary_qubits": 287,
        "inner_state_prep_qubits": 330,
        "heuristic_persistent_qubits": 83,
        "heuristic_temporary_qubits": 287,
        "heuristic_toffoli": 6422,
        "heuristic_qubits": 370,
        "persistent_qubits": 118,
        "temporary_qubits": 287,
        "toffoli": 12870.0,
        "qubits": 405,
        "angles_within_cap": true
      },
      "metrics": {
        "error_1": 0.019999999960002852,
        "error_2": 0.019999999962316405,
        "Lambda": 282.42488303995424,
        "E_SOS": -22144.18824800002,
        "E_gap": 3.914898000020912,
        "lambda_eff": 46.861527858019585,
        "gap_in_domain": true
      }
    },
    "source": "manifest:kozykappa/vqcc-33-62521-sota-apex-tightness-audit",
    "sha256": "4ecfaead6ccf"
  }
]
```

## 4. Top-10 Notebook Excerpts
### `01_kozykappa__vqcc-33-62521-sota-apex-tightness-audit`
Files: `[{"rel": "kernel-metadata.json", "size": 721}, {"rel": "output/submission/dfthcsos/angle_k_0.kmb", "size": 408314}, {"rel": "output/submission/dfthcsos/angle_k_1.kmb", "size": 406293}, {"rel": "output/submission/dfthcsos/angle_k_10.kmb", "size": 327237}, {"rel": "output/submission/dfthcsos/angle_k_11.kmb", "size": 457173}, {"rel": "output/submission/dfthcsos/angle_k_12.kmb", "size": 341666}, {"rel": "output/submission/dfthcsos/angle_k_13.kmb", "size": 326757}, {"rel": "output/submission/dfthcsos/angle_k_14.kmb", "size": 326605}, {"rel": "output/submission/dfthcsos/angle_k_2.kmb", "size": 337876}, {"rel": "output/submission/dfthcsos/angle_k_3.kmb", "size": 330913}, {"rel": "output/submission/dfthcsos/angle_k_4.kmb", "size": 334041}, {"rel": "output/submission/dfthcsos/angle_k_5.kmb", "size": 414805}, {"rel": "output/submission/dfthcsos/angle_k_6.kmb", "size": 341278}, {"rel": "output/submission/dfthcsos/angle_k_7.kmb", "size": 416588}, {"rel": "output/submission/dfthcsos/angle_k_8.kmb", "size": 338912}, {"rel": "output/submission/dfthcsos/angle_k_9.kmb", "size": 330782}, {"rel": "output/submission/dfthcsos/submission.npz", "size": 1855560}, {"rel": "output/submission/dqi.kmb", "size": 1014609960}, {"rel": "output/submission/invsqrt.kmb", "size": 300783}, {"rel": "output/submission.zip", "size": 151346060}, {"rel": "output/tightness_audit.json", "size": 533}, {"rel": "vqcc-33-62521-sota-apex-tightness-audit.ipynb", "size": 32582}, {"rel": "vqcc-33-62521-sota-apex-tightness-audit.log", "size": 8811}]`
```
[markdown]
# VQCC 33.62521 | SOTA Apex + Tightness Audit (credited fork)

**A credited fork** of *Google Quantum AI VQCC 33.62521 SOTA Apex* by **ozertuu**. The staged files (invsqrt `19ac00a3`, DQI `0af13d33`, chemistry `738527f3`), their SHA checks, the official chemistry verification and `submission.zip` are **unchanged**, so this notebook scores the parent's 33.62521.

**What moved since 33.62347:**
* **Chemistry:** 3,224 Toffolis per pass (one fewer than the 3,225 measured below), 12,870 per block, cost **244,258,684.73** after the latest weight refit (both errors at 19.99999996 mHa; 307.2 cheaper than the first 3,224-Toffoli refit at 244,258,991.93).
* **DQI:** a new draw, `0af13d33`.

**What this fork changes:**
* **Lean:** the dashboard figure is removed.
* **Exhaustive Toffoli audit** of invsqrt `19ac00a3` over all 3,133,452 inputs and two measurement seeds, plus a rotation minimax check (report only).
* A final SHA-256 check stops the run with an error if `submission.zip` changed after the parent's cell wrote it.

## Where the frontier was tight (measured by kozykappa on the 33.62341 to 33.62347 files)
* **Chemistry loaders: 0 of 3,225 Toffolis locally removable.** All 15 loaders simulated on all 1,219 addresses, forward and reverse, as the verifier runs them. The cut to 3,224 needed loader re-synthesis, not local cleanup.
* **Weights:** nine tight-margin refits all came out 2.3 to 18.7 cost units worse; C = 44 or 43 breaks 20 mHa.
* **invsqrt `19ac00a3`:** 1,762 Toffoli gates, 1,433.25 run per shot, 48 never run, nothing else removable; rotation minimax leaves about 0.00014.
* **Re-draws:** an invsqrt CX swap scored 33.62343 against 33.62344 on the board. On the DQI, one extra failed shot costs about 0.05, so DQI re-draws are a lottery with a large downside.

**Inputs:** the competition data and `ozertuu/quantum-sim-linalg-cache` (the same as the parent).


[markdown]
## Parent notebook description (ozertuu's original text)

### Google Quantum AI VQCC 33.
... [truncated] ...
) / 'verifiers'
    _inv = Path('/tmp/audit_invsqrt.kmb')
    with zipfile.ZipFile(_ZIP) as z:
        _inv.write_bytes(z.read('invsqrt.kmb'))
    print('auditing invsqrt', _sha(_inv)[:12])
    cats, n_gates, mean_exec = tightness.scan_toffolis(_km, _inv, log=lambda *a: None)
    AUDIT['toffoli_audit'] = {k: len(v) for k, v in cats.items()}
    print(f'Toffoli audit: {n_gates} Toffoli-like gates, {mean_exec:,.4f} run per shot')
    for k, v in cats.items():
        print(f'  {k:52s} {len(v)}')
    _, rep = invfit.optimise_rotations(_km, _inv, max_drop=3, log=lambda *a: None)
    AUDIT['rotation_minimax'] = rep
    print('rotation minimax:', json.dumps({k: rep.get(k) for k in ('status', 'n_rot_before', 'n_rot_after', 'margin_before',
          'margin_after', 'toffoli_equiv_saving_per_shot')}, default=float))
    if 'toffoli_equiv_saving_per_shot' in rep:
        print(f"left on the table: {rep['toffoli_equiv_saving_per_shot'] * rep['qubits']:.6f} in invsqrt cost (not applied)")
except Exception as e:
    print('audit skipped:', repr(e))
json.dump(AUDIT, open(WORK / 'tightness_audit.json', 'w'), indent=1, default=float)

[code]
# The archive must be exactly the parent's: same SHA-256 as when the parent's cell wrote it.
if ZIP_SHA_BEFORE is not None:
    assert _sha(_ZIP) == ZIP_SHA_BEFORE, 'submission.zip changed after the parent wrote it'
    print('submission.zip unchanged by this fork:', ZIP_SHA_BEFORE[:16])

[markdown]
### This fork
The lean cleanup, the tightness findings and the report-only audit are this fork's additions, by **kozykappa**. Every circuit and the portfolio belong to **ozertuu** (this notebook and `ozertuu/quantum-sim-linalg-cache`) and the upstream authors: Syed Asad Ali (original builder), Aaron Flouro (invsqrt `19ac00a3` and the shorter chemistry loaders), Elias T.-H. Shieh (deferred phase repair), maoxin123, goodpjw2008 (loaders, refits, DQI draws), evgendvorkin, tonylica, LogicLab and konradbhopenottaken / The Loose Goose (DQI). Apache-2.0.

```

### `02_dennis6886__quantum-circuits-21-37712-fused-dqi-reproduction`
Files: `[{"rel": "kernel-metadata.json", "size": 768}, {"rel": "output/000-campaign-proof.json", "size": 165}, {"rel": "output/submission.zip", "size": 159488758}, {"rel": "quantum-circuits-21-37712-fused-dqi-reproduction.ipynb", "size": 14698}, {"rel": "quantum-circuits-21-37712-fused-dqi-reproduction.log", "size": 2886}]`
```
[markdown]
## Short loader · reconstruction margin 7.5e-12 Ha

Parent: [areebbb/qai-trim-the-loader-tune-the-circuit-33-62521 V60](https://www.kaggle.com/code/areebbb/qai-trim-the-loader-tune-the-circuit-33-62521?scriptVersionId=379019360). The linked version earned 33.62521 on Kaggle. Its authors and credited upstream contributors provided the starting point. This version receives its own score from Kaggle.

The full upstream notebook documents the individual circuit authors, archive composition and Apache 2.0 notices.

[markdown]
The fixed short-loader releases moved from 33.62520 to 33.62521 with a tighter weight fit. Use the scored Areeb Ali V60 archive (goodpjw2008 V8 coefficients, maoxin123 short loader) and change the chemistry reconstruction margin to 7.5e-12 Ha. The loader words, DQI and inverse-square-root circuits remain byte-identical. Two native verifier seeds check feasibility before packaging. The official submission measures the resulting portfolio. V77 and V78 both scored 33.62521, and the native chemistry cost fell from 244258684.73149854 at 2e-11 Ha to 244258684.73090565 at 1e-11 Ha. Test 7.5e-12 Ha with a tighter projection tolerance, keeping both native seed checks.

[code]
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import shutil
import sys
import tempfile
from types import SimpleNamespace
import zipfile

os.environ['OPENBLAS_NUM_THREADS'] = '2'
os.environ['OMP_NUM_THREADS'] = '2'
import numpy as np
from scipy.optimize import linear_sum_assignment
from threadpoolctl import threadpool_limits

root = Path('/kaggle/input')
comp, = [p for p in root.glob('competitions/*') if p.name == 'google-verifiable-quantum-circuit-compilation']
work = Path(tempfile.mkdtemp(prefix='qcc-refit-'))
verifiers = Path(shutil.copytree(comp / 'verifiers', work / 'verifiers'))
sys.path[:0] = [str(comp / 'kickmix'), str(verifiers)]
os.chdir(verifiers)
from dfthcsos import verify as chem
from dfthcsos.scoreinfra import dfthc_math as
... [truncated] ...
 s in seeds]
        if all(r['status'] == 'PASS' for r in reports):
            return updated, [r['score'] for r in reports]
        return None

    candidates = [project_start(evaluate, point, target)]
    try:
        _, refined = optimize(evaluate, candidates[0], target, {'polish': []}, ((2e-9, 20), (5e-10, 22)))
        candidates.append(refined)
    except (np.linalg.LinAlgError, RuntimeError) as error:
        print('Optimization step stopped:', error)
    accepted = [trial for params in candidates if np.any(params != point)
                and (trial := candidate(params)) is not None]
    assert accepted, 'No distinct refit passed the native chemistry verifier.'
    best, costs = min(accepted, key=lambda x: max(x[1]))
print('Refit margin', 7.5e-12, 'native costs', costs)
buffer = BytesIO()
np.savez(buffer, **best)
with zipfile.ZipFile(archive) as source, zipfile.ZipFile('/kaggle/working/submission.zip', 'w',
                                                       compression=zipfile.ZIP_DEFLATED, compresslevel=5) as dest:
    assert len(source.namelist()) == len(set(source.namelist())) == 18
    for item in source.infolist():
        if item.filename == member:
            dest.writestr(member, buffer.getvalue())
        else:
            with source.open(item) as a, dest.open(item.filename, 'w', force_zip64=True) as b:
                shutil.copyfileobj(a, b, length=8 << 20)


[code]
from pathlib import Path as _proof_path
import hashlib as _proof_hash, json as _proof_json
_proof_file = _proof_path('/kaggle/working') / 'submission.zip'
assert _proof_file.is_file() and _proof_file.stat().st_size > 0
with _proof_file.open('rb') as _proof_handle:
    _proof_sha = _proof_hash.file_digest(_proof_handle, 'sha256').hexdigest()
_proof_doc = dict(tag='1207-drain-qcc-05-379019360', filename=_proof_file.name, sha256=_proof_sha, size=_proof_file.stat().st_size)
_proof_file.with_name('000-campaign-proof.json').write_text(_proof_json.dumps(_proof_doc))
print(_proof_doc)
```

### `03_areebbb__qai-trim-the-loader-tune-the-circuit-33-62521`
Files: `[{"rel": "kernel-metadata.json", "size": 2091}, {"rel": "output/01-archive-audit.png", "size": 41091}, {"rel": "output/02-verifier-headroom.png", "size": 49262}, {"rel": "output/03-fixed-loader-refit.png", "size": 92303}, {"rel": "output/04-errors-and-selection.png", "size": 102219}, {"rel": "output/05-gauge-continuation.png", "size": 125092}, {"rel": "output/NOTICE", "size": 1066}, {"rel": "output/chemistry-verification.json", "size": 3537}, {"rel": "output/crossover-verification.json", "size": 3965}, {"rel": "output/submission.zip", "size": 151346060}, {"rel": "output/v8-verification.json", "size": 5718}, {"rel": "qai-trim-the-loader-tune-the-circuit-33-62521.ipynb", "size": 32985}, {"rel": "qai-trim-the-loader-tune-the-circuit-33-62521.log", "size": 3186}]`
```
[markdown]
# Trim the loader, tune the circuit

**Current submission credit.** Our V59 scored **33.62520** on Kaggle. This run reproduces [goodpjw2008 V8](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521?scriptVersionId=378993603), which scored **33.62521** on the source account. Credit goes to goodpjw2008 for the coefficient refit and portfolio, maoxin123 for the shorter loader, Aaron Flouro for the original bundle, and The Loose Goose for the DQI circuit. The notes below document V59 and the chemistry crossover.

**Reproduction of dennis6886’s *Quantum Circuits 21.37712 | Fused DQI Reproduction*, V74.** Dennis refit the chemistry coefficients starting from **Ozertuu’s *SOTA Apex*** portfolio, which includes **maoxin123’s 3,224-CCX chemistry loader**. I matched Dennis’s published archive SHA-256 and independently reran the official chemistry verifier.

| Our previous confirmed best | dennis6886’s V74 public score | Chemistry verifier cost |
|---|---|---|
| **33.62347** · V58 | **33.62520** | **244,258,787.43** |

The new loader uses one fewer CCX per pass. The full chemistry block goes from **12,872 to 12,870 Toffolis** and stays at **405 qubits**. The loader and coefficient refit together reduce chemistry cost by **37,855.14** versus V58.

[markdown]
## Audit the archive first

I compare the exported file against the SHA-256 that dennis6886 published for V74, then hash all 18 members. The chart shows which members differ from the V58 archive. The independently verified ZIP is exported byte-for-byte.

[code]
from pathlib import Path
from IPython.display import Markdown, display
from matplotlib.colors import ListedColormap
import hashlib
import json
import matplotlib.pyplot as plt
import numpy as np
import zipfile

INPUT = Path("/kaggle/input")
OUTPUT = Path("/kaggle/working")
source = next(INPUT.glob("notebooks/dennis6886/*fused-dqi-reproduction*/submission.zip"))
v56_hashes = {
    "invsqrt.kmb": "19ac00a3612d1d20489b842bd9b4796d2a7f8
... [truncated] ...
k_10.kmb": "4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2",
    "dfthcsos/angle_k_11.kmb": "f4c95d1e12579ebdb119443da1ee36926d0018529904300965176cd47302d38d",
    "dfthcsos/angle_k_12.kmb": "21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e",
    "dfthcsos/angle_k_13.kmb": "88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15",
    "dfthcsos/angle_k_14.kmb": "0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4",
    "dfthcsos/submission.npz": "738527f3287ca96d8083c56514931e71eed9496be7dadbdc3b400f6dbb3ca137"
}
source_v8 = parent
output_zip = out / "submission.zip"
with zipfile.ZipFile(source_v8) as scored, zipfile.ZipFile(output_zip) as crossover:
    assert len(scored.namelist()) == 18 and set(scored.namelist()) == set(expected)
    for name, digest in expected.items():
        with scored.open(name) as member:
            assert hashlib.file_digest(member, "sha256").hexdigest() == digest, name
        if name.startswith("dfthcsos/"):
            assert scored.read(name) == crossover.read(name), name
    with np.load(io.BytesIO(scored.read(factor)), allow_pickle=False) as values:
        assert set(values.files) == {"U", "W", "H2_I", "H1_I", "Hsym_lower", "tree_edges", "angle_words"}
        assert all(np.isfinite(values[key]).all() for key in values.files)
        assert values["angle_words"].dtype.kind in "iu" and np.all((values["angle_words"] >= 0) & (values["angle_words"] < 128))
        assert values["tree_edges"].dtype.kind in "iu" and np.all((values["tree_edges"] >= 0) & (values["tree_edges"] < 76))
source_hash = sha256(source_v8)
shutil.copyfile(source_v8, output_zip)
assert sha256(output_zip) == source_hash
(out / "v8-verification.json").write_text(json.dumps({"source_run": 378993603, "source_public_score": 33.62521, "zip_sha256": source_hash, "member_hashes": expected, "official_chemistry": receipts}, indent=2))
print("VERIFIED_SOURCE_V8", source_hash, output_zip.stat().st_size, cost, flush=True)

```

### `04_alexchilton__33-63-lb-which-circuits-survive-private-salt`
Files: `[{"rel": "33-63-lb-which-circuits-survive-private-salt.ipynb", "size": 657243}, {"rel": "33-63-lb-which-circuits-survive-private-salt.log", "size": 24946}, {"rel": "kernel-metadata.json", "size": 3319}, {"rel": "output/submission.zip", "size": 151346060}]`
```
[markdown]
# 33.63 LB | Which Circuits Survive Private Salt?

The public board is a tie: on 2026-11-14 about 70 teams sat within 0.006 of 27.31, most of them shipping the same few public circuits.
The private board re-runs the official verifiers with a salt nobody knows. A circuit that passes at the default salt can fail there, and one failed task scores the whole submission 0.
So the question that decides the private board is not "which circuit is cheapest" but "which cheap circuit still passes on another salt".

This notebook ships the cheapest verified circuit for each task, as the gold notebook does, and checks them with the official verifiers at 8 salts (table near the end).
It is the short companion of [24.94 LB: Verified Three-Task Portfolio](https://www.kaggle.com/code/alexchilton/24-94-lb-verified-three-task-portfolio), which keeps the full history, every failed idea and the circuit anatomy.

None of the circuits is ours: every author is named in the credits, and each pick is printed by the code below.

[markdown]
## Where we are

| task | best public cost | ratio to the reference | what limits it (measured) |
|---|---|---|---|
| invsqrt | about 60,128 | 34.5 | 36 qubits (from v78 19ac00a3: Aaron Flouro's 19ac00a3 from [Aaron Flouro, *Pushing the limits bundle (Apache-2.0)*](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0) ([Aaron Flouro's dataset vqcc-33-62172-bundle](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle), their submission 59261581, public score 33.62172): their text: Elias T.-H. Shieh's deferred phase repair and second pass on maoxin123's 36-qubit c52e0b94, re-implemented from the edits published in goodpjw2008's notebook, plus their own "Win A" edit; 1,433.25 Toffolis and 4.5 T per shot, 33 rotations (goodpjw2008's log); cost 60,127.7864 at the default salt, 17.9828 below 4c903fac; goodpjw2008's 2026-12-02 18:21 UTC run ships it (verified on Kaggle, Kaggle verify run 20261202-1920); v76 and v77 shi
... [truncated] ...
y96314, *QuantumAI* (GitHub)](https://github.com/jday96314/QuantumAI), round 6 |
| dqi | rebuild of that decoder, and its 883-qubit reverse synthesis (section 4c) | ours |
| dqi | the earlier decoder (v17–v27 port, section 3b): truncated Berlekamp–Massey, contracted Forney, Ψ = 1/σ′ mod σ, and the compiler that builds it | Gu, Kemeny, Yelin & Lukin, [arXiv:2610.22367](https://arxiv.org/abs/2610.22367), [andigu/uncompute](https://github.com/andigu/uncompute) (Apache-2.0) |
| dqi | **port (3b)**: per-shot masks as bit-conditioned CXs, the field isomorphism, the op-stream → kickmix translation | ours |
| dqi | four scheduling gadgets in the port (top_first, pebble_last, norm_pebble, borrow_template): 1,837 → 1,789 qubits | [Kozykorpesh (kozykappa), *Quantum AI LB 6.68108*](https://www.kaggle.com/code/kozykappa/quantum-ai-lb-score-6-68108) (Apache-2.0) |
| dqi | the best public decoder (section 2b's analysis; fallback if the port fails): compiled dynamic-mask decoder, bounded Boolean-polynomial simplification | k256.dev; [anazemcev, *Open QROM*](https://www.kaggle.com/code/anazemcev/quantum-circuits-open-qrom-measured-gains) |
| dfthcsos | optimised sparse SOS factors; banked two-address XOR QROM | [anazemcev](https://www.kaggle.com/code/anazemcev/quantum-circuits-open-qrom-measured-gains); [Kozykorpesh (kozykappa)](https://www.kaggle.com/code/kozykappa/quantum-ai-compact-arithmetic-banked-qrom) |

Candidate row `kaliden 24.59425` is [Kaliden Aiarys](https://www.kaggle.com/code/kalidenaiarys/quantum-circuit-compilation-public-lb-24-59425)'s repackaged archive; they do not state its origin and credit SomeJoint's 24.59 Chem Refit. Its chemistry weights (4a3f4926) are the cheapest verified here on 2026-11-04 20:00 CET; we do not know who fitted them.

kickmix, the verifiers and the reference circuits are Google Quantum AI's
([paper](https://arxiv.org/abs/2610.23832)). The cost-anatomy tables read kickmix's own `flame_chart_svg`.

*If this helped, an upvote is appreciated.*
```

### `05_ozertuu__google-quantum-ai-vqcc-33-62521-sota-apex`
Files: `[{"rel": "google-quantum-ai-vqcc-33-62521-sota-apex.ipynb", "size": 7918}, {"rel": "google-quantum-ai-vqcc-33-62521-sota-apex.log", "size": 7568}, {"rel": "kernel-metadata.json", "size": 817}, {"rel": "output/sota_apex_dashboard.png", "size": 82794}, {"rel": "output/submission/dfthcsos/angle_k_0.kmb", "size": 408314}, {"rel": "output/submission/dfthcsos/angle_k_1.kmb", "size": 406293}, {"rel": "output/submission/dfthcsos/angle_k_10.kmb", "size": 327237}, {"rel": "output/submission/dfthcsos/angle_k_11.kmb", "size": 457173}, {"rel": "output/submission/dfthcsos/angle_k_12.kmb", "size": 341666}, {"rel": "output/submission/dfthcsos/angle_k_13.kmb", "size": 326757}, {"rel": "output/submission/dfthcsos/angle_k_14.kmb", "size": 326605}, {"rel": "output/submission/dfthcsos/angle_k_2.kmb", "size": 337876}, {"rel": "output/submission/dfthcsos/angle_k_3.kmb", "size": 330913}, {"rel": "output/submission/dfthcsos/angle_k_4.kmb", "size": 334041}, {"rel": "output/submission/dfthcsos/angle_k_5.kmb", "size": 414805}, {"rel": "output/submission/dfthcsos/angle_k_6.kmb", "size": 341278}, {"rel": "output/submission/dfthcsos/angle_k_7.kmb", "size": 416588}, {"rel": "output/submission/dfthcsos/angle_k_8.kmb", "size": 338912}, {"rel": "output/submission/dfthcsos/angle_k_9.kmb", "size": 330782}, {"rel": "output/submission/dfthcsos/submission.npz", "size": 1855560}, {"rel": "output/submission/dqi.kmb", "size": 1014609960}, {"rel": "output/submission/invsqrt.kmb", "size": 300783}, {"rel": "output/submission.zip", "size": 151346060}]`
```
[markdown]
# Google Quantum AI VQCC 33.62521 SOTA Apex

> **100% Transparent, Offline-Reproducible & Verifier-Checked SOTA Portfolio**  
> Powered by public dataset [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache).

### Portfolio Summary (Public LB: **33.62521**)

| Task | Circuit / Artifact | SHA-256 Prefix | Key Metric | Official Verifier Score |
| :--- | :--- | :--- | :--- | ---: |
| **Chemistry (`dfthcsos`)** | 15 Angle Loaders + Refitted `W` | `738527f3` | $T = 13,108$, $Q = 405$, $\lambda_{\text{eff}} = 46.8615278580$ | **244,258,684.73** |
| **Inverse Sqrt (`invsqrt`)** | 37-Qubit Optimized Circuit | `19ac00a3` | $T_{\text{eq}} = 1,639.42$, $Q = 37$, 200.5M shots | **60,127.79** |
| **DQI (`dqi`)** | 900-Qubit Rewritten DQI (5-salt PASS) | `0af13d33` | $T = 316,113.35$, $Q = 900$, `0` phase errors | **305,026,837,208.25** |

### Progression Milestones
`33.25906` → `33.28959` → `33.29000` → `33.29008` → `33.29012` → `33.29022` → `33.31053` → `33.31065` → `33.31068` → `33.31090` → **33.62521**


[code]
# Setup environment, paths, and dataset discovery
import os, sys, shutil, glob, hashlib, zipfile, json, time
import numpy as np

T0 = time.time()
def log(*a): print(f'[{time.strftime("%H:%M:%S")}]', *a, flush=True)

COMP = next(p for p in [
    '/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation',
    '/kaggle/input/google-verifiable-quantum-circuit-compilation',
] if os.path.isdir(p))
VER = COMP + '/verifiers'
KICK = COMP + '/kickmix'
sys.path[:0] = [KICK, VER]

CACHE_DIR = None
for root, dirs, files in os.walk('/kaggle/input'):
    if 'quantum-sim-linalg-cache' in root and 'invsqrt.kmb' in files and 'dqi.kmb' in files:
        CACHE_DIR = root
        break
if CACHE_DIR is None:
    for root, dirs, files in os.walk('/kaggle/input'):
        if 'invsqrt.kmb' in files and 'dqi.kmb' in files:
            CACHE_DIR = root
            break
assert CACHE_DIR is not None, 'Could not find quant
... [truncated] ...
n [0, 3, 4, len(lb_vals) - 1]:
    axes[0].annotate(f'{lb_vals[idx]:.5f}', (idx, lb_vals[idx]),
                     textcoords='offset points', xytext=(0, 8), ha='center', fontsize=8.5, fontweight='bold')

# Panel 2: Chemistry Angle Loader Sizes (angle_k_0 .. angle_k_14)
k_ids = list(range(15))
k_sizes_kb = [os.path.getsize(f'{SUB_DIR}/dfthcsos/angle_k_{k}.kmb') / 1024.0 for k in k_ids]
colors = ['#1baf7a' if s < 60 else '#2a78d6' for s in k_sizes_kb]
axes[1].bar(k_ids, k_sizes_kb, color=colors, edgecolor='#1e293b', linewidth=0.5)
axes[1].set_title(f'Chemistry Angle Loaders Size Profile (T={chem_res["toffoli_count"]:.0f}, λ_eff={chem_res["lambda_eff"]:.6f})', fontweight='bold', pad=10)
axes[1].set_xlabel('Angle Loader Index (k)')
axes[1].set_ylabel('Circuit Size (KB)')
axes[1].set_xticks(k_ids)

plt.tight_layout()
plt.savefig('/kaggle/working/sota_apex_dashboard.png', dpi=130, bbox_inches='tight')
plt.show()


[code]
# Package verified submission.zip
OUT_ZIP = '/kaggle/working/submission.zip'
if os.path.exists(OUT_ZIP):
    os.remove(OUT_ZIP)

with zipfile.ZipFile(OUT_ZIP, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(SUB_DIR):
        for f in sorted(files):
            p = os.path.join(root, f)
            arcname = os.path.relpath(p, SUB_DIR)
            zf.write(p, arcname)

zip_mb = os.path.getsize(OUT_ZIP) / (1024 * 1024)
log(f'Created {OUT_ZIP} ({zip_mb:.2f} MB) in {time.time() - T0:.1f}s.')


[markdown]
### Credits & Acknowledgments
- **Chemistry (`dfthcsos`)**: `goodpjw2008` (word-descent & shorter chemistry loaders) and `maoxin123`.
- **Inverse Square Root (`invsqrt`)**: `maoxin123` & `evgendvorkin` (37-qubit `60,658.40` circuit).
- **DQI (`dqi`)**: `tonylica`, `LogicLab`, and `konradbhopenottaken` (`6f292c66`, verified across 5 independent salts).
- **Public Cache**: [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache) — kept public for full community reproducibility.

```

### `06_mzishran__google-quantum-ai-short-loader-and-exact-refit`
Files: `[{"rel": "google-quantum-ai-short-loader-and-exact-refit.ipynb", "size": 502723}, {"rel": "google-quantum-ai-short-loader-and-exact-refit.log", "size": 8345}, {"rel": "kernel-metadata.json", "size": 977}, {"rel": "output/submission.zip", "size": 151346060}, {"rel": "output/upstream/aaronflouro/NOTICE.txt", "size": 1717}, {"rel": "output/upstream/konrad/NOTICE", "size": 1066}, {"rel": "output/verification.json", "size": 6728}]`
```
[markdown]
# Google Quantum AI | Short Loader and Exact Refit

| Portfolio | Score | Evidence |
|---|---:|---|
| Ozertuu V110 | 33.62519 | Earlier reported public result |
| goodpjw2008 V8 | 33.62521 | Public result reported by the attached source |
| Our V17 | 33.62521 | Reproduction target |

Run on CPU with the competition and both datasets attached.

- [Competition data](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/data)
- [Aaron Flouro’s bundle](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle)
- [Konrad’s DQI dataset](https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi)

The build finds these files by size and SHA-256. The previous Ozertuu ZIP and private dataset can be detached from this draft.

[code]
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(7, 2.8), layout="constrained")
ax.barh(["Source V7", "Source V8"], [0, 174], color=["#94a3b8", "#0f766e"])
ax.set(xlim=(0, 220), xlabel="Reported public gain vs. source V7 (× 0.00001)")
for i, (x, label) in enumerate([(0, "33.62347"), (174, "33.62521")]):
    ax.annotate(label, (x, i), xytext=(5, 0), textcoords="offset points", va="center")
plt.show()

[markdown]
## What moved the score

The source reports 238 Toffolis per pass for maoxin123’s loader 11, down from 239, with the same angle words. The chemistry sequence uses the loaders twice, so the full count drops from 12,872 to 12,870. At fixed coefficients and other task costs, multiplying 33.62347 by the cube root of 12,872 divided by 12,870 gives approximately **33.62521**.

The previous blend search hit the energy-gap floor and the reconstruction-error limits. This build restores the published fitted weights exactly. The coefficient delta represents a bitwise XOR applied to the pinned parent arrays. For example, a parent bit pattern ending in 0101 combined with a mask ending in 0011 gives 0110. The recovered arrays and loader replacement are checked against the sou
... [truncated] ...
ebook): a constrained refit of our version-50 weights (`a15f8e88`, also published by **ozertuu** in `ozertuu/quantum-sim-linalg-cache`); **jinusun**, [Slack-Tightened Chem + Audit](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit), for showing that HW-32 left slack on the gates | Apache-2.0 |
| starting weights of version 4 | **prvsiyan**, [Verifier-Guided Quantum Circuit Optimization](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization): a refit of our version-3 table (`e7e71e75`, in dataset `prvsiyan/vqcc-frontier-components`), credited there to Syed Asad Ali, Aaron Flouro, goodpjw2008 and Areeb Ali | Apache-2.0 |
| the weights of this notebook | **goodpjw2008**: the smoothed one-norm continuation with the zero eigenvalue held, Givens gauge sweeps and OWL-QN on the exact one-norm (sections 3 and 5) | Apache-2.0 |

Earlier work by **goodpjw2008** includes the dead-word loaders, the word descent and the refits of versions 49 and 50 of [QCC | Shorter Chemistry Loaders](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285). The analysis of section 1 uses the public outputs of the notebooks it names, by **alex chilton**, **Ertuğrul Özer (ozertuu)**, **manwithacat**, **Areeb Ali**, **prvsiyan**, **Atakan Aldemir**, **Asterios Panoras** and **jinusun**; the note of version 8 uses those of **maoxin123**, **Kydyrbek Kozykorpesh (kozykappa)** and **Areeb Ali**.

This notebook and its embedded weights are released under the Apache License, Version 2.0. The third-party components keep their notices and attributions above.

- **goodpjw2008** published the V8 reconstruction and embedded weights used here. [Past the One-Norm Kink](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521)
- **Google Quantum AI** provides the official verifiers. [Competition evaluation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview/evaluation)
```

### `07_mizeroluckygall__quantum-circuits-33-62521-one-norm-kink-loader`
Files: `[{"rel": "kernel-metadata.json", "size": 798}, {"rel": "output/SOURCE_CREDITS.md", "size": 1097}, {"rel": "output/SYED_ASAD_ALI_NOTICE", "size": 1066}, {"rel": "output/receipt.json", "size": 6909}, {"rel": "output/submission.zip", "size": 151346060}, {"rel": "quantum-circuits-33-62521-one-norm-kink-loader.ipynb", "size": 592196}, {"rel": "quantum-circuits-33-62521-one-norm-kink-loader.log", "size": 11056}]`
```
[markdown]
# Quantum Circuits | 33.62521 One-Norm Kink Loader

This notebook is a runnable walkthrough of goodpjw2008's public notebook "QCC | Past the One-Norm Kink | LB 33.62521" (version 8). Version 8 adds maoxin123's new chemistry loader 11, which loads exactly the same angle words with one Toffoli fewer per pass. That cuts the chemistry total from 12,872 to 12,870 Toffolis, and combined with goodpjw2008's weights it projects to **33.62521**, worked out from version 7's measured 33.62347. The leading public notebooks submit nearly the same files. They all use Aaron Flouro's invsqrt `19ac00a3` and his chemistry loaders. They differ only in the DQI they use and in the 51,840 continuous chemistry weights, so those weights decide the order. goodpjw2008 compares the leading notebooks file by file and prices every lever of the score. He then refits the weights in a way that gets past the point where earlier refits stopped. Version 4 starts from prvsiyan's public refit of his own version 3 table and adds an OWL-QN step on the exact one-norm, which sets more weights to exactly zero. The result is the lowest λ_eff so far, 46.861527858, just below prvsiyan's 46.861532731. Version 7 keeps that table and changes only the bytes of the DQI, not its circuit, which gives it a luckier public draw: 33.62347 instead of 33.62344. Version 8 keeps all of that and swaps in maoxin123's loader 11.

The notebook rebuilds all 18 files from two public datasets. Aaron Flouro's bundle provides the invsqrt, the loaders and his table, and maoxin123's loader 11 is stored in the notebook; Konrad's dataset provides the DQI `3fb3bafb`, which the notebook re-draws as `0af13d33`. goodpjw2008's weights are stored in the cell as an exact difference from Aaron's, and every file is checked by SHA-256. The three unmodified official verifiers then run on the files, with Aaron's own weights as a control, and the notebook writes `submission.zip` to `/kaggle/working`. The refit code is included too, switched
... [truncated] ...
he inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry\n  loader compiler, and all circuits built from them are the original work of Syed Asad Ali\n  (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).\n- Any redistribution of these files, or of works derived from them at any number of steps\n  removed (a fork of a fork of a fork, however many levels down), must include this NOTICE (or\n  its full attribution text) in a readable place, and must name "Syed Asad Ali" as the original\n  builder in its credit or lineage line, before any later contributors.\n- Improvements by others are welcome; please credit them after the original builder.\n')
(_out / 'SOURCE_CREDITS.md').write_text(
    '# Source credits\n\n'
    'The code of this notebook is taken unchanged from goodpjw2008\'s public notebook "QCC | Past the One-Norm Kink | LB 33.62521" '
    '(version 8, Apache-2.0).\n\n'
    'Original builder of the invsqrt, DQI and chemistry lines: Syed Asad Ali (see SYED_ASAD_ALI_NOTICE).\n'
    'invsqrt 19ac00a3: Aaron Flouro\'s team (CCZ fold) on Elias T.-H. Shieh\'s deferred phase repair and second pass of maoxin123\'s 36-qubit c52e0b94.\n'
    'dqi 0af13d33: Konrad\'s 3fb3bafb with one pair of commuting CX gates swapped by goodpjw2008 (same circuit, new draw); Konrad / The Loose Goose (selector) on Tony Li\'s decoder, with rewrites by goodpjw2008, logiclab, evgendvorkin and ozertuu.\n'
    'dfthcsos: Aaron Flouro\'s team\'s table and loaders 0-10 and 12-14, with maoxin123\'s loader 11 f4c95d1e (3,224 Toffolis per pass in all); weights W and H2_I refitted by goodpjw2008 '
    '(smoothed one-norm continuation, OWL-QN and a zero kick), starting from prvsiyan\'s refit e7e71e75, after refits by manwithacat (HW-32), jinusun and Atakan Aldemir.\n\n'
    'This walkthrough adds explanation and a live verifier check only, and claims none of the circuits.\n')
print('wrote', _out / 'SYED_ASAD_ALI_NOTICE', 'and', _out / 'SOURCE_CREDITS.md')
```

### `08_ghazarosbarseghyan91__vqcc-eda-errors-ablation-explainability-etc`
Files: `[{"rel": "kernel-metadata.json", "size": 838}, {"rel": "output/submission.zip", "size": 151421491}, {"rel": "vqcc-eda-errors-ablation-explainability-etc.ipynb", "size": 138635}, {"rel": "vqcc-eda-errors-ablation-explainability-etc.log", "size": 46975}]`
```
[markdown]
# VQCC 33.62521: EDA, hypotheses, error analysis, ablation, drift and explainability

This notebook takes apart our best submission on the public leaderboard of
[Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation),
**33.62521** (submission 59488083, 2026-12-07 10:49), and the chain of public parts that led to it from 33.17067.
Every cost below comes from the **official verifiers** shipped with the competition, run in this notebook, and the
notebook writes `submission.zip` only when all three verifiers pass (Section 10). Section 9 checks the public parts
published after this set and swaps in any that verify cheaper. Each daily version is one iteration of that loop
(this one: 2026-12-07 #2).

| task | file | from |
|---|---|---|
| inverse square root | `invsqrt.kmb` 19ac00a3 | public notebook lestep/vqcc-hybrid-v36 |
| DQI | `dqi.kmb` 0af13d33 | public notebook goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62347 |
| chemistry | `dfthcsos/submission.npz` c31683db | public notebook dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction |

Our previous best, **33.62520**, is kept as the newest predecessor. **None of the circuits is our design**:
our part is picking, checking and combining them, and the analysis below. Files: dataset
[vqcc-33-29009-portfolio-and-ablation](https://www.kaggle.com/datasets/ghazarosbarseghyan91/vqcc-33-29009-portfolio-and-ablation).

**Contents**
1. Score anatomy and leaderboard drift
2. EDA: the circuits and the chemistry word table
3. Hypotheses, stated before the experiments
4. Error analysis: inverse square root tolerance, DQI failures across salts, chemistry gates
5. Ablation and part drift: each part swapped for its predecessors
6. Explainability: what drives cost inside each task, and whether a coded-word gauge lowers it
7. Findings: each hypothesis against its result
8. Knowledge graph: from these results to the next experiment
9. Upgrade: the newest
... [truncated] ...
assembled set failed a verifier) only when:

- the three official verifiers above returned `PASS` for it;
- every part still matches its pinned SHA-256 prefix.

It runs even if an optional section above hit the wall-clock limit, because it verifies again where needed. A DQI shot
that fails on this notebook's salt is printed, not blocking: the leaderboard draws its own shots with its own salt.


[code]
def write_submission():
    out = Path('/kaggle/working/submission.zip')
    if out.exists():
        out.unlink()
    res = {t: verify(SUBMIT, t) for t in REF}
    for t, r in res.items():
        extra = f", failures {r['value_errors']}+{r['phase_errors']}" if t == 'dqi' else ''
        print(f'{t:9} {r["status"]} cost {float(r["score"]):,.4f}{extra}')
    bad = {t: r['status'] for t, r in res.items() if str(r['status']).upper() != 'PASS'}
    if bad:
        print('NOT writing submission.zip, failed:', bad); return
    d = SETS[SUBMIT]
    files = sorted(p for p in d.rglob('*') if p.is_file() and p.suffix in ('.kmb', '.npz'))
    names = [p.relative_to(d).as_posix() for p in files]
    for part, pre in PINS[SUBMIT].items():
        assert part in names, f'{part} missing'
        got = hashlib.sha256((d / part).read_bytes()).hexdigest()
        assert got.startswith(pre), f'{part} is {got[:8]}, expected {pre}'
    assert 'invsqrt.kmb' in names and 'dqi.kmb' in names and sum(n.startswith('dfthcsos/angle_k_') for n in names) == 15, names
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for p, n in zip(files, names):
            z.write(p, n)
    with zipfile.ZipFile(out) as z:
        assert sorted(z.namelist()) == names and z.testzip() is None
    print(f'wrote {out} from {SUBMIT} {PINS[SUBMIT]} ({out.stat().st_size:,} bytes, {len(names)} files); geometric mean on this salt {gm({t: float(r["score"]) for t, r in res.items()}):.5f}')

T0 = time.time()          # the submission step is never skipped by the wall-clock guard
section(write_submission)

```

### `09_lestep__vqcc-hybrid-v36`
Files: `[{"rel": "kernel-metadata.json", "size": 923}, {"rel": "output/_res_alexchilton_dfthcsos_default.json", "size": 462}, {"rel": "output/_res_alexchilton_dfthcsos_private_alpha.json", "size": 462}, {"rel": "output/_res_alexchilton_dfthcsos_private_beta.json", "size": 461}, {"rel": "output/_res_alexchilton_dfthcsos_private_gamma.json", "size": 462}, {"rel": "output/_res_alexchilton_dqi_default.json", "size": 418}, {"rel": "output/_res_alexchilton_dqi_private_alpha.json", "size": 420}, {"rel": "output/_res_alexchilton_dqi_private_beta.json", "size": 420}, {"rel": "output/_res_alexchilton_dqi_private_gamma.json", "size": 420}, {"rel": "output/_res_alexchilton_invsqrt_default.json", "size": 438}, {"rel": "output/_res_alexchilton_invsqrt_private_alpha.json", "size": 438}, {"rel": "output/_res_alexchilton_invsqrt_private_beta.json", "size": 442}, {"rel": "output/_res_alexchilton_invsqrt_private_gamma.json", "size": 443}, {"rel": "output/_res_goodpjw2008_dfthcsos_default.json", "size": 461}, {"rel": "output/_res_goodpjw2008_dfthcsos_private_alpha.json", "size": 462}, {"rel": "output/_res_goodpjw2008_dfthcsos_private_beta.json", "size": 461}, {"rel": "output/_res_goodpjw2008_dfthcsos_private_gamma.json", "size": 462}, {"rel": "output/_res_goodpjw2008_dqi_default.json", "size": 417}, {"rel": "output/_res_goodpjw2008_dqi_private_alpha.json", "size": 420}, {"rel": "output/_res_goodpjw2008_dqi_private_beta.json", "size": 420}, {"rel": "output/_res_goodpjw2008_dqi_private_gamma.json", "size": 419}, {"rel": "output/_res_goodpjw2008_invsqrt_default.json", "size": 443}, {"rel": "output/_res_goodpjw2008_invsqrt_private_alpha.json", "size": 442}, {"rel": "output/_res_goodpjw2008_invsqrt_private_beta.json", "size": 442}, {"rel": "output/_res_goodpjw2008_invsqrt_private_gamma.json", "size": 443}, {"rel": "output/_res_hybrid_dfthcsos_default.json", "size": 462}, {"rel": "output/_res_hybrid_dfthcsos_private_alpha.json", "size": 462}, {"rel": "output/_res_hybrid_dfthcsos_private_beta.json", "size": 462}, {"rel": "output/_res_hybrid_dfthcsos_private_gamma.json", "size": 462}, {"rel": "output/_res_hybrid_dqi_default.json", "size": 418}, {"rel": "output/_res_hybrid_dqi_private_alpha.json", "size": 419}, {"rel": "output/_res_hybrid_dqi_private_beta.json", "size": 419}, {"rel": "output/_res_hybrid_dqi_private_gamma.json", "size": 420}, {"rel": "output/_res_hybrid_invsqrt_default.json", "size": 443}, {"rel": "output/_res_hybrid_invsqrt_private_alpha.json", "size": 441}, {"rel": "output/_res_hybrid_invsqrt_private_beta.json", "size": 438}, {"rel": "output/_res_hybrid_invsqrt_private_gamma.json", "size": 443}, {"rel": "output/hybrid/dfthcsos/angle_k_0.kmb", "size": 408314}, {"rel": "output/hybrid/dfthcsos/angle_k_1.kmb", "size": 406293}, {"rel": "output/hybrid/dfthcsos/angle_k_10.kmb", "size": 327237}, {"rel": "output/hybrid/dfthcsos/angle_k_11.kmb", "size": 457173}, {"rel": "output/hybrid/dfthcsos/angle_k_12.kmb", "size": 341666}, {"rel": "output/hybrid/dfthcsos/angle_k_13.kmb", "size": 326757}, {"rel": "output/hybrid/dfthcsos/angle_k_14.kmb", "size": 326605}, {"rel": "output/hybrid/dfthcsos/angle_k_2.kmb", "size": 337876}, {"rel": "output/hybrid/dfthcsos/angle_k_3.kmb", "size": 330913}, {"rel": "output/hybrid/dfthcsos/angle_k_4.kmb", "size": 334041}, {"rel": "output/hybrid/dfthcsos/angle_k_5.kmb", "size": 414805}, {"rel": "output/hybrid/dfthcsos/angle_k_6.kmb", "size": 341278}, {"rel": "output/hybrid/dfthcsos/angle_k_7.kmb", "size": 416588}, {"rel": "output/hybrid/dfthcsos/angle_k_8.kmb", "size": 338912}, {"rel": "output/hybrid/dfthcsos/angle_k_9.kmb", "size": 330782}, {"rel": "output/hybrid/dfthcsos/submission.npz", "size": 1855560}, {"rel": "output/hybrid/dqi.kmb", "size": 1014609960}, {"rel": "output/hybrid/invsqrt.kmb", "size": 300783}, {"rel": "output/portfolio_ranking.csv", "size": 204}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_0.kmb", "size": 408314}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_1.kmb", "size": 406293}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_10.kmb", "size": 327237}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_11.kmb", "size": 457173}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_12.kmb", "size": 341666}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_13.kmb", "size": 326757}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_14.kmb", "size": 326605}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_2.kmb", "size": 337876}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_3.kmb", "size": 330913}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_4.kmb", "size": 334041}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_5.kmb", "size": 414805}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_6.kmb", "size": 341278}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_7.kmb", "size": 416588}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_8.kmb", "size": 338912}, {"rel": "output/portfolios/alexchilton/dfthcsos/angle_k_9.kmb", "size": 330782}, {"rel": "output/portfolios/alexchilton/dfthcsos/submission.npz", "size": 1855560}, {"rel": "output/portfolios/alexchilton/dqi.kmb", "size": 1014609960}, {"rel": "output/portfolios/alexchilton/invsqrt.kmb", "size": 300783}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_0.kmb", "size": 408314}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_1.kmb", "size": 406293}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_10.kmb", "size": 327237}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_11.kmb", "size": 457173}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_12.kmb", "size": 341666}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_13.kmb", "size": 326757}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_14.kmb", "size": 326605}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_2.kmb", "size": 337876}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_3.kmb", "size": 330913}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_4.kmb", "size": 334041}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_5.kmb", "size": 414805}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_6.kmb", "size": 341278}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_7.kmb", "size": 416588}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_8.kmb", "size": 338912}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/angle_k_9.kmb", "size": 330782}, {"rel": "output/portfolios/goodpjw2008/dfthcsos/submission.npz", "size": 1855560}, {"rel": "output/portfolios/goodpjw2008/dqi.kmb", "size": 1014609960}, {"rel": "output/portfolios/goodpjw2008/invsqrt.kmb", "size": 300783}, {"rel": "output/submission.zip", "size": 151346060}, {"rel": "output/submission_hybrid.zip", "size": 151346060}, {"rel": "output/survival_table.csv", "size": 763}, {"rel": "output/verification_table.csv", "size": 8203}, {"rel": "output/verified_cache.json", "size": 18203}, {"rel": "output/worker.py", "size": 1699}, {"rel": "vqcc-hybrid-v36.ipynb", "size": 30459}, {"rel": "vqcc-hybrid-v36.log", "size": 60999}]`
```
[markdown]
Block-by-block description of the script

Block 0. Imports and environment discovery
Detects whether the code runs on Kaggle (/kaggle/input exists). Locates the root folder of the google-verifiable-quantum-circuit-compilation competition and its kickmix and verifiers subfolders. Adds kickmix to sys.path and imports the kickmix module. Sets the working directory: /kaggle/working on Kaggle, ../out locally.

Block 1. Portfolio selection + version and hash checks
PORTFOLIO_WHITELIST — list of (substring in ZIP path, portfolio label) pairs. Currently two portfolios are active: alex_33_32 and maoxin_33_314 (the rest are commented out).
PUB_ZIPS — all submission.zip and .qzip files found under /kaggle/input.
get_notebook_version() — reads kernel-metadata.json and receipt.json next to the ZIP, extracts version, update date, and receipt.
sha256_file() — streaming SHA-256 of a file.
For each ZIP whose path contains a whitelist substring:
the portfolio label is determined;
version and receipt.json are read; if receipt contains submission_sha256 (at top level or under root), it is stored in EXPECTED_ZIP_HASHES;
the actual SHA-256 of the ZIP is computed and compared to the reference (on mismatch — a possible-tampering warning, but execution continues);
the ZIP is extracted to WORK/portfolios/<label> (the old folder is removed);
the portfolio is accepted only if invsqrt.kmb, dqi.kmb, and the dfthcsos/ folder are present after extraction.
Output: PORTFOLIOS (label → path), VERSION_INFO, EXPECTED_ZIP_HASHES.

Block 2. Results cache
CACHE_PATH = WORK/verified_cache.json. If the file exists it is loaded, otherwise CACHE = {}.
cache_key(portfolio, task, salt) → string "portfolio||task||salt".
cache_get() — reads a record (no special SKIP handling).
cache_set() — atomic write via .tmp + replace (written on every result).

Block 3. Running verifiers via subprocess
ENV — environment with PYTHONPATH=VER:KICKMIX_DIR, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1.
WORKER — generated 
... [truncated] ...
14 | 37-qubit invsqrt at 60,639](URL) by [maoxin123](https://www.kaggle.com/maoxin123). This notebook is an alternative source for the invsqrt.kmb component. It is released under the Apache 2.0 license. The invsqrt.kmb is credited to maoxin123 and the upstream authors listed in the notebook's credits.

[QCC 33.2905 | 3-Task SOTA Portfolio & Visual Guide](URL) by [rishabhbafnaiiitd](https://www.kaggle.com/rishabhbafnaiiitd). This notebook is an alternative source for the dfthcsos/ component. The notebook does not state an explicit license on its page; it is included here as publicly shared competition output. All circuits within are credited to rishabhbafnaiiitd and the upstream authors referenced in that notebook.

[VQCC Verified 3357 Loader Portfolio](https://www.kaggle.com/code/varianceofx/vqcc-verified-3357-loader-portfolio) by [varianceofx](https://www.kaggle.com/varianceofx). This notebook is an alternative source for the dfthcsos/ component (3357-Toffoli loaders). The notebook does not state an explicit license on its page; it is included here as publicly shared competition output.

[VQCC 33.102 LB | DAG Splicing & Visual Guide](https://www.kaggle.com/code/boristown/vqcc-33-102-lb-dag-splicing-visual-guide) by [boristown](https://www.kaggle.com/boristown) (team 暗黑AGI). This notebook is the source of the dqi.kmb component. It is released under the Apache 2.0 license. The dqi.kmb is credited to tonylica / Entangled Team and the upstream authors listed in the notebook's NOTICE file.

License Summary:

Upstream credits: Each source notebook references and builds upon public work from other competition participants. Please refer to each notebook's own credits section (and receipt.json, if present) for the full list of upstream authors and their licenses.

receipt.json: This file contains verification metadata (status, score, hashes) for the included submission.zip. It is provided for transparency and does not alter the upstream licenses of the circuits themselves.

```

### `10_goodpjw2008__qcc-past-the-one-norm-kink-lb-33-62521`
Files: `[{"rel": "kernel-metadata.json", "size": 773}, {"rel": "output/receipt.json", "size": 6909}, {"rel": "output/submission.zip", "size": 151346060}, {"rel": "qcc-past-the-one-norm-kink-lb-33-62521.ipynb", "size": 593146}, {"rel": "qcc-past-the-one-norm-kink-lb-33-62521.log", "size": 11473}]`
```
[code]
# Headline figure (numbers measured offline with the official verifiers; the cells below rebuild every file and verify it)
import json
import matplotlib.pyplot as plt
H = json.loads('{"lineage":[{"label":"Aaron Flouro’s own weights","lam":46.865644404544625},{"label":"goodpjw2008 version 49","lam":46.86535117747204},{"label":"goodpjw2008 version 50","lam":46.8639828557869},{"label":"manwithacat HW-32","lam":46.86271507145939},{"label":"jinusun","lam":46.862628693},{"label":"this notebook, version 1","lam":46.861869656186535},{"label":"this notebook, version 2","lam":46.86166517187598},{"label":"this notebook, version 3","lam":46.861619171313826},{"label":"maoxin123, 6 Dec (10⁻⁶ margin)","lam":46.861586794642555},{"label":"table 2324e5f4, 6 Dec","lam":46.86154756156029},{"label":"prvsiyan","lam":46.861532730627},{"label":"atakanaldemir V13","lam":46.8615322659869},{"label":"this notebook, version 4","lam":46.86152787189266},{"label":"this notebook, versions 6 to 8","lam":46.86152785801959}],"board":[{"label":"this notebook, version 8 (maoxin123’s loader 11)","lb":33.62521,"ours":true},{"label":"loader 11 + table 2324e5f4 (5 notebooks)","lb":33.6252},{"label":"maoxin123 (own table, DQI 3fb3bafb)","lb":33.62516,"text":"33.62516 (derived)"},{"label":"version 7 (DQI re-draw) and copies","lb":33.62347},{"label":"version 6 and its copies","lb":33.62344},{"label":"copies of version 4","lb":33.62344}]}')
SURF, INK, INK2, MUTED, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#898781', '#e1e0d9'
BLUE, LIGHT = '#2a78d6', '#c3c2b7'
fig, axs = plt.subplots(1, 2, figsize=(13.4, 5.0), facecolor=SURF, gridspec_kw=dict(width_ratios=[1.05, 1], wspace=0.95))
for ax in axs:
    ax.set_facecolor(SURF)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(colors=INK2, length=0, labelsize=8.8); ax.grid(axis='x', color=GRID, lw=0.8); ax.set_axisbelow(True)

# left: lambda_eff of the same table and loaders, refit after refit
ax = axs[0]; L = H['lineage']; n = len(L)
lo, h
... [truncated] ...
 **logiclab**, **evgendvorkin**, **ozertuu**; earlier **Team ThemBones**, **Atakan Aldemir**, **SomeJoint**, **James Day** | dataset `konradbhopenottaken/qcc-light-mu-selector-dqi` |
| starting weights of version 1 (version 2 starts from Aaron Flouro's own weights) | **manwithacat (James Barlow)**, HW-32 of [VQCC Hedge Wizardry](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook): a constrained refit of our version-50 weights (`a15f8e88`, also published by **ozertuu** in `ozertuu/quantum-sim-linalg-cache`); **jinusun**, [Slack-Tightened Chem + Audit](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit), for showing that HW-32 left slack on the gates | Apache-2.0 |
| starting weights of version 4 | **prvsiyan**, [Verifier-Guided Quantum Circuit Optimization](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization): a refit of our version-3 table (`e7e71e75`, in dataset `prvsiyan/vqcc-frontier-components`), credited there to Syed Asad Ali, Aaron Flouro, goodpjw2008 and Areeb Ali | Apache-2.0 |
| the weights of this notebook | ours: the smoothed one-norm continuation with the zero eigenvalue held, Givens gauge sweeps and OWL-QN on the exact one-norm (sections 3 and 5) | Apache-2.0 |

Our earlier work in this line: the dead-word loaders, the word descent and the refits of versions 49 and 50 of [QCC | Shorter Chemistry Loaders](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285). The analysis of section 1 uses the public outputs of the notebooks it names, by **alex chilton**, **Ertuğrul Özer (ozertuu)**, **manwithacat**, **Areeb Ali**, **prvsiyan**, **Atakan Aldemir**, **Asterios Panoras** and **jinusun**; the note of version 8 uses those of **maoxin123**, **Kydyrbek Kozykorpesh (kozykappa)** and **Areeb Ali**.

This notebook and its embedded weights are released under the Apache License, Version 2.0. The third-party components keep their notices and attributions above.
```
