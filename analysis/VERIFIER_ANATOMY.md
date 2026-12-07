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
    "registers": {
      "x": {
        "count": 22,
        "min": "q0",
        "max": "q21"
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
      254,
      183,
      185,
      145,
      145,
      155,
      150,
      168,
      164
    ],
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
    "registers": {
      "S0": {
        "count": 12,
        "min": "q50",
        "max": "q854"
      },
      "S1": {
        "count": 12,
        "min": "q3",
        "max": "q818"
      },
      "S2": {
        "count": 12,
        "min": "q68",
        "max": "q840"
      },
      "S3": {
        "count": 12,
        "min": "q89",
        "max": "q834"
      },
      "S4": {
        "count": 12,
        "min": "q23",
        "max": "q719"
      },
      "S5": {
        "count": 12,
        "min": "q76",
        "max": "q829"
      },
      "S6": {
        "count": 12,
        "min": "q400",
        "max": "q865"
      },
      "S7": {
        "count": 12,
        "min": "q200",
        "max": "q843"
      },
      "S8": {
        "count": 12,
        "min": "q206",
        "max": "q883"
      },
      "S9": {
        "count": 12,
        "min": "q119",
        "max": "q783"
      },
      "S10": {
        "count": 12,
        "min": "q394",
        "max": "q888"
      },
      "S11": {
        "count": 12,
        "min": "q395",
        "max": "q797"
      },
      "S12": {
        "count": 12,
        "min": "q331",
        "max": "q870"
      },
      "S13": {
        "count": 12,
        "min": "q144",
        "max": "q820"
      },
      "S14": {
        "count": 12,
        "min": "q412",
        "max": "q877"
      },
      "S15": {
        "count": 12,
        "min": "q381",
        "max": "q884"
      },
      "S16": {
        "count": 12,
        "min": "q386",
        "max": "q871"
      },
      "S17": {
        "count": 12,
        "min": "q178",
        "max": "q723"
      },
      "S18": {
        "count": 12,
        "min": "q407",
        "max": "q876"
      },
      "S19": {
        "count": 12,
        "min": "q99",
        "max": "q850"
      },
      "S20": {
        "count": 12,
        "min": "q405",
        "max": "q847"
      },
      "S21": {
        "count": 12,
        "min": "q198",
        "max": "q846"
      },
      "S22": {
        "count": 12,
        "min": "q444",
        "max": "q882"
      },
      "S23": {
        "count": 12,
        "min": "q350",
        "max": "q880"
      },
      "S24": {
        "count": 12,
        "min": "q209",
        "max": "q833"
      },
      "S25": {
        "count": 12,
        "min": "q161",
        "max": "q886"
      },
      "S26": {
        "count": 12,
        "min": "q440",
        "max": "q892"
      },
      "S27": {
        "count": 12,
        "min": "q213",
        "max": "q866"
      },
      "S28": {
        "count": 12,
        "min": "q297",
        "max": "q864"
      },
      "S29": {
        "count": 12,
        "min": "q227",
        "max": "q709"
      },
      "S30": {
        "count": 12,
        "min": "q330",
        "max": "q852"
      },
      "S31": {
        "count": 12,
        "min": "q172",
        "max": "q889"
      },
      "S32": {
        "count": 12,
        "min": "q18",
        "max": "q343"
      },
      "S33": {
        "count": 12,
        "min": "q37",
        "max": "q140"
      },
      "S34": {
        "count": 12,
        "min": "q42",
        "max": "q633"
      },
      "S35": {
        "count": 12,
        "min": "q160",
        "max": "q740"
      },
      "S36": {
        "count": 12,
        "min": "q11",
        "max": "q711"
      },
      "S37": {
        "count": 12,
        "min": "q95",
        "max": "q465"
      },
      "S38": {
        "count": 12,
        "min": "q6",
        "max": "q769"
      },
      "S39": {
        "count": 12,
        "min": "q249",
        "max": "q622"
      },
      "S40": {
        "count": 12,
        "min": "q10",
        "max": "q681"
      },
      "S41": {
        "count": 12,
        "min": "q118",
        "max": "q398"
      },
      "S42": {
        "count": 12,
        "min": "q4",
        "max": "q556"
      },
      "S43": {
        "count": 12,
        "min": "q254",
        "max": "q692"
      },
      "S44": {
        "count": 12,
        "min": "q0",
        "max": "q553"
      },
      "S45": {
        "count": 12,
        "min": "q122",
        "max": "q558"
      },
      "S46": {
        "count": 12,
        "min": "q20",
        "max": "q755"
      },
      "S47": {
        "count": 12,
        "min": "q244",
        "max": "q879"
      },
      "S48": {
        "count": 12,
        "min": "q12",
        "max": "q519"
      },
      "S49": {
        "count": 12,
        "min": "q62",
        "max": "q382"
      },
      "S50": {
        "count": 12,
        "min": "q22",
        "max": "q685"
      },
      "S51": {
        "count": 12,
        "min": "q316",
        "max": "q667"
      },
      "S52": {
        "count": 12,
        "min": "q13",
        "max": "q779"
      },
      "S53": {
        "count": 12,
        "min": "q73",
        "max": "q561"
      },
      "S54": {
        "count": 12,
        "min": "q53",
        "max": "q867"
      },
      "S55": {
        "count": 12,
        "min": "q303",
        "max": "q895"
      },
      "S56": {
        "count": 12,
        "min": "q14",
        "max": "q435"
      },
      "S57": {
        "count": 12,
        "min": "q93",
        "max": "q267"
      },
      "S58": {
        "count": 12,
        "min": "q36",
        "max": "q728"
      },
      "S59": {
        "count": 12,
        "min": "q113",
        "max": "q744"
      },
      "S60": {
        "count": 12,
        "min": "q31",
        "max": "q525"
      },
      "S61": {
        "count": 12,
        "min": "q102",
        "max": "q565"
      },
      "S62": {
        "count": 12,
        "min": "q552",
        "max": "q874"
      },
      "S63": {
        "count": 12,
        "min": "q220",
        "max": "q836"
      },
      "S64": {
        "count": 12,
        "min": "q24",
        "max": "q489"
      },
      "S65": {
        "count": 12,
        "min": "q100",
        "max": "q625"
      },
      "S66": {
        "count": 12,
        "min": "q308",
        "max": "q896"
      },
      "S67": {
        "count": 12,
        "min": "q205",
        "max": "q881"
      },
      "S68": {
        "count": 12,
        "min": "q648",
        "max": "q890"
      },
      "S69": {
        "count": 12,
        "min": "q848",
        "max": "q899"
      },
      "E0": {
        "count": 12,
        "min": "b0",
        "max": "b11"
      },
      "E1": {
        "count": 12,
        "min": "b12",
        "max": "b23"
      },
      "E2": {
        "count": 12,
        "min": "b24",
        "max": "b35"
      },
      "E3": {
        "count": 12,
        "min": "b36",
        "max": "b47"
      },
      "E4": {
        "count": 12,
        "min": "b48",
        "max": "b59"
      },
      "E5": {
        "count": 12,
        "min": "b60",
        "max": "b71"
      },
      "E6": {
        "count": 12,
        "min": "b72",
        "max": "b83"
      },
      "E7": {
        "count": 12,
        "min": "b84",
        "max": "b95"
      },
      "E8": {
        "count": 12,
        "min": "b96",
        "max": "b107"
      },
      "E9": {
        "count": 12,
        "min": "b108",
        "max": "b119"
      },
      "E10": {
        "count": 12,
        "min": "b120",
        "max": "b131"
      },
      "E11": {
        "count": 12,
        "min": "b132",
        "max": "b143"
      },
      "E12": {
        "count": 12,
        "min": "b144",
        "max": "b155"
      },
      "E13": {
        "count": 12,
        "min": "b156",
        "max": "b167"
      },
      "E14": {
        "count": 12,
        "min": "b168",
        "max": "b179"
      },
      "E15": {
        "count": 12,
        "min": "b180",
        "max": "b191"
      },
      "E16": {
        "count": 12,
        "min": "b192",
        "max": "b203"
      },
      "E17": {
        "count": 12,
        "min": "b204",
        "max": "b215"
      },
      "E18": {
        "count": 12,
        "min": "b216",
        "max": "b227"
      },
      "E19": {
        "count": 12,
        "min": "b228",
        "max": "b239"
      },
      "E20": {
        "count": 12,
        "min": "b240",
        "max": "b251"
      },
      "E21": {
        "count": 12,
        "min": "b252",
        "max": "b263"
      },
      "E22": {
        "count": 12,
        "min": "b264",
        "max": "b275"
      },
      "E23": {
        "count": 12,
        "min": "b276",
        "max": "b287"
      },
      "E24": {
        "count": 12,
        "min": "b288",
        "max": "b299"
      },
      "E25": {
        "count": 12,
        "min": "b300",
        "max": "b311"
      },
      "E26": {
        "count": 12,
        "min": "b312",
        "max": "b323"
      },
      "E27": {
        "count": 12,
        "min": "b324",
        "max": "b335"
      },
      "E28": {
        "count": 12,
        "min": "b336",
        "max": "b347"
      },
      "E29": {
        "count": 12,
        "min": "b348",
        "max": "b359"
      },
      "E30": {
        "count": 12,
        "min": "b360",
        "max": "b371"
      },
      "E31": {
        "count": 12,
        "min": "b372",
        "max": "b383"
      },
      "E32": {
        "count": 12,
        "min": "b384",
        "max": "b395"
      },
      "E33": {
        "count": 12,
        "min": "b396",
        "max": "b407"
      },
      "E34": {
        "count": 12,
        "min": "b408",
        "max": "b419"
      },
      "E35": {
        "count": 12,
        "min": "b420",
        "max": "b431"
      },
      "E36": {
        "count": 12,
        "min": "b432",
        "max": "b443"
      },
      "E37": {
        "count": 12,
        "min": "b444",
        "max": "b455"
      },
      "E38": {
        "count": 12,
        "min": "b456",
        "max": "b467"
      },
      "E39": {
        "count": 12,
        "min": "b468",
        "max": "b479"
      },
      "E40": {
        "count": 12,
        "min": "b480",
        "max": "b491"
      },
      "E41": {
        "count": 12,
        "min": "b492",
        "max": "b503"
      },
      "E42": {
        "count": 12,
        "min": "b504",
        "max": "b515"
      },
      "E43": {
        "count": 12,
        "min": "b516",
        "max": "b527"
      },
      "E44": {
        "count": 12,
        "min": "b528",
        "max": "b539"
      },
      "E45": {
        "count": 12,
        "min": "b540",
        "max": "b551"
      },
      "E46": {
        "count": 12,
        "min": "b552",
        "max": "b563"
      },
      "E47": {
        "count": 12,
        "min": "b564",
        "max": "b575"
      },
      "E48": {
        "count": 12,
        "min": "b576",
        "max": "b587"
      },
      "E49": {
        "count": 12,
        "min": "b588",
        "max": "b599"
      },
      "E50": {
        "count": 12,
        "min": "b600",
        "max": "b611"
      },
      "E51": {
        "count": 12,
        "min": "b612",
        "max": "b623"
      },
      "E52": {
        "count": 12,
        "min": "b624",
        "max": "b635"
      },
      "E53": {
        "count": 12,
        "min": "b636",
        "max": "b647"
      },
      "E54": {
        "count": 12,
        "min": "b648",
        "max": "b659"
      },
      "E55": {
        "count": 12,
        "min": "b660",
        "max": "b671"
      },
      "E56": {
        "count": 12,
        "min": "b672",
        "max": "b683"
      },
      "E57": {
        "count": 12,
        "min": "b684",
        "max": "b695"
      },
      "E58": {
        "count": 12,
        "min": "b696",
        "max": "b707"
      },
      "E59": {
        "count": 12,
        "min": "b708",
        "max": "b719"
      },
      "E60": {
        "count": 12,
        "min": "b720",
        "max": "b731"
      },
      "E61": {
        "count": 12,
        "min": "b732",
        "max": "b743"
      },
      "E62": {
        "count": 12,
        "min": "b744",
        "max": "b755"
      },
      "E63": {
        "count": 12,
        "min": "b756",
        "max": "b767"
      },
      "E64": {
        "count": 12,
        "min": "b768",
        "max": "b779"
      },
      "E65": {
        "count": 12,
        "min": "b780",
        "max": "b791"
      },
      "E66": {
        "count": 12,
        "min": "b792",
        "max": "b803"
      },
      "E67": {
        "count": 12,
        "min": "b804",
        "max": "b815"
      },
      "E68": {
        "count": 12,
        "min": "b816",
        "max": "b827"
      },
      "E69": {
        "count": 12,
        "min": "b828",
        "max": "b839"
      },
      "E70": {
        "count": 12,
        "min": "b840",
        "max": "b851"
      },
      "E71": {
        "count": 12,
        "min": "b852",
        "max": "b863"
      },
      "E72": {
        "count": 12,
        "min": "b864",
        "max": "b875"
      },
      "E73": {
        "count": 12,
        "min": "b876",
        "max": "b887"
      },
      "E74": {
        "count": 12,
        "min": "b888",
        "max": "b899"
      },
      "E75": {
        "count": 12,
        "min": "b900",
        "max": "b911"
      },
      "E76": {
        "count": 12,
        "min": "b912",
        "max": "b923"
      },
      "E77": {
        "count": 12,
        "min": "b924",
        "max": "b935"
      },
      "E78": {
        "count": 12,
        "min": "b936",
        "max": "b947"
      },
      "E79": {
        "count": 12,
        "min": "b948",
        "max": "b959"
      },
      "E80": {
        "count": 12,
        "min": "b960",
        "max": "b971"
      },
      "E81": {
        "count": 12,
        "min": "b972",
        "max": "b983"
      },
      "E82": {
        "count": 12,
        "min": "b984",
        "max": "b995"
      },
      "E83": {
        "count": 12,
        "min": "b996",
        "max": "b1007"
      },
      "E84": {
        "count": 12,
        "min": "b1008",
        "max": "b1019"
      },
      "E85": {
        "count": 12,
        "min": "b1020",
        "max": "b1031"
      },
      "E86": {
        "count": 12,
        "min": "b1032",
        "max": "b1043"
      },
      "E87": {
        "count": 12,
        "min": "b1044",
        "max": "b1055"
      },
      "E88": {
        "count": 12,
        "min": "b1056",
        "max": "b1067"
      },
      "E89": {
        "count": 12,
        "min": "b1068",
        "max": "b1079"
      },
      "E90": {
        "count": 12,
        "min": "b1080",
        "max": "b1091"
      },
      "E91": {
        "count": 12,
        "min": "b1092",
        "max": "b1103"
      },
      "E92": {
        "count": 12,
        "min": "b1104",
        "max": "b1115"
      },
      "E93": {
        "count": 12,
        "min": "b1116",
        "max": "b1127"
      },
      "E94": {
        "count": 12,
        "min": "b1128",
        "max": "b1139"
      },
      "E95": {
        "count": 12,
        "min": "b1140",
        "max": "b1151"
      },
      "E96": {
        "count": 12,
        "min": "b1152",
        "max": "b1163"
      },
      "E97": {
        "count": 12,
        "min": "b1164",
        "max": "b1175"
      },
      "E98": {
        "count": 12,
        "min": "b1176",
        "max": "b1187"
      },
      "E99": {
        "count": 12,
        "min": "b1188",
        "max": "b1199"
      },
      "E100": {
        "count": 12,
        "min": "b1200",
        "max": "b1211"
      },
      "E101": {
        "count": 12,
        "min": "b1212",
        "max": "b1223"
      },
      "E102": {
        "count": 12,
        "min": "b1224",
        "max": "b1235"
      },
      "E103": {
        "count": 12,
        "min": "b1236",
        "max": "b1247"
      },
      "E104": {
        "count": 12,
        "min": "b1248",
        "max": "b1259"
      },
      "E105": {
        "count": 12,
        "min": "b1260",
        "max": "b1271"
      },
      "E106": {
        "count": 12,
        "min": "b1272",
        "max": "b1283"
      },
      "E107": {
        "count": 12,
        "min": "b1284",
        "max": "b1295"
      },
      "E108": {
        "count": 12,
        "min": "b1296",
        "max": "b1307"
      },
      "E109": {
        "count": 12,
        "min": "b1308",
        "max": "b1319"
      },
      "E110": {
        "count": 12,
        "min": "b1320",
        "max": "b1331"
      },
      "E111": {
        "count": 12,
        "min": "b1332",
        "max": "b1343"
      },
      "E112": {
        "count": 12,
        "min": "b1344",
        "max": "b1355"
      },
      "E113": {
        "count": 12,
        "min": "b1356",
        "max": "b1367"
      },
      "E114": {
        "count": 12,
        "min": "b1368",
        "max": "b1379"
      },
      "E115": {
        "count": 12,
        "min": "b1380",
        "max": "b1391"
      },
      "E116": {
        "count": 12,
        "min": "b1392",
        "max": "b1403"
      },
      "E117": {
        "count": 12,
        "min": "b1404",
        "max": "b1415"
      },
      "E118": {
        "count": 12,
        "min": "b1416",
        "max": "b1427"
      },
      "E119": {
        "count": 12,
        "min": "b1428",
        "max": "b1439"
      },
      "E120": {
        "count": 12,
        "min": "b1440",
        "max": "b1451"
      },
      "E121": {
        "count": 12,
        "min": "b1452",
        "max": "b1463"
      },
      "E122": {
        "count": 12,
        "min": "b1464",
        "max": "b1475"
      },
      "E123": {
        "count": 12,
        "min": "b1476",
        "max": "b1487"
      },
      "E124": {
        "count": 12,
        "min": "b1488",
        "max": "b1499"
      },
      "E125": {
        "count": 12,
        "min": "b1500",
        "max": "b1511"
      },
      "E126": {
        "count": 12,
        "min": "b1512",
        "max": "b1523"
      },
      "E127": {
        "count": 12,
        "min": "b1524",
        "max": "b1535"
      },
      "E128": {
        "count": 12,
        "min": "b1536",
        "max": "b1547"
      },
      "E129": {
        "count": 12,
        "min": "b1548",
        "max": "b1559"
      },
      "E130": {
        "count": 12,
        "min": "b1560",
        "max": "b1571"
      },
      "E131": {
        "count": 12,
        "min": "b1572",
        "max": "b1583"
      },
      "E132": {
        "count": 12,
        "min": "b1584",
        "max": "b1595"
      },
      "E133": {
        "count": 12,
        "min": "b1596",
        "max": "b1607"
      },
      "E134": {
        "count": 12,
        "min": "b1608",
        "max": "b1619"
      },
      "E135": {
        "count": 12,
        "min": "b1620",
        "max": "b1631"
      },
      "E136": {
        "count": 12,
        "min": "b1632",
        "max": "b1643"
      },
      "E137": {
        "count": 12,
        "min": "b1644",
        "max": "b1655"
      },
      "E138": {
        "count": 12,
        "min": "b1656",
        "max": "b1667"
      },
      "E139": {
        "count": 12,
        "min": "b1668",
        "max": "b1679"
      },
      "E140": {
        "count": 12,
        "min": "b1680",
        "max": "b1691"
      },
      "E141": {
        "count": 12,
        "min": "b1692",
        "max": "b1703"
      },
      "E142": {
        "count": 12,
        "min": "b1704",
        "max": "b1715"
      },
      "E143": {
        "count": 12,
        "min": "b1716",
        "max": "b1727"
      },
      "E144": {
        "count": 12,
        "min": "b1728",
        "max": "b1739"
      },
      "E145": {
        "count": 12,
        "min": "b1740",
        "max": "b1751"
      },
      "E146": {
        "count": 12,
        "min": "b1752",
        "max": "b1763"
      },
      "E147": {
        "count": 12,
        "min": "b1764",
        "max": "b1775"
      },
      "E148": {
        "count": 12,
        "min": "b1776",
        "max": "b1787"
      },
      "E149": {
        "count": 12,
        "min": "b1788",
        "max": "b1799"
      },
      "E150": {
        "count": 12,
        "min": "b1800",
        "max": "b1811"
      },
      "E151": {
        "count": 12,
        "min": "b1812",
        "max": "b1823"
      },
      "E152": {
        "count": 12,
        "min": "b1824",
        "max": "b1835"
      },
      "E153": {
        "count": 12,
        "min": "b1836",
        "max": "b1847"
      },
      "E154": {
        "count": 12,
        "min": "b1848",
        "max": "b1859"
      },
      "E155": {
        "count": 12,
        "min": "b1860",
        "max": "b1871"
      },
      "E156": {
        "count": 12,
        "min": "b1872",
        "max": "b1883"
      },
      "E157": {
        "count": 12,
        "min": "b1884",
        "max": "b1895"
      },
      "E158": {
        "count": 12,
        "min": "b1896",
        "max": "b1907"
      },
      "E159": {
        "count": 12,
        "min": "b1908",
        "max": "b1919"
      },
      "E160": {
        "count": 12,
        "min": "b1920",
        "max": "b1931"
      },
      "E161": {
        "count": 12,
        "min": "b1932",
        "max": "b1943"
      },
      "E162": {
        "count": 12,
        "min": "b1944",
        "max": "b1955"
      },
      "E163": {
        "count": 12,
        "min": "b1956",
        "max": "b1967"
      },
      "E164": {
        "count": 12,
        "min": "b1968",
        "max": "b1979"
      },
      "E165": {
        "count": 12,
        "min": "b1980",
        "max": "b1991"
      },
      "E166": {
        "count": 12,
        "min": "b1992",
        "max": "b2003"
      },
      "E167": {
        "count": 12,
        "min": "b2004",
        "max": "b2015"
      },
      "E168": {
        "count": 12,
        "min": "b2016",
        "max": "b2027"
      },
      "E169": {
        "count": 12,
        "min": "b2028",
        "max": "b2039"
      },
      "E170": {
        "count": 12,
        "min": "b2040",
        "max": "b2051"
      },
      "E171": {
        "count": 12,
        "min": "b2052",
        "max": "b2063"
      },
      "E172": {
        "count": 12,
        "min": "b2064",
        "max": "b2075"
      },
      "E173": {
        "count": 12,
        "min": "b2076",
        "max": "b2087"
      },
      "E174": {
        "count": 12,
        "min": "b2088",
        "max": "b2099"
      },
      "E175": {
        "count": 12,
        "min": "b2100",
        "max": "b2111"
      },
      "E176": {
        "count": 12,
        "min": "b2112",
        "max": "b2123"
      },
      "E177": {
        "count": 12,
        "min": "b2124",
        "max": "b2135"
      },
      "E178": {
        "count": 12,
        "min": "b2136",
        "max": "b2147"
      },
      "E179": {
        "count": 12,
        "min": "b2148",
        "max": "b2159"
      },
      "E180": {
        "count": 12,
        "min": "b2160",
        "max": "b2171"
      },
      "E181": {
        "count": 12,
        "min": "b2172",
        "max": "b2183"
      },
      "E182": {
        "count": 12,
        "min": "b2184",
        "max": "b2195"
      },
      "E183": {
        "count": 12,
        "min": "b2196",
        "max": "b2207"
      },
      "E184": {
        "count": 12,
        "min": "b2208",
        "max": "b2219"
      },
      "E185": {
        "count": 12,
        "min": "b2220",
        "max": "b2231"
      },
      "E186": {
        "count": 12,
        "min": "b2232",
        "max": "b2243"
      },
      "E187": {
        "count": 12,
        "min": "b2244",
        "max": "b2255"
      },
      "E188": {
        "count": 12,
        "min": "b2256",
        "max": "b2267"
      },
      "E189": {
        "count": 12,
        "min": "b2268",
        "max": "b2279"
      },
      "E190": {
        "count": 12,
        "min": "b2280",
        "max": "b2291"
      },
      "E191": {
        "count": 12,
        "min": "b2292",
        "max": "b2303"
      },
      "E192": {
        "count": 12,
        "min": "b2304",
        "max": "b2315"
      },
      "E193": {
        "count": 12,
        "min": "b2316",
        "max": "b2327"
      },
      "E194": {
        "count": 12,
        "min": "b2328",
        "max": "b2339"
      },
      "E195": {
        "count": 12,
        "min": "b2340",
        "max": "b2351"
      },
      "E196": {
        "count": 12,
        "min": "b2352",
        "max": "b2363"
      },
      "E197": {
        "count": 12,
        "min": "b2364",
        "max": "b2375"
      },
      "E198": {
        "count": 12,
        "min": "b2376",
        "max": "b2387"
      },
      "E199": {
        "count": 12,
        "min": "b2388",
        "max": "b2399"
      },
      "E200": {
        "count": 12,
        "min": "b2400",
        "max": "b2411"
      },
      "E201": {
        "count": 12,
        "min": "b2412",
        "max": "b2423"
      },
      "E202": {
        "count": 12,
        "min": "b2424",
        "max": "b2435"
      },
      "E203": {
        "count": 12,
        "min": "b2436",
        "max": "b2447"
      },
      "E204": {
        "count": 12,
        "min": "b2448",
        "max": "b2459"
      },
      "E205": {
        "count": 12,
        "min": "b2460",
        "max": "b2471"
      },
      "E206": {
        "count": 12,
        "min": "b2472",
        "max": "b2483"
      },
      "E207": {
        "count": 12,
        "min": "b2484",
        "max": "b2495"
      },
      "E208": {
        "count": 12,
        "min": "b2496",
        "max": "b2507"
      },
      "E209": {
        "count": 12,
        "min": "b2508",
        "max": "b2519"
      },
      "E210": {
        "count": 12,
        "min": "b2520",
        "max": "b2531"
      },
      "E211": {
        "count": 12,
        "min": "b2532",
        "max": "b2543"
      },
      "E212": {
        "count": 12,
        "min": "b2544",
        "max": "b2555"
      },
      "E213": {
        "count": 12,
        "min": "b2556",
        "max": "b2567"
      },
      "E214": {
        "count": 12,
        "min": "b2568",
        "max": "b2579"
      },
      "E215": {
        "count": 12,
        "min": "b2580",
        "max": "b2591"
      },
      "E216": {
        "count": 12,
        "min": "b2592",
        "max": "b2603"
      },
      "E217": {
        "count": 12,
        "min": "b2604",
        "max": "b2615"
      },
      "E218": {
        "count": 12,
        "min": "b2616",
        "max": "b2627"
      },
      "E219": {
        "count": 12,
        "min": "b2628",
        "max": "b2639"
      },
      "E220": {
        "count": 12,
        "min": "b2640",
        "max": "b2651"
      },
      "E221": {
        "count": 12,
        "min": "b2652",
        "max": "b2663"
      },
      "E222": {
        "count": 12,
        "min": "b2664",
        "max": "b2675"
      },
      "E223": {
        "count": 12,
        "min": "b2676",
        "max": "b2687"
      },
      "E224": {
        "count": 12,
        "min": "b2688",
        "max": "b2699"
      },
      "E225": {
        "count": 12,
        "min": "b2700",
        "max": "b2711"
      },
      "E226": {
        "count": 12,
        "min": "b2712",
        "max": "b2723"
      },
      "E227": {
        "count": 12,
        "min": "b2724",
        "max": "b2735"
      },
      "E228": {
        "count": 12,
        "min": "b2736",
        "max": "b2747"
      },
      "E229": {
        "count": 12,
        "min": "b2748",
        "max": "b2759"
      },
      "E230": {
        "count": 12,
        "min": "b2760",
        "max": "b2771"
      },
      "E231": {
        "count": 12,
        "min": "b2772",
        "max": "b2783"
      },
      "E232": {
        "count": 12,
        "min": "b2784",
        "max": "b2795"
      },
      "E233": {
        "count": 12,
        "min": "b2796",
        "max": "b2807"
      },
      "E234": {
        "count": 12,
        "min": "b2808",
        "max": "b2819"
      },
      "E235": {
        "count": 12,
        "min": "b2820",
        "max": "b2831"
      },
      "E236": {
        "count": 12,
        "min": "b2832",
        "max": "b2843"
      },
      "E237": {
        "count": 12,
        "min": "b2844",
        "max": "b2855"
      },
      "E238": {
        "count": 12,
        "min": "b2856",
        "max": "b2867"
      },
      "E239": {
        "count": 12,
        "min": "b2868",
        "max": "b2879"
      },
      "E240": {
        "count": 12,
        "min": "b2880",
        "max": "b2891"
      },
      "E241": {
        "count": 12,
        "min": "b2892",
        "max": "b2903"
      },
      "E242": {
        "count": 12,
        "min": "b2904",
        "max": "b2915"
      },
      "E243": {
        "count": 12,
        "min": "b2916",
        "max": "b2927"
      },
      "E244": {
        "count": 12,
        "min": "b2928",
        "max": "b2939"
      },
      "E245": {
        "count": 12,
        "min": "b2940",
        "max": "b2951"
      },
      "E246": {
        "count": 12,
        "min": "b2952",
        "max": "b2963"
      },
      "E247": {
        "count": 12,
        "min": "b2964",
        "max": "b2975"
      },
      "E248": {
        "count": 12,
        "min": "b2976",
        "max": "b2987"
      },
      "E249": {
        "count": 12,
        "min": "b2988",
        "max": "b2999"
      },
      "E250": {
        "count": 12,
        "min": "b3000",
        "max": "b3011"
      },
      "E251": {
        "count": 12,
        "min": "b3012",
        "max": "b3023"
      },
      "E252": {
        "count": 12,
        "min": "b3024",
        "max": "b3035"
      },
      "E253": {
        "count": 12,
        "min": "b3036",
        "max": "b3047"
      },
      "E254": {
        "count": 12,
        "min": "b3048",
        "max": "b3059"
      },
      "E255": {
        "count": 12,
        "min": "b3060",
        "max": "b3071"
      },
      "E256": {
        "count": 12,
        "min": "b3072",
        "max": "b3083"
      },
      "E257": {
        "count": 12,
        "min": "b3084",
        "max": "b3095"
      },
      "E258": {
        "count": 12,
        "min": "b3096",
        "max": "b3107"
      },
      "E259": {
        "count": 12,
        "min": "b3108",
        "max": "b3119"
      },
      "E260": {
        "count": 12,
        "min": "b3120",
        "max": "b3131"
      },
      "E261": {
        "count": 12,
        "min": "b3132",
        "max": "b3143"
      },
      "E262": {
        "count": 12,
        "min": "b3144",
        "max": "b3155"
      },
      "E263": {
        "count": 12,
        "min": "b3156",
        "max": "b3167"
      },
      "E264": {
        "count": 12,
        "min": "b3168",
        "max": "b3179"
      },
      "E265": {
        "count": 12,
        "min": "b3180",
        "max": "b3191"
      },
      "E266": {
        "count": 12,
        "min": "b3192",
        "max": "b3203"
      },
      "E267": {
        "count": 12,
        "min": "b3204",
        "max": "b3215"
      },
      "E268": {
        "count": 12,
        "min": "b3216",
        "max": "b3227"
      },
      "E269": {
        "count": 12,
        "min": "b3228",
        "max": "b3239"
      },
      "E270": {
        "count": 12,
        "min": "b3240",
        "max": "b3251"
      },
      "E271": {
        "count": 12,
        "min": "b3252",
        "max": "b3263"
      },
      "E272": {
        "count": 12,
        "min": "b3264",
        "max": "b3275"
      },
      "E273": {
        "count": 12,
        "min": "b3276",
        "max": "b3287"
      },
      "E274": {
        "count": 12,
        "min": "b3288",
        "max": "b3299"
      },
      "E275": {
        "count": 12,
        "min": "b3300",
        "max": "b3311"
      },
      "E276": {
        "count": 12,
        "min": "b3312",
        "max": "b3323"
      },
      "E277": {
        "count": 12,
        "min": "b3324",
        "max": "b3335"
      },
      "E278": {
        "count": 12,
        "min": "b3336",
        "max": "b3347"
      },
      "E279": {
        "count": 12,
        "min": "b3348",
        "max": "b3359"
      },
      "E280": {
        "count": 12,
        "min": "b3360",
        "max": "b3371"
      },
      "E281": {
        "count": 12,
        "min": "b3372",
        "max": "b3383"
      },
      "E282": {
        "count": 12,
        "min": "b3384",
        "max": "b3395"
      },
      "E283": {
        "count": 12,
        "min": "b3396",
        "max": "b3407"
      },
      "E284": {
        "count": 12,
        "min": "b3408",
        "max": "b3419"
      },
      "E285": {
        "count": 12,
        "min": "b3420",
        "max": "b3431"
      },
      "E286": {
        "count": 12,
        "min": "b3432",
        "max": "b3443"
      },
      "E287": {
        "count": 12,
        "min": "b3444",
        "max": "b3455"
      },
      "E288": {
        "count": 12,
        "min": "b3456",
        "max": "b3467"
      },
      "E289": {
        "count": 12,
        "min": "b3468",
        "max": "b3479"
      },
      "E290": {
        "count": 12,
        "min": "b3480",
        "max": "b3491"
      },
      "E291": {
        "count": 12,
        "min": "b3492",
        "max": "b3503"
      },
      "E292": {
        "count": 12,
        "min": "b3504",
        "max": "b3515"
      },
      "E293": {
        "count": 12,
        "min": "b3516",
        "max": "b3527"
      },
      "E294": {
        "count": 12,
        "min": "b3528",
        "max": "b3539"
      },
      "E295": {
        "count": 12,
        "min": "b3540",
        "max": "b3551"
      },
      "E296": {
        "count": 12,
        "min": "b3552",
        "max": "b3563"
      },
      "E297": {
        "count": 12,
        "min": "b3564",
        "max": "b3575"
      },
      "E298": {
        "count": 12,
        "min": "b3576",
        "max": "b3587"
      },
      "E299": {
        "count": 12,
        "min": "b3588",
        "max": "b3599"
      },
      "E300": {
        "count": 12,
        "min": "b3600",
        "max": "b3611"
      },
      "E301": {
        "count": 12,
        "min": "b3612",
        "max": "b3623"
      },
      "E302": {
        "count": 12,
        "min": "b3624",
        "max": "b3635"
      },
      "E303": {
        "count": 12,
        "min": "b3636",
        "max": "b3647"
      },
      "E304": {
        "count": 12,
        "min": "b3648",
        "max": "b3659"
      },
      "E305": {
        "count": 12,
        "min": "b3660",
        "max": "b3671"
      },
      "E306": {
        "count": 12,
        "min": "b3672",
        "max": "b3683"
      },
      "E307": {
        "count": 12,
        "min": "b3684",
        "max": "b3695"
      },
      "E308": {
        "count": 12,
        "min": "b3696",
        "max": "b3707"
      },
      "E309": {
        "count": 12,
        "min": "b3708",
        "max": "b3719"
      },
      "E310": {
        "count": 12,
        "min": "b3720",
        "max": "b3731"
      },
      "E311": {
        "count": 12,
        "min": "b3732",
        "max": "b3743"
      },
      "E312": {
        "count": 12,
        "min": "b3744",
        "max": "b3755"
      },
      "E313": {
        "count": 12,
        "min": "b3756",
        "max": "b3767"
      },
      "E314": {
        "count": 12,
        "min": "b3768",
        "max": "b3779"
      },
      "E315": {
        "count": 12,
        "min": "b3780",
        "max": "b3791"
      },
      "E316": {
        "count": 12,
        "min": "b3792",
        "max": "b3803"
      },
      "E317": {
        "count": 12,
        "min": "b3804",
        "max": "b3815"
      },
      "E318": {
        "count": 12,
        "min": "b3816",
        "max": "b3827"
      },
      "E319": {
        "count": 12,
        "min": "b3828",
        "max": "b3839"
      },
      "E320": {
        "count": 12,
        "min": "b3840",
        "max": "b3851"
      },
      "E321": {
        "count": 12,
        "min": "b3852",
        "max": "b3863"
      },
      "E322": {
        "count": 12,
        "min": "b3864",
        "max": "b3875"
      },
      "E323": {
        "count": 12,
        "min": "b3876",
        "max": "b3887"
      },
      "E324": {
        "count": 12,
        "min": "b3888",
        "max": "b3899"
      },
      "E325": {
        "count": 12,
        "min": "b3900",
        "max": "b3911"
      },
      "E326": {
        "count": 12,
        "min": "b3912",
        "max": "b3923"
      },
      "E327": {
        "count": 12,
        "min": "b3924",
        "max": "b3935"
      },
      "E328": {
        "count": 12,
        "min": "b3936",
        "max": "b3947"
      },
      "E329": {
        "count": 12,
        "min": "b3948",
        "max": "b3959"
      },
      "E330": {
        "count": 12,
        "min": "b3960",
        "max": "b3971"
      },
      "E331": {
        "count": 12,
        "min": "b3972",
        "max": "b3983"
      },
      "E332": {
        "count": 12,
        "min": "b3984",
        "max": "b3995"
      },
      "E333": {
        "count": 12,
        "min": "b3996",
        "max": "b4007"
      },
      "E334": {
        "count": 12,
        "min": "b4008",
        "max": "b4019"
      },
      "E335": {
        "count": 12,
        "min": "b4020",
        "max": "b4031"
      },
      "E336": {
        "count": 12,
        "min": "b4032",
        "max": "b4043"
      },
      "E337": {
        "count": 12,
        "min": "b4044",
        "max": "b4055"
      },
      "E338": {
        "count": 12,
        "min": "b4056",
        "max": "b4067"
      },
      "E339": {
        "count": 12,
        "min": "b4068",
        "max": "b4079"
      },
      "E340": {
        "count": 12,
        "min": "b4080",
        "max": "b4091"
      },
      "E341": {
        "count": 12,
        "min": "b4092",
        "max": "b4103"
      },
      "E342": {
        "count": 12,
        "min": "b4104",
        "max": "b4115"
      },
      "E343": {
        "count": 12,
        "min": "b4116",
        "max": "b4127"
      },
      "E344": {
        "count": 12,
        "min": "b4128",
        "max": "b4139"
      },
      "E345": {
        "count": 12,
        "min": "b4140",
        "max": "b4151"
      },
      "E346": {
        "count": 12,
        "min": "b4152",
        "max": "b4163"
      },
      "E347": {
        "count": 12,
        "min": "b4164",
        "max": "b4175"
      },
      "E348": {
        "count": 12,
        "min": "b4176",
        "max": "b4187"
      },
      "E349": {
        "count": 12,
        "min": "b4188",
        "max": "b4199"
      },
      "E350": {
        "count": 12,
        "min": "b4200",
        "max": "b4211"
      },
      "E351": {
        "count": 12,
        "min": "b4212",
        "max": "b4223"
      },
      "E352": {
        "count": 12,
        "min": "b4224",
        "max": "b4235"
      },
      "E353": {
        "count": 12,
        "min": "b4236",
        "max": "b4247"
      },
      "E354": {
        "count": 12,
        "min": "b4248",
        "max": "b4259"
      },
      "E355": {
        "count": 12,
        "min": "b4260",
        "max": "b4271"
      },
      "E356": {
        "count": 12,
        "min": "b4272",
        "max": "b4283"
      },
      "E357": {
        "count": 12,
        "min": "b4284",
        "max": "b4295"
      },
      "E358": {
        "count": 12,
        "min": "b4296",
        "max": "b4307"
      },
      "E359": {
        "count": 12,
        "min": "b4308",
        "max": "b4319"
      },
      "E360": {
        "count": 12,
        "min": "b4320",
        "max": "b4331"
      },
      "E361": {
        "count": 12,
        "min": "b4332",
        "max": "b4343"
      },
      "E362": {
        "count": 12,
        "min": "b4344",
        "max": "b4355"
      },
      "E363": {
        "count": 12,
        "min": "b4356",
        "max": "b4367"
      },
      "E364": {
        "count": 12,
        "min": "b4368",
        "max": "b4379"
      },
      "E365": {
        "count": 12,
        "min": "b4380",
        "max": "b4391"
      },
      "E366": {
        "count": 12,
        "min": "b4392",
        "max": "b4403"
      },
      "E367": {
        "count": 12,
        "min": "b4404",
        "max": "b4415"
      },
      "E368": {
        "count": 12,
        "min": "b4416",
        "max": "b4427"
      },
      "E369": {
        "count": 12,
        "min": "b4428",
        "max": "b4439"
      },
      "E370": {
        "count": 12,
        "min": "b4440",
        "max": "b4451"
      },
      "E371": {
        "count": 12,
        "min": "b4452",
        "max": "b4463"
      },
      "E372": {
        "count": 12,
        "min": "b4464",
        "max": "b4475"
      },
      "E373": {
        "count": 12,
        "min": "b4476",
        "max": "b4487"
      },
      "E374": {
        "count": 12,
        "min": "b4488",
        "max": "b4499"
      },
      "E375": {
        "count": 12,
        "min": "b4500",
        "max": "b4511"
      },
      "E376": {
        "count": 12,
        "min": "b4512",
        "max": "b4523"
      },
      "E377": {
        "count": 12,
        "min": "b4524",
        "max": "b4535"
      },
      "E378": {
        "count": 12,
        "min": "b4536",
        "max": "b4547"
      },
      "E379": {
        "count": 12,
        "min": "b4548",
        "max": "b4559"
      },
      "E380": {
        "count": 12,
        "min": "b4560",
        "max": "b4571"
      },
      "E381": {
        "count": 12,
        "min": "b4572",
        "max": "b4583"
      },
      "E382": {
        "count": 12,
        "min": "b4584",
        "max": "b4595"
      },
      "E383": {
        "count": 12,
        "min": "b4596",
        "max": "b4607"
      },
      "E384": {
        "count": 12,
        "min": "b4608",
        "max": "b4619"
      },
      "E385": {
        "count": 12,
        "min": "b4620",
        "max": "b4631"
      },
      "E386": {
        "count": 12,
        "min": "b4632",
        "max": "b4643"
      },
      "E387": {
        "count": 12,
        "min": "b4644",
        "max": "b4655"
      },
      "E388": {
        "count": 12,
        "min": "b4656",
        "max": "b4667"
      },
      "E389": {
        "count": 12,
        "min": "b4668",
        "max": "b4679"
      },
      "E390": {
        "count": 12,
        "min": "b4680",
        "max": "b4691"
      },
      "E391": {
        "count": 12,
        "min": "b4692",
        "max": "b4703"
      },
      "E392": {
        "count": 12,
        "min": "b4704",
        "max": "b4715"
      },
      "E393": {
        "count": 12,
        "min": "b4716",
        "max": "b4727"
      },
      "E394": {
        "count": 12,
        "min": "b4728",
        "max": "b4739"
      },
      "E395": {
        "count": 12,
        "min": "b4740",
        "max": "b4751"
      },
      "E396": {
        "count": 12,
        "min": "b4752",
        "max": "b4763"
      },
      "E397": {
        "count": 12,
        "min": "b4764",
        "max": "b4775"
      },
      "E398": {
        "count": 12,
        "min": "b4776",
        "max": "b4787"
      },
      "E399": {
        "count": 12,
        "min": "b4788",
        "max": "b4799"
      },
      "E400": {
        "count": 12,
        "min": "b4800",
        "max": "b4811"
      },
      "E401": {
        "count": 12,
        "min": "b4812",
        "max": "b4823"
      },
      "E402": {
        "count": 12,
        "min": "b4824",
        "max": "b4835"
      },
      "E403": {
        "count": 12,
        "min": "b4836",
        "max": "b4847"
      },
      "E404": {
        "count": 12,
        "min": "b4848",
        "max": "b4859"
      },
      "E405": {
        "count": 12,
        "min": "b4860",
        "max": "b4871"
      },
      "E406": {
        "count": 12,
        "min": "b4872",
        "max": "b4883"
      },
      "E407": {
        "count": 12,
        "min": "b4884",
        "max": "b4895"
      },
      "E408": {
        "count": 12,
        "min": "b4896",
        "max": "b4907"
      },
      "E409": {
        "count": 12,
        "min": "b4908",
        "max": "b4919"
      },
      "E410": {
        "count": 12,
        "min": "b4920",
        "max": "b4931"
      },
      "E411": {
        "count": 12,
        "min": "b4932",
        "max": "b4943"
      },
      "E412": {
        "count": 12,
        "min": "b4944",
        "max": "b4955"
      },
      "E413": {
        "count": 12,
        "min": "b4956",
        "max": "b4967"
      },
      "E414": {
        "count": 12,
        "min": "b4968",
        "max": "b4979"
      },
      "E415": {
        "count": 12,
        "min": "b4980",
        "max": "b4991"
      },
      "E416": {
        "count": 12,
        "min": "b4992",
        "max": "b5003"
      },
      "E417": {
        "count": 12,
        "min": "b5004",
        "max": "b5015"
      },
      "E418": {
        "count": 12,
        "min": "b5016",
        "max": "b5027"
      },
      "E419": {
        "count": 12,
        "min": "b5028",
        "max": "b5039"
      },
      "E420": {
        "count": 12,
        "min": "b5040",
        "max": "b5051"
      },
      "E421": {
        "count": 12,
        "min": "b5052",
        "max": "b5063"
      },
      "E422": {
        "count": 12,
        "min": "b5064",
        "max": "b5075"
      },
      "E423": {
        "count": 12,
        "min": "b5076",
        "max": "b5087"
      },
      "E424": {
        "count": 12,
        "min": "b5088",
        "max": "b5099"
      },
      "E425": {
        "count": 12,
        "min": "b5100",
        "max": "b5111"
      },
      "E426": {
        "count": 12,
        "min": "b5112",
        "max": "b5123"
      },
      "E427": {
        "count": 12,
        "min": "b5124",
        "max": "b5135"
      },
      "E428": {
        "count": 12,
        "min": "b5136",
        "max": "b5147"
      },
      "E429": {
        "count": 12,
        "min": "b5148",
        "max": "b5159"
      },
      "E430": {
        "count": 12,
        "min": "b5160",
        "max": "b5171"
      },
      "E431": {
        "count": 12,
        "min": "b5172",
        "max": "b5183"
      },
      "E432": {
        "count": 12,
        "min": "b5184",
        "max": "b5195"
      },
      "E433": {
        "count": 12,
        "min": "b5196",
        "max": "b5207"
      },
      "E434": {
        "count": 12,
        "min": "b5208",
        "max": "b5219"
      },
      "E435": {
        "count": 12,
        "min": "b5220",
        "max": "b5231"
      },
      "E436": {
        "count": 12,
        "min": "b5232",
        "max": "b5243"
      },
      "E437": {
        "count": 12,
        "min": "b5244",
        "max": "b5255"
      },
      "E438": {
        "count": 12,
        "min": "b5256",
        "max": "b5267"
      },
      "E439": {
        "count": 12,
        "min": "b5268",
        "max": "b5279"
      },
      "E440": {
        "count": 12,
        "min": "b5280",
        "max": "b5291"
      },
      "E441": {
        "count": 12,
        "min": "b5292",
        "max": "b5303"
      },
      "E442": {
        "count": 12,
        "min": "b5304",
        "max": "b5315"
      },
      "E443": {
        "count": 12,
        "min": "b5316",
        "max": "b5327"
      },
      "E444": {
        "count": 12,
        "min": "b5328",
        "max": "b5339"
      },
      "E445": {
        "count": 12,
        "min": "b5340",
        "max": "b5351"
      },
      "E446": {
        "count": 12,
        "min": "b5352",
        "max": "b5363"
      },
      "E447": {
        "count": 12,
        "min": "b5364",
        "max": "b5375"
      },
      "E448": {
        "count": 12,
        "min": "b5376",
        "max": "b5387"
      },
      "E449": {
        "count": 12,
        "min": "b5388",
        "max": "b5399"
      },
      "E450": {
        "count": 12,
        "min": "b5400",
        "max": "b5411"
      },
      "E451": {
        "count": 12,
        "min": "b5412",
        "max": "b5423"
      },
      "E452": {
        "count": 12,
        "min": "b5424",
        "max": "b5435"
      },
      "E453": {
        "count": 12,
        "min": "b5436",
        "max": "b5447"
      },
      "E454": {
        "count": 12,
        "min": "b5448",
        "max": "b5459"
      },
      "E455": {
        "count": 12,
        "min": "b5460",
        "max": "b5471"
      },
      "E456": {
        "count": 12,
        "min": "b5472",
        "max": "b5483"
      },
      "E457": {
        "count": 12,
        "min": "b5484",
        "max": "b5495"
      },
      "E458": {
        "count": 12,
        "min": "b5496",
        "max": "b5507"
      },
      "E459": {
        "count": 12,
        "min": "b5508",
        "max": "b5519"
      },
      "E460": {
        "count": 12,
        "min": "b5520",
        "max": "b5531"
      },
      "E461": {
        "count": 12,
        "min": "b5532",
        "max": "b5543"
      },
      "E462": {
        "count": 12,
        "min": "b5544",
        "max": "b5555"
      },
      "E463": {
        "count": 12,
        "min": "b5556",
        "max": "b5567"
      },
      "E464": {
        "count": 12,
        "min": "b5568",
        "max": "b5579"
      },
      "E465": {
        "count": 12,
        "min": "b5580",
        "max": "b5591"
      },
      "E466": {
        "count": 12,
        "min": "b5592",
        "max": "b5603"
      },
      "E467": {
        "count": 12,
        "min": "b5604",
        "max": "b5615"
      },
      "E468": {
        "count": 12,
        "min": "b5616",
        "max": "b5627"
      },
      "E469": {
        "count": 12,
        "min": "b5628",
        "max": "b5639"
      },
      "E470": {
        "count": 12,
        "min": "b5640",
        "max": "b5651"
      },
      "E471": {
        "count": 12,
        "min": "b5652",
        "max": "b5663"
      },
      "E472": {
        "count": 12,
        "min": "b5664",
        "max": "b5675"
      },
      "E473": {
        "count": 12,
        "min": "b5676",
        "max": "b5687"
      },
      "E474": {
        "count": 12,
        "min": "b5688",
        "max": "b5699"
      },
      "E475": {
        "count": 12,
        "min": "b5700",
        "max": "b5711"
      },
      "E476": {
        "count": 12,
        "min": "b5712",
        "max": "b5723"
      },
      "E477": {
        "count": 12,
        "min": "b5724",
        "max": "b5735"
      },
      "E478": {
        "count": 12,
        "min": "b5736",
        "max": "b5747"
      },
      "E479": {
        "count": 12,
        "min": "b5748",
        "max": "b5759"
      },
      "E480": {
        "count": 12,
        "min": "b5760",
        "max": "b5771"
      },
      "E481": {
        "count": 12,
        "min": "b5772",
        "max": "b5783"
      },
      "E482": {
        "count": 12,
        "min": "b5784",
        "max": "b5795"
      },
      "E483": {
        "count": 12,
        "min": "b5796",
        "max": "b5807"
      },
      "E484": {
        "count": 12,
        "min": "b5808",
        "max": "b5819"
      },
      "E485": {
        "count": 12,
        "min": "b5820",
        "max": "b5831"
      },
      "E486": {
        "count": 12,
        "min": "b5832",
        "max": "b5843"
      },
      "E487": {
        "count": 12,
        "min": "b5844",
        "max": "b5855"
      },
      "E488": {
        "count": 12,
        "min": "b5856",
        "max": "b5867"
      },
      "E489": {
        "count": 12,
        "min": "b5868",
        "max": "b5879"
      },
      "E490": {
        "count": 12,
        "min": "b5880",
        "max": "b5891"
      },
      "E491": {
        "count": 12,
        "min": "b5892",
        "max": "b5903"
      },
      "E492": {
        "count": 12,
        "min": "b5904",
        "max": "b5915"
      },
      "E493": {
        "count": 12,
        "min": "b5916",
        "max": "b5927"
      },
      "E494": {
        "count": 12,
        "min": "b5928",
        "max": "b5939"
      },
      "E495": {
        "count": 12,
        "min": "b5940",
        "max": "b5951"
      },
      "E496": {
        "count": 12,
        "min": "b5952",
        "max": "b5963"
      },
      "E497": {
        "count": 12,
        "min": "b5964",
        "max": "b5975"
      },
      "E498": {
        "count": 12,
        "min": "b5976",
        "max": "b5987"
      },
      "E499": {
        "count": 12,
        "min": "b5988",
        "max": "b5999"
      },
      "E500": {
        "count": 12,
        "min": "b6000",
        "max": "b6011"
      },
      "E501": {
        "count": 12,
        "min": "b6012",
        "max": "b6023"
      },
      "E502": {
        "count": 12,
        "min": "b6024",
        "max": "b6035"
      },
      "E503": {
        "count": 12,
        "min": "b6036",
        "max": "b6047"
      },
      "E504": {
        "count": 12,
        "min": "b6048",
        "max": "b6059"
      },
      "E505": {
        "count": 12,
        "min": "b6060",
        "max": "b6071"
      },
      "E506": {
        "count": 12,
        "min": "b6072",
        "max": "b6083"
      },
      "E507": {
        "count": 12,
        "min": "b6084",
        "max": "b6095"
      },
      "E508": {
        "count": 12,
        "min": "b6096",
        "max": "b6107"
      },
      "E509": {
        "count": 12,
        "min": "b6108",
        "max": "b6119"
      },
      "E510": {
        "count": 12,
        "min": "b6120",
        "max": "b6131"
      },
      "E511": {
        "count": 12,
        "min": "b6132",
        "max": "b6143"
      },
      "E512": {
        "count": 12,
        "min": "b6144",
        "max": "b6155"
      },
      "E513": {
        "count": 12,
        "min": "b6156",
        "max": "b6167"
      },
      "E514": {
        "count": 12,
        "min": "b6168",
        "max": "b6179"
      },
      "E515": {
        "count": 12,
        "min": "b6180",
        "max": "b6191"
      },
      "E516": {
        "count": 12,
        "min": "b6192",
        "max": "b6203"
      },
      "E517": {
        "count": 12,
        "min": "b6204",
        "max": "b6215"
      },
      "E518": {
        "count": 12,
        "min": "b6216",
        "max": "b6227"
      },
      "E519": {
        "count": 12,
        "min": "b6228",
        "max": "b6239"
      },
      "E520": {
        "count": 12,
        "min": "b6240",
        "max": "b6251"
      },
      "E521": {
        "count": 12,
        "min": "b6252",
        "max": "b6263"
      },
      "E522": {
        "count": 12,
        "min": "b6264",
        "max": "b6275"
      },
      "E523": {
        "count": 12,
        "min": "b6276",
        "max": "b6287"
      },
      "E524": {
        "count": 12,
        "min": "b6288",
        "max": "b6299"
      },
      "E525": {
        "count": 12,
        "min": "b6300",
        "max": "b6311"
      },
      "E526": {
        "count": 12,
        "min": "b6312",
        "max": "b6323"
      },
      "E527": {
        "count": 12,
        "min": "b6324",
        "max": "b6335"
      },
      "E528": {
        "count": 12,
        "min": "b6336",
        "max": "b6347"
      },
      "E529": {
        "count": 12,
        "min": "b6348",
        "max": "b6359"
      },
      "E530": {
        "count": 12,
        "min": "b6360",
        "max": "b6371"
      },
      "E531": {
        "count": 12,
        "min": "b6372",
        "max": "b6383"
      },
      "E532": {
        "count": 12,
        "min": "b6384",
        "max": "b6395"
      },
      "E533": {
        "count": 12,
        "min": "b6396",
        "max": "b6407"
      },
      "E534": {
        "count": 12,
        "min": "b6408",
        "max": "b6419"
      },
      "E535": {
        "count": 12,
        "min": "b6420",
        "max": "b6431"
      },
      "E536": {
        "count": 12,
        "min": "b6432",
        "max": "b6443"
      },
      "E537": {
        "count": 12,
        "min": "b6444",
        "max": "b6455"
      },
      "E538": {
        "count": 12,
        "min": "b6456",
        "max": "b6467"
      },
      "E539": {
        "count": 12,
        "min": "b6468",
        "max": "b6479"
      },
      "E540": {
        "count": 12,
        "min": "b6480",
        "max": "b6491"
      },
      "E541": {
        "count": 12,
        "min": "b6492",
        "max": "b6503"
      },
      "E542": {
        "count": 12,
        "min": "b6504",
        "max": "b6515"
      },
      "E543": {
        "count": 12,
        "min": "b6516",
        "max": "b6527"
      },
      "E544": {
        "count": 12,
        "min": "b6528",
        "max": "b6539"
      },
      "E545": {
        "count": 12,
        "min": "b6540",
        "max": "b6551"
      },
      "E546": {
        "count": 12,
        "min": "b6552",
        "max": "b6563"
      },
      "E547": {
        "count": 12,
        "min": "b6564",
        "max": "b6575"
      },
      "E548": {
        "count": 12,
        "min": "b6576",
        "max": "b6587"
      },
      "E549": {
        "count": 12,
        "min": "b6588",
        "max": "b6599"
      },
      "E550": {
        "count": 12,
        "min": "b6600",
        "max": "b6611"
      },
      "E551": {
        "count": 12,
        "min": "b6612",
        "max": "b6623"
      },
      "E552": {
        "count": 12,
        "min": "b6624",
        "max": "b6635"
      },
      "E553": {
        "count": 12,
        "min": "b6636",
        "max": "b6647"
      },
      "E554": {
        "count": 12,
        "min": "b6648",
        "max": "b6659"
      },
      "E555": {
        "count": 12,
        "min": "b6660",
        "max": "b6671"
      },
      "E556": {
        "count": 12,
        "min": "b6672",
        "max": "b6683"
      },
      "E557": {
        "count": 12,
        "min": "b6684",
        "max": "b6695"
      },
      "E558": {
        "count": 12,
        "min": "b6696",
        "max": "b6707"
      },
      "E559": {
        "count": 12,
        "min": "b6708",
        "max": "b6719"
      },
      "E560": {
        "count": 12,
        "min": "b6720",
        "max": "b6731"
      },
      "E561": {
        "count": 12,
        "min": "b6732",
        "max": "b6743"
      },
      "E562": {
        "count": 12,
        "min": "b6744",
        "max": "b6755"
      },
      "E563": {
        "count": 12,
        "min": "b6756",
        "max": "b6767"
      },
      "E564": {
        "count": 12,
        "min": "b6768",
        "max": "b6779"
      },
      "E565": {
        "count": 12,
        "min": "b6780",
        "max": "b6791"
      },
      "E566": {
        "count": 12,
        "min": "b6792",
        "max": "b6803"
      },
      "E567": {
        "count": 12,
        "min": "b6804",
        "max": "b6815"
      },
      "E568": {
        "count": 12,
        "min": "b6816",
        "max": "b6827"
      },
      "E569": {
        "count": 12,
        "min": "b6828",
        "max": "b6839"
      },
      "E570": {
        "count": 12,
        "min": "b6840",
        "max": "b6851"
      },
      "E571": {
        "count": 12,
        "min": "b6852",
        "max": "b6863"
      },
      "E572": {
        "count": 12,
        "min": "b6864",
        "max": "b6875"
      },
      "E573": {
        "count": 12,
        "min": "b6876",
        "max": "b6887"
      },
      "E574": {
        "count": 12,
        "min": "b6888",
        "max": "b6899"
      },
      "E575": {
        "count": 12,
        "min": "b6900",
        "max": "b6911"
      },
      "E576": {
        "count": 12,
        "min": "b6912",
        "max": "b6923"
      },
      "E577": {
        "count": 12,
        "min": "b6924",
        "max": "b6935"
      },
      "E578": {
        "count": 12,
        "min": "b6936",
        "max": "b6947"
      },
      "E579": {
        "count": 12,
        "min": "b6948",
        "max": "b6959"
      },
      "E580": {
        "count": 12,
        "min": "b6960",
        "max": "b6971"
      },
      "E581": {
        "count": 12,
        "min": "b6972",
        "max": "b6983"
      },
      "E582": {
        "count": 12,
        "min": "b6984",
        "max": "b6995"
      },
      "E583": {
        "count": 12,
        "min": "b6996",
        "max": "b7007"
      },
      "E584": {
        "count": 12,
        "min": "b7008",
        "max": "b7019"
      },
      "E585": {
        "count": 12,
        "min": "b7020",
        "max": "b7031"
      },
      "E586": {
        "count": 12,
        "min": "b7032",
        "max": "b7043"
      },
      "E587": {
        "count": 12,
        "min": "b7044",
        "max": "b7055"
      },
      "E588": {
        "count": 12,
        "min": "b7056",
        "max": "b7067"
      },
      "E589": {
        "count": 12,
        "min": "b7068",
        "max": "b7079"
      },
      "E590": {
        "count": 12,
        "min": "b7080",
        "max": "b7091"
      },
      "E591": {
        "count": 12,
        "min": "b7092",
        "max": "b7103"
      },
      "E592": {
        "count": 12,
        "min": "b7104",
        "max": "b7115"
      },
      "E593": {
        "count": 12,
        "min": "b7116",
        "max": "b7127"
      },
      "E594": {
        "count": 12,
        "min": "b7128",
        "max": "b7139"
      },
      "E595": {
        "count": 12,
        "min": "b7140",
        "max": "b7151"
      },
      "E596": {
        "count": 12,
        "min": "b7152",
        "max": "b7163"
      },
      "E597": {
        "count": 12,
        "min": "b7164",
        "max": "b7175"
      },
      "E598": {
        "count": 12,
        "min": "b7176",
        "max": "b7187"
      },
      "E599": {
        "count": 12,
        "min": "b7188",
        "max": "b7199"
      },
      "E600": {
        "count": 12,
        "min": "b7200",
        "max": "b7211"
      },
      "E601": {
        "count": 12,
        "min": "b7212",
        "max": "b7223"
      },
      "E602": {
        "count": 12,
        "min": "b7224",
        "max": "b7235"
      },
      "E603": {
        "count": 12,
        "min": "b7236",
        "max": "b7247"
      },
      "E604": {
        "count": 12,
        "min": "b7248",
        "max": "b7259"
      },
      "E605": {
        "count": 12,
        "min": "b7260",
        "max": "b7271"
      },
      "E606": {
        "count": 12,
        "min": "b7272",
        "max": "b7283"
      },
      "E607": {
        "count": 12,
        "min": "b7284",
        "max": "b7295"
      },
      "E608": {
        "count": 12,
        "min": "b7296",
        "max": "b7307"
      },
      "E609": {
        "count": 12,
        "min": "b7308",
        "max": "b7319"
      },
      "E610": {
        "count": 12,
        "min": "b7320",
        "max": "b7331"
      },
      "E611": {
        "count": 12,
        "min": "b7332",
        "max": "b7343"
      },
      "E612": {
        "count": 12,
        "min": "b7344",
        "max": "b7355"
      },
      "E613": {
        "count": 12,
        "min": "b7356",
        "max": "b7367"
      },
      "E614": {
        "count": 12,
        "min": "b7368",
        "max": "b7379"
      },
      "E615": {
        "count": 12,
        "min": "b7380",
        "max": "b7391"
      },
      "E616": {
        "count": 12,
        "min": "b7392",
        "max": "b7403"
      },
      "E617": {
        "count": 12,
        "min": "b7404",
        "max": "b7415"
      },
      "E618": {
        "count": 12,
        "min": "b7416",
        "max": "b7427"
      },
      "E619": {
        "count": 12,
        "min": "b7428",
        "max": "b7439"
      },
      "E620": {
        "count": 12,
        "min": "b7440",
        "max": "b7451"
      },
      "E621": {
        "count": 12,
        "min": "b7452",
        "max": "b7463"
      },
      "E622": {
        "count": 12,
        "min": "b7464",
        "max": "b7475"
      },
      "E623": {
        "count": 12,
        "min": "b7476",
        "max": "b7487"
      },
      "E624": {
        "count": 12,
        "min": "b7488",
        "max": "b7499"
      },
      "E625": {
        "count": 12,
        "min": "b7500",
        "max": "b7511"
      },
      "E626": {
        "count": 12,
        "min": "b7512",
        "max": "b7523"
      },
      "E627": {
        "count": 12,
        "min": "b7524",
        "max": "b7535"
      },
      "E628": {
        "count": 12,
        "min": "b7536",
        "max": "b7547"
      },
      "E629": {
        "count": 12,
        "min": "b7548",
        "max": "b7559"
      },
      "E630": {
        "count": 12,
        "min": "b7560",
        "max": "b7571"
      },
      "E631": {
        "count": 12,
        "min": "b7572",
        "max": "b7583"
      },
      "E632": {
        "count": 12,
        "min": "b7584",
        "max": "b7595"
      },
      "E633": {
        "count": 12,
        "min": "b7596",
        "max": "b7607"
      },
      "E634": {
        "count": 12,
        "min": "b7608",
        "max": "b7619"
      },
      "E635": {
        "count": 12,
        "min": "b7620",
        "max": "b7631"
      },
      "E636": {
        "count": 12,
        "min": "b7632",
        "max": "b7643"
      },
      "E637": {
        "count": 12,
        "min": "b7644",
        "max": "b7655"
      },
      "E638": {
        "count": 12,
        "min": "b7656",
        "max": "b7667"
      },
      "E639": {
        "count": 12,
        "min": "b7668",
        "max": "b7679"
      },
      "E640": {
        "count": 12,
        "min": "b7680",
        "max": "b7691"
      },
      "E641": {
        "count": 12,
        "min": "b7692",
        "max": "b7703"
      },
      "E642": {
        "count": 12,
        "min": "b7704",
        "max": "b7715"
      },
      "E643": {
        "count": 12,
        "min": "b7716",
        "max": "b7727"
      },
      "E644": {
        "count": 12,
        "min": "b7728",
        "max": "b7739"
      },
      "E645": {
        "count": 12,
        "min": "b7740",
        "max": "b7751"
      },
      "E646": {
        "count": 12,
        "min": "b7752",
        "max": "b7763"
      },
      "E647": {
        "count": 12,
        "min": "b7764",
        "max": "b7775"
      },
      "E648": {
        "count": 12,
        "min": "b7776",
        "max": "b7787"
      },
      "E649": {
        "count": 12,
        "min": "b7788",
        "max": "b7799"
      },
      "E650": {
        "count": 12,
        "min": "b7800",
        "max": "b7811"
      },
      "E651": {
        "count": 12,
        "min": "b7812",
        "max": "b7823"
      },
      "E652": {
        "count": 12,
        "min": "b7824",
        "max": "b7835"
      },
      "E653": {
        "count": 12,
        "min": "b7836",
        "max": "b7847"
      },
      "E654": {
        "count": 12,
        "min": "b7848",
        "max": "b7859"
      },
      "E655": {
        "count": 12,
        "min": "b7860",
        "max": "b7871"
      },
      "E656": {
        "count": 12,
        "min": "b7872",
        "max": "b7883"
      },
      "E657": {
        "count": 12,
        "min": "b7884",
        "max": "b7895"
      },
      "E658": {
        "count": 12,
        "min": "b7896",
        "max": "b7907"
      },
      "E659": {
        "count": 12,
        "min": "b7908",
        "max": "b7919"
      },
      "E660": {
        "count": 12,
        "min": "b7920",
        "max": "b7931"
      },
      "E661": {
        "count": 12,
        "min": "b7932",
        "max": "b7943"
      },
      "E662": {
        "count": 12,
        "min": "b7944",
        "max": "b7955"
      },
      "E663": {
        "count": 12,
        "min": "b7956",
        "max": "b7967"
      },
      "E664": {
        "count": 12,
        "min": "b7968",
        "max": "b7979"
      },
      "E665": {
        "count": 12,
        "min": "b7980",
        "max": "b7991"
      },
      "E666": {
        "count": 12,
        "min": "b7992",
        "max": "b8003"
      },
      "E667": {
        "count": 12,
        "min": "b8004",
        "max": "b8015"
      },
      "E668": {
        "count": 12,
        "min": "b8016",
        "max": "b8027"
      },
      "E669": {
        "count": 12,
        "min": "b8028",
        "max": "b8039"
      },
      "E670": {
        "count": 12,
        "min": "b8040",
        "max": "b8051"
      },
      "E671": {
        "count": 12,
        "min": "b8052",
        "max": "b8063"
      },
      "E672": {
        "count": 12,
        "min": "b8064",
        "max": "b8075"
      },
      "E673": {
        "count": 12,
        "min": "b8076",
        "max": "b8087"
      },
      "E674": {
        "count": 12,
        "min": "b8088",
        "max": "b8099"
      },
      "E675": {
        "count": 12,
        "min": "b8100",
        "max": "b8111"
      },
      "E676": {
        "count": 12,
        "min": "b8112",
        "max": "b8123"
      },
      "E677": {
        "count": 12,
        "min": "b8124",
        "max": "b8135"
      },
      "E678": {
        "count": 12,
        "min": "b8136",
        "max": "b8147"
      },
      "E679": {
        "count": 12,
        "min": "b8148",
        "max": "b8159"
      },
      "E680": {
        "count": 12,
        "min": "b8160",
        "max": "b8171"
      },
      "E681": {
        "count": 12,
        "min": "b8172",
        "max": "b8183"
      },
      "E682": {
        "count": 12,
        "min": "b8184",
        "max": "b8195"
      },
      "E683": {
        "count": 12,
        "min": "b8196",
        "max": "b8207"
      },
      "E684": {
        "count": 12,
        "min": "b8208",
        "max": "b8219"
      },
      "E685": {
        "count": 12,
        "min": "b8220",
        "max": "b8231"
      },
      "E686": {
        "count": 12,
        "min": "b8232",
        "max": "b8243"
      },
      "E687": {
        "count": 12,
        "min": "b8244",
        "max": "b8255"
      },
      "E688": {
        "count": 12,
        "min": "b8256",
        "max": "b8267"
      },
      "E689": {
        "count": 12,
        "min": "b8268",
        "max": "b8279"
      },
      "E690": {
        "count": 12,
        "min": "b8280",
        "max": "b8291"
      },
      "E691": {
        "count": 12,
        "min": "b8292",
        "max": "b8303"
      },
      "E692": {
        "count": 12,
        "min": "b8304",
        "max": "b8315"
      },
      "E693": {
        "count": 12,
        "min": "b8316",
        "max": "b8327"
      },
      "E694": {
        "count": 12,
        "min": "b8328",
        "max": "b8339"
      },
      "E695": {
        "count": 12,
        "min": "b8340",
        "max": "b8351"
      },
      "E696": {
        "count": 12,
        "min": "b8352",
        "max": "b8363"
      },
      "E697": {
        "count": 12,
        "min": "b8364",
        "max": "b8375"
      },
      "E698": {
        "count": 12,
        "min": "b8376",
        "max": "b8387"
      },
      "E699": {
        "count": 12,
        "min": "b8388",
        "max": "b8399"
      },
      "E700": {
        "count": 12,
        "min": "b8400",
        "max": "b8411"
      },
      "E701": {
        "count": 12,
        "min": "b8412",
        "max": "b8423"
      },
      "E702": {
        "count": 12,
        "min": "b8424",
        "max": "b8435"
      },
      "E703": {
        "count": 12,
        "min": "b8436",
        "max": "b8447"
      },
      "E704": {
        "count": 12,
        "min": "b8448",
        "max": "b8459"
      },
      "E705": {
        "count": 12,
        "min": "b8460",
        "max": "b8471"
      },
      "E706": {
        "count": 12,
        "min": "b8472",
        "max": "b8483"
      },
      "E707": {
        "count": 12,
        "min": "b8484",
        "max": "b8495"
      },
      "E708": {
        "count": 12,
        "min": "b8496",
        "max": "b8507"
      },
      "E709": {
        "count": 12,
        "min": "b8508",
        "max": "b8519"
      },
      "E710": {
        "count": 12,
        "min": "b8520",
        "max": "b8531"
      },
      "E711": {
        "count": 12,
        "min": "b8532",
        "max": "b8543"
      },
      "E712": {
        "count": 12,
        "min": "b8544",
        "max": "b8555"
      },
      "E713": {
        "count": 12,
        "min": "b8556",
        "max": "b8567"
      },
      "E714": {
        "count": 12,
        "min": "b8568",
        "max": "b8579"
      },
      "E715": {
        "count": 12,
        "min": "b8580",
        "max": "b8591"
      },
      "E716": {
        "count": 12,
        "min": "b8592",
        "max": "b8603"
      },
      "E717": {
        "count": 12,
        "min": "b8604",
        "max": "b8615"
      },
      "E718": {
        "count": 12,
        "min": "b8616",
        "max": "b8627"
      },
      "E719": {
        "count": 12,
        "min": "b8628",
        "max": "b8639"
      },
      "E720": {
        "count": 12,
        "min": "b8640",
        "max": "b8651"
      },
      "E721": {
        "count": 12,
        "min": "b8652",
        "max": "b8663"
      },
      "E722": {
        "count": 12,
        "min": "b8664",
        "max": "b8675"
      },
      "E723": {
        "count": 12,
        "min": "b8676",
        "max": "b8687"
      },
      "E724": {
        "count": 12,
        "min": "b8688",
        "max": "b8699"
      },
      "E725": {
        "count": 12,
        "min": "b8700",
        "max": "b8711"
      },
      "E726": {
        "count": 12,
        "min": "b8712",
        "max": "b8723"
      },
      "E727": {
        "count": 12,
        "min": "b8724",
        "max": "b8735"
      },
      "E728": {
        "count": 12,
        "min": "b8736",
        "max": "b8747"
      },
      "E729": {
        "count": 12,
        "min": "b8748",
        "max": "b8759"
      },
      "E730": {
        "count": 12,
        "min": "b8760",
        "max": "b8771"
      },
      "E731": {
        "count": 12,
        "min": "b8772",
        "max": "b8783"
      },
      "E732": {
        "count": 12,
        "min": "b8784",
        "max": "b8795"
      },
      "E733": {
        "count": 12,
        "min": "b8796",
        "max": "b8807"
      },
      "E734": {
        "count": 12,
        "min": "b8808",
        "max": "b8819"
      },
      "E735": {
        "count": 12,
        "min": "b8820",
        "max": "b8831"
      },
      "E736": {
        "count": 12,
        "min": "b8832",
        "max": "b8843"
      },
      "E737": {
        "count": 12,
        "min": "b8844",
        "max": "b8855"
      },
      "E738": {
        "count": 12,
        "min": "b8856",
        "max": "b8867"
      },
      "E739": {
        "count": 12,
        "min": "b8868",
        "max": "b8879"
      },
      "E740": {
        "count": 12,
        "min": "b8880",
        "max": "b8891"
      },
      "E741": {
        "count": 12,
        "min": "b8892",
        "max": "b8903"
      },
      "E742": {
        "count": 12,
        "min": "b8904",
        "max": "b8915"
      },
      "E743": {
        "count": 12,
        "min": "b8916",
        "max": "b8927"
      },
      "E744": {
        "count": 12,
        "min": "b8928",
        "max": "b8939"
      },
      "E745": {
        "count": 12,
        "min": "b8940",
        "max": "b8951"
      },
      "E746": {
        "count": 12,
        "min": "b8952",
        "max": "b8963"
      },
      "E747": {
        "count": 12,
        "min": "b8964",
        "max": "b8975"
      },
      "E748": {
        "count": 12,
        "min": "b8976",
        "max": "b8987"
      },
      "E749": {
        "count": 12,
        "min": "b8988",
        "max": "b8999"
      },
      "E750": {
        "count": 12,
        "min": "b9000",
        "max": "b9011"
      },
      "E751": {
        "count": 12,
        "min": "b9012",
        "max": "b9023"
      },
      "E752": {
        "count": 12,
        "min": "b9024",
        "max": "b9035"
      },
      "E753": {
        "count": 12,
        "min": "b9036",
        "max": "b9047"
      },
      "E754": {
        "count": 12,
        "min": "b9048",
        "max": "b9059"
      },
      "E755": {
        "count": 12,
        "min": "b9060",
        "max": "b9071"
      },
      "E756": {
        "count": 12,
        "min": "b9072",
        "max": "b9083"
      },
      "E757": {
        "count": 12,
        "min": "b9084",
        "max": "b9095"
      },
      "E758": {
        "count": 12,
        "min": "b9096",
        "max": "b9107"
      },
      "E759": {
        "count": 12,
        "min": "b9108",
        "max": "b9119"
      },
      "E760": {
        "count": 12,
        "min": "b9120",
        "max": "b9131"
      },
      "E761": {
        "count": 12,
        "min": "b9132",
        "max": "b9143"
      },
      "E762": {
        "count": 12,
        "min": "b9144",
        "max": "b9155"
      },
      "E763": {
        "count": 12,
        "min": "b9156",
        "max": "b9167"
      },
      "E764": {
        "count": 12,
        "min": "b9168",
        "max": "b9179"
      },
      "E765": {
        "count": 12,
        "min": "b9180",
        "max": "b9191"
      },
      "E766": {
        "count": 12,
        "min": "b9192",
        "max": "b9203"
      },
      "E767": {
        "count": 12,
        "min": "b9204",
        "max": "b9215"
      },
      "E768": {
        "count": 12,
        "min": "b9216",
        "max": "b9227"
      },
      "E769": {
        "count": 12,
        "min": "b9228",
        "max": "b9239"
      },
      "E770": {
        "count": 12,
        "min": "b9240",
        "max": "b9251"
      },
      "E771": {
        "count": 12,
        "min": "b9252",
        "max": "b9263"
      },
      "E772": {
        "count": 12,
        "min": "b9264",
        "max": "b9275"
      },
      "E773": {
        "count": 12,
        "min": "b9276",
        "max": "b9287"
      },
      "E774": {
        "count": 12,
        "min": "b9288",
        "max": "b9299"
      },
      "E775": {
        "count": 12,
        "min": "b9300",
        "max": "b9311"
      },
      "E776": {
        "count": 12,
        "min": "b9312",
        "max": "b9323"
      },
      "E777": {
        "count": 12,
        "min": "b9324",
        "max": "b9335"
      },
      "E778": {
        "count": 12,
        "min": "b9336",
        "max": "b9347"
      },
      "E779": {
        "count": 12,
        "min": "b9348",
        "max": "b9359"
      },
      "E780": {
        "count": 12,
        "min": "b9360",
        "max": "b9371"
      },
      "E781": {
        "count": 12,
        "min": "b9372",
        "max": "b9383"
      },
      "E782": {
        "count": 12,
        "min": "b9384",
        "max": "b9395"
      },
      "E783": {
        "count": 12,
        "min": "b9396",
        "max": "b9407"
      },
      "E784": {
        "count": 12,
        "min": "b9408",
        "max": "b9419"
      },
      "E785": {
        "count": 12,
        "min": "b9420",
        "max": "b9431"
      },
      "E786": {
        "count": 12,
        "min": "b9432",
        "max": "b9443"
      },
      "E787": {
        "count": 12,
        "min": "b9444",
        "max": "b9455"
      },
      "E788": {
        "count": 12,
        "min": "b9456",
        "max": "b9467"
      },
      "E789": {
        "count": 12,
        "min": "b9468",
        "max": "b9479"
      },
      "E790": {
        "count": 12,
        "min": "b9480",
        "max": "b9491"
      },
      "E791": {
        "count": 12,
        "min": "b9492",
        "max": "b9503"
      },
      "E792": {
        "count": 12,
        "min": "b9504",
        "max": "b9515"
      },
      "E793": {
        "count": 12,
        "min": "b9516",
        "max": "b9527"
      },
      "E794": {
        "count": 12,
        "min": "b9528",
        "max": "b9539"
      },
      "E795": {
        "count": 12,
        "min": "b9540",
        "max": "b9551"
      },
      "E796": {
        "count": 12,
        "min": "b9552",
        "max": "b9563"
      },
      "E797": {
        "count": 12,
        "min": "b9564",
        "max": "b9575"
      },
      "E798": {
        "count": 12,
        "min": "b9576",
        "max": "b9587"
      },
      "E799": {
        "count": 12,
        "min": "b9588",
        "max": "b9599"
      },
      "E800": {
        "count": 12,
        "min": "b9600",
        "max": "b9611"
      },
      "E801": {
        "count": 12,
        "min": "b9612",
        "max": "b9623"
      },
      "E802": {
        "count": 12,
        "min": "b9624",
        "max": "b9635"
      },
      "E803": {
        "count": 12,
        "min": "b9636",
        "max": "b9647"
      },
      "E804": {
        "count": 12,
        "min": "b9648",
        "max": "b9659"
      },
      "E805": {
        "count": 12,
        "min": "b9660",
        "max": "b9671"
      },
      "E806": {
        "count": 12,
        "min": "b9672",
        "max": "b9683"
      },
      "E807": {
        "count": 12,
        "min": "b9684",
        "max": "b9695"
      },
      "E808": {
        "count": 12,
        "min": "b9696",
        "max": "b9707"
      },
      "E809": {
        "count": 12,
        "min": "b9708",
        "max": "b9719"
      },
      "E810": {
        "count": 12,
        "min": "b9720",
        "max": "b9731"
      },
      "E811": {
        "count": 12,
        "min": "b9732",
        "max": "b9743"
      },
      "E812": {
        "count": 12,
        "min": "b9744",
        "max": "b9755"
      },
      "E813": {
        "count": 12,
        "min": "b9756",
        "max": "b9767"
      },
      "E814": {
        "count": 12,
        "min": "b9768",
        "max": "b9779"
      },
      "E815": {
        "count": 12,
        "min": "b9780",
        "max": "b9791"
      },
      "E816": {
        "count": 12,
        "min": "b9792",
        "max": "b9803"
      },
      "E817": {
        "count": 12,
        "min": "b9804",
        "max": "b9815"
      },
      "E818": {
        "count": 12,
        "min": "b9816",
        "max": "b9827"
      },
      "E819": {
        "count": 12,
        "min": "b9828",
        "max": "b9839"
      },
      "E820": {
        "count": 12,
        "min": "b9840",
        "max": "b9851"
      },
      "E821": {
        "count": 12,
        "min": "b9852",
        "max": "b9863"
      },
      "E822": {
        "count": 12,
        "min": "b9864",
        "max": "b9875"
      },
      "E823": {
        "count": 12,
        "min": "b9876",
        "max": "b9887"
      },
      "E824": {
        "count": 12,
        "min": "b9888",
        "max": "b9899"
      },
      "E825": {
        "count": 12,
        "min": "b9900",
        "max": "b9911"
      },
      "E826": {
        "count": 12,
        "min": "b9912",
        "max": "b9923"
      },
      "E827": {
        "count": 12,
        "min": "b9924",
        "max": "b9935"
      },
      "E828": {
        "count": 12,
        "min": "b9936",
        "max": "b9947"
      },
      "E829": {
        "count": 12,
        "min": "b9948",
        "max": "b9959"
      },
      "E830": {
        "count": 12,
        "min": "b9960",
        "max": "b9971"
      },
      "E831": {
        "count": 12,
        "min": "b9972",
        "max": "b9983"
      },
      "E832": {
        "count": 12,
        "min": "b9984",
        "max": "b9995"
      },
      "E833": {
        "count": 12,
        "min": "b9996",
        "max": "b10007"
      },
      "E834": {
        "count": 12,
        "min": "b10008",
        "max": "b10019"
      },
      "E835": {
        "count": 12,
        "min": "b10020",
        "max": "b10031"
      },
      "E836": {
        "count": 12,
        "min": "b10032",
        "max": "b10043"
      },
      "E837": {
        "count": 12,
        "min": "b10044",
        "max": "b10055"
      },
      "E838": {
        "count": 12,
        "min": "b10056",
        "max": "b10067"
      },
      "E839": {
        "count": 12,
        "min": "b10068",
        "max": "b10079"
      },
      "E840": {
        "count": 12,
        "min": "b10080",
        "max": "b10091"
      },
      "E841": {
        "count": 12,
        "min": "b10092",
        "max": "b10103"
      },
      "E842": {
        "count": 12,
        "min": "b10104",
        "max": "b10115"
      },
      "E843": {
        "count": 12,
        "min": "b10116",
        "max": "b10127"
      },
      "E844": {
        "count": 12,
        "min": "b10128",
        "max": "b10139"
      },
      "E845": {
        "count": 12,
        "min": "b10140",
        "max": "b10151"
      },
      "E846": {
        "count": 12,
        "min": "b10152",
        "max": "b10163"
      },
      "E847": {
        "count": 12,
        "min": "b10164",
        "max": "b10175"
      },
      "E848": {
        "count": 12,
        "min": "b10176",
        "max": "b10187"
      },
      "E849": {
        "count": 12,
        "min": "b10188",
        "max": "b10199"
      },
      "E850": {
        "count": 12,
        "min": "b10200",
        "max": "b10211"
      },
      "E851": {
        "count": 12,
        "min": "b10212",
        "max": "b10223"
      },
      "E852": {
        "count": 12,
        "min": "b10224",
        "max": "b10235"
      },
      "E853": {
        "count": 12,
        "min": "b10236",
        "max": "b10247"
      },
      "E854": {
        "count": 12,
        "min": "b10248",
        "max": "b10259"
      },
      "E855": {
        "count": 12,
        "min": "b10260",
        "max": "b10271"
      },
      "E856": {
        "count": 12,
        "min": "b10272",
        "max": "b10283"
      },
      "E857": {
        "count": 12,
        "min": "b10284",
        "max": "b10295"
      },
      "E858": {
        "count": 12,
        "min": "b10296",
        "max": "b10307"
      },
      "E859": {
        "count": 12,
        "min": "b10308",
        "max": "b10319"
      },
      "E860": {
        "count": 12,
        "min": "b10320",
        "max": "b10331"
      },
      "E861": {
        "count": 12,
        "min": "b10332",
        "max": "b10343"
      },
      "E862": {
        "count": 12,
        "min": "b10344",
        "max": "b10355"
      },
      "E863": {
        "count": 12,
        "min": "b10356",
        "max": "b10367"
      },
      "E864": {
        "count": 12,
        "min": "b10368",
        "max": "b10379"
      },
      "E865": {
        "count": 12,
        "min": "b10380",
        "max": "b10391"
      },
      "E866": {
        "count": 12,
        "min": "b10392",
        "max": "b10403"
      },
      "E867": {
        "count": 12,
        "min": "b10404",
        "max": "b10415"
      },
      "E868": {
        "count": 12,
        "min": "b10416",
        "max": "b10427"
      },
      "E869": {
        "count": 12,
        "min": "b10428",
        "max": "b10439"
      },
      "E870": {
        "count": 12,
        "min": "b10440",
        "max": "b10451"
      },
      "E871": {
        "count": 12,
        "min": "b10452",
        "max": "b10463"
      },
      "E872": {
        "count": 12,
        "min": "b10464",
        "max": "b10475"
      },
      "E873": {
        "count": 12,
        "min": "b10476",
        "max": "b10487"
      },
      "E874": {
        "count": 12,
        "min": "b10488",
        "max": "b10499"
      },
      "E875": {
        "count": 12,
        "min": "b10500",
        "max": "b10511"
      },
      "E876": {
        "count": 12,
        "min": "b10512",
        "max": "b10523"
      },
      "E877": {
        "count": 12,
        "min": "b10524",
        "max": "b10535"
      },
      "E878": {
        "count": 12,
        "min": "b10536",
        "max": "b10547"
      },
      "E879": {
        "count": 12,
        "min": "b10548",
        "max": "b10559"
      },
      "E880": {
        "count": 12,
        "min": "b10560",
        "max": "b10571"
      },
      "E881": {
        "count": 12,
        "min": "b10572",
        "max": "b10583"
      },
      "E882": {
        "count": 12,
        "min": "b10584",
        "max": "b10595"
      },
      "E883": {
        "count": 12,
        "min": "b10596",
        "max": "b10607"
      },
      "E884": {
        "count": 12,
        "min": "b10608",
        "max": "b10619"
      },
      "E885": {
        "count": 12,
        "min": "b10620",
        "max": "b10631"
      },
      "E886": {
        "count": 12,
        "min": "b10632",
        "max": "b10643"
      },
      "E887": {
        "count": 12,
        "min": "b10644",
        "max": "b10655"
      },
      "E888": {
        "count": 12,
        "min": "b10656",
        "max": "b10667"
      },
      "E889": {
        "count": 12,
        "min": "b10668",
        "max": "b10679"
      },
      "E890": {
        "count": 12,
        "min": "b10680",
        "max": "b10691"
      },
      "E891": {
        "count": 12,
        "min": "b10692",
        "max": "b10703"
      },
      "E892": {
        "count": 12,
        "min": "b10704",
        "max": "b10715"
      },
      "E893": {
        "count": 12,
        "min": "b10716",
        "max": "b10727"
      },
      "E894": {
        "count": 12,
        "min": "b10728",
        "max": "b10739"
      },
      "E895": {
        "count": 12,
        "min": "b10740",
        "max": "b10751"
      },
      "E896": {
        "count": 12,
        "min": "b10752",
        "max": "b10763"
      },
      "E897": {
        "count": 12,
        "min": "b10764",
        "max": "b10775"
      },
      "E898": {
        "count": 12,
        "min": "b10776",
        "max": "b10787"
      },
      "E899": {
        "count": 12,
        "min": "b10788",
        "max": "b10799"
      },
      "E900": {
        "count": 12,
        "min": "b10800",
        "max": "b10811"
      },
      "E901": {
        "count": 12,
        "min": "b10812",
        "max": "b10823"
      },
      "E902": {
        "count": 12,
        "min": "b10824",
        "max": "b10835"
      },
      "E903": {
        "count": 12,
        "min": "b10836",
        "max": "b10847"
      },
      "E904": {
        "count": 12,
        "min": "b10848",
        "max": "b10859"
      },
      "E905": {
        "count": 12,
        "min": "b10860",
        "max": "b10871"
      },
      "E906": {
        "count": 12,
        "min": "b10872",
        "max": "b10883"
      },
      "E907": {
        "count": 12,
        "min": "b10884",
        "max": "b10895"
      },
      "E908": {
        "count": 12,
        "min": "b10896",
        "max": "b10907"
      },
      "E909": {
        "count": 12,
        "min": "b10908",
        "max": "b10919"
      },
      "E910": {
        "count": 12,
        "min": "b10920",
        "max": "b10931"
      },
      "E911": {
        "count": 12,
        "min": "b10932",
        "max": "b10943"
      },
      "E912": {
        "count": 12,
        "min": "b10944",
        "max": "b10955"
      },
      "E913": {
        "count": 12,
        "min": "b10956",
        "max": "b10967"
      },
      "E914": {
        "count": 12,
        "min": "b10968",
        "max": "b10979"
      },
      "E915": {
        "count": 12,
        "min": "b10980",
        "max": "b10991"
      },
      "E916": {
        "count": 12,
        "min": "b10992",
        "max": "b11003"
      },
      "E917": {
        "count": 12,
        "min": "b11004",
        "max": "b11015"
      },
      "E918": {
        "count": 12,
        "min": "b11016",
        "max": "b11027"
      },
      "E919": {
        "count": 12,
        "min": "b11028",
        "max": "b11039"
      },
      "E920": {
        "count": 12,
        "min": "b11040",
        "max": "b11051"
      },
      "E921": {
        "count": 12,
        "min": "b11052",
        "max": "b11063"
      },
      "E922": {
        "count": 12,
        "min": "b11064",
        "max": "b11075"
      },
      "E923": {
        "count": 12,
        "min": "b11076",
        "max": "b11087"
      },
      "E924": {
        "count": 12,
        "min": "b11088",
        "max": "b11099"
      },
      "E925": {
        "count": 12,
        "min": "b11100",
        "max": "b11111"
      },
      "E926": {
        "count": 12,
        "min": "b11112",
        "max": "b11123"
      },
      "E927": {
        "count": 12,
        "min": "b11124",
        "max": "b11135"
      },
      "E928": {
        "count": 12,
        "min": "b11136",
        "max": "b11147"
      },
      "E929": {
        "count": 12,
        "min": "b11148",
        "max": "b11159"
      },
      "E930": {
        "count": 12,
        "min": "b11160",
        "max": "b11171"
      },
      "E931": {
        "count": 12,
        "min": "b11172",
        "max": "b11183"
      },
      "E932": {
        "count": 12,
        "min": "b11184",
        "max": "b11195"
      },
      "E933": {
        "count": 12,
        "min": "b11196",
        "max": "b11207"
      },
      "E934": {
        "count": 12,
        "min": "b11208",
        "max": "b11219"
      },
      "E935": {
        "count": 12,
        "min": "b11220",
        "max": "b11231"
      },
      "E936": {
        "count": 12,
        "min": "b11232",
        "max": "b11243"
      },
      "E937": {
        "count": 12,
        "min": "b11244",
        "max": "b11255"
      },
      "E938": {
        "count": 12,
        "min": "b11256",
        "max": "b11267"
      },
      "E939": {
        "count": 12,
        "min": "b11268",
        "max": "b11279"
      },
      "E940": {
        "count": 12,
        "min": "b11280",
        "max": "b11291"
      },
      "E941": {
        "count": 12,
        "min": "b11292",
        "max": "b11303"
      },
      "E942": {
        "count": 12,
        "min": "b11304",
        "max": "b11315"
      },
      "E943": {
        "count": 12,
        "min": "b11316",
        "max": "b11327"
      },
      "E944": {
        "count": 12,
        "min": "b11328",
        "max": "b11339"
      },
      "E945": {
        "count": 12,
        "min": "b11340",
        "max": "b11351"
      },
      "E946": {
        "count": 12,
        "min": "b11352",
        "max": "b11363"
      },
      "E947": {
        "count": 12,
        "min": "b11364",
        "max": "b11375"
      },
      "E948": {
        "count": 12,
        "min": "b11376",
        "max": "b11387"
      },
      "E949": {
        "count": 12,
        "min": "b11388",
        "max": "b11399"
      },
      "E950": {
        "count": 12,
        "min": "b11400",
        "max": "b11411"
      },
      "E951": {
        "count": 12,
        "min": "b11412",
        "max": "b11423"
      },
      "E952": {
        "count": 12,
        "min": "b11424",
        "max": "b11435"
      },
      "E953": {
        "count": 12,
        "min": "b11436",
        "max": "b11447"
      },
      "E954": {
        "count": 12,
        "min": "b11448",
        "max": "b11459"
      },
      "E955": {
        "count": 12,
        "min": "b11460",
        "max": "b11471"
      },
      "E956": {
        "count": 12,
        "min": "b11472",
        "max": "b11483"
      },
      "E957": {
        "count": 12,
        "min": "b11484",
        "max": "b11495"
      },
      "E958": {
        "count": 12,
        "min": "b11496",
        "max": "b11507"
      },
      "E959": {
        "count": 12,
        "min": "b11508",
        "max": "b11519"
      },
      "E960": {
        "count": 12,
        "min": "b11520",
        "max": "b11531"
      },
      "E961": {
        "count": 12,
        "min": "b11532",
        "max": "b11543"
      },
      "E962": {
        "count": 12,
        "min": "b11544",
        "max": "b11555"
      },
      "E963": {
        "count": 12,
        "min": "b11556",
        "max": "b11567"
      },
      "E964": {
        "count": 12,
        "min": "b11568",
        "max": "b11579"
      },
      "E965": {
        "count": 12,
        "min": "b11580",
        "max": "b11591"
      },
      "E966": {
        "count": 12,
        "min": "b11592",
        "max": "b11603"
      },
      "E967": {
        "count": 12,
        "min": "b11604",
        "max": "b11615"
      },
      "E968": {
        "count": 12,
        "min": "b11616",
        "max": "b11627"
      },
      "E969": {
        "count": 12,
        "min": "b11628",
        "max": "b11639"
      },
      "E970": {
        "count": 12,
        "min": "b11640",
        "max": "b11651"
      },
      "E971": {
        "count": 12,
        "min": "b11652",
        "max": "b11663"
      },
      "E972": {
        "count": 12,
        "min": "b11664",
        "max": "b11675"
      },
      "E973": {
        "count": 12,
        "min": "b11676",
        "max": "b11687"
      },
      "E974": {
        "count": 12,
        "min": "b11688",
        "max": "b11699"
      },
      "E975": {
        "count": 12,
        "min": "b11700",
        "max": "b11711"
      },
      "E976": {
        "count": 12,
        "min": "b11712",
        "max": "b11723"
      },
      "E977": {
        "count": 12,
        "min": "b11724",
        "max": "b11735"
      },
      "E978": {
        "count": 12,
        "min": "b11736",
        "max": "b11747"
      },
      "E979": {
        "count": 12,
        "min": "b11748",
        "max": "b11759"
      },
      "E980": {
        "count": 12,
        "min": "b11760",
        "max": "b11771"
      },
      "E981": {
        "count": 12,
        "min": "b11772",
        "max": "b11783"
      },
      "E982": {
        "count": 12,
        "min": "b11784",
        "max": "b11795"
      },
      "E983": {
        "count": 12,
        "min": "b11796",
        "max": "b11807"
      },
      "E984": {
        "count": 12,
        "min": "b11808",
        "max": "b11819"
      },
      "E985": {
        "count": 12,
        "min": "b11820",
        "max": "b11831"
      },
      "E986": {
        "count": 12,
        "min": "b11832",
        "max": "b11843"
      },
      "E987": {
        "count": 12,
        "min": "b11844",
        "max": "b11855"
      },
      "E988": {
        "count": 12,
        "min": "b11856",
        "max": "b11867"
      },
      "E989": {
        "count": 12,
        "min": "b11868",
        "max": "b11879"
      },
      "E990": {
        "count": 12,
        "min": "b11880",
        "max": "b11891"
      },
      "E991": {
        "count": 12,
        "min": "b11892",
        "max": "b11903"
      },
      "E992": {
        "count": 12,
        "min": "b11904",
        "max": "b11915"
      },
      "E993": {
        "count": 12,
        "min": "b11916",
        "max": "b11927"
      },
      "E994": {
        "count": 12,
        "min": "b11928",
        "max": "b11939"
      },
      "E995": {
        "count": 12,
        "min": "b11940",
        "max": "b11951"
      },
      "E996": {
        "count": 12,
        "min": "b11952",
        "max": "b11963"
      },
      "E997": {
        "count": 12,
        "min": "b11964",
        "max": "b11975"
      },
      "E998": {
        "count": 12,
        "min": "b11976",
        "max": "b11987"
      },
      "E999": {
        "count": 12,
        "min": "b11988",
        "max": "b11999"
      },
      "E1000": {
        "count": 12,
        "min": "b12000",
        "max": "b12011"
      },
      "E1001": {
        "count": 12,
        "min": "b12012",
        "max": "b12023"
      },
      "E1002": {
        "count": 12,
        "min": "b12024",
        "max": "b12035"
      },
      "E1003": {
        "count": 12,
        "min": "b12036",
        "max": "b12047"
      },
      "E1004": {
        "count": 12,
        "min": "b12048",
        "max": "b12059"
      },
      "E1005": {
        "count": 12,
        "min": "b12060",
        "max": "b12071"
      },
      "E1006": {
        "count": 12,
        "min": "b12072",
        "max": "b12083"
      },
      "E1007": {
        "count": 12,
        "min": "b12084",
        "max": "b12095"
      },
      "E1008": {
        "count": 12,
        "min": "b12096",
        "max": "b12107"
      },
      "E1009": {
        "count": 12,
        "min": "b12108",
        "max": "b12119"
      },
      "E1010": {
        "count": 12,
        "min": "b12120",
        "max": "b12131"
      },
      "E1011": {
        "count": 12,
        "min": "b12132",
        "max": "b12143"
      },
      "E1012": {
        "count": 12,
        "min": "b12144",
        "max": "b12155"
      },
      "E1013": {
        "count": 12,
        "min": "b12156",
        "max": "b12167"
      },
      "E1014": {
        "count": 12,
        "min": "b12168",
        "max": "b12179"
      },
      "E1015": {
        "count": 12,
        "min": "b12180",
        "max": "b12191"
      },
      "E1016": {
        "count": 12,
        "min": "b12192",
        "max": "b12203"
      },
      "E1017": {
        "count": 12,
        "min": "b12204",
        "max": "b12215"
      },
      "E1018": {
        "count": 12,
        "min": "b12216",
        "max": "b12227"
      },
      "E1019": {
        "count": 12,
        "min": "b12228",
        "max": "b12239"
      },
      "E1020": {
        "count": 12,
        "min": "b12240",
        "max": "b12251"
      },
      "E1021": {
        "count": 12,
        "min": "b12252",
        "max": "b12263"
      },
      "E1022": {
        "count": 12,
        "min": "b12264",
        "max": "b12275"
      },
      "E1023": {
        "count": 12,
        "min": "b12276",
        "max": "b12287"
      },
      "E1024": {
        "count": 12,
        "min": "b12288",
        "max": "b12299"
      },
      "E1025": {
        "count": 12,
        "min": "b12300",
        "max": "b12311"
      },
      "E1026": {
        "count": 12,
        "min": "b12312",
        "max": "b12323"
      },
      "E1027": {
        "count": 12,
        "min": "b12324",
        "max": "b12335"
      },
      "E1028": {
        "count": 12,
        "min": "b12336",
        "max": "b12347"
      },
      "E1029": {
        "count": 12,
        "min": "b12348",
        "max": "b12359"
      },
      "E1030": {
        "count": 12,
        "min": "b12360",
        "max": "b12371"
      },
      "E1031": {
        "count": 12,
        "min": "b12372",
        "max": "b12383"
      },
      "E1032": {
        "count": 12,
        "min": "b12384",
        "max": "b12395"
      },
      "E1033": {
        "count": 12,
        "min": "b12396",
        "max": "b12407"
      },
      "E1034": {
        "count": 12,
        "min": "b12408",
        "max": "b12419"
      },
      "E1035": {
        "count": 12,
        "min": "b12420",
        "max": "b12431"
      },
      "E1036": {
        "count": 12,
        "min": "b12432",
        "max": "b12443"
      },
      "E1037": {
        "count": 12,
        "min": "b12444",
        "max": "b12455"
      },
      "E1038": {
        "count": 12,
        "min": "b12456",
        "max": "b12467"
      },
      "E1039": {
        "count": 12,
        "min": "b12468",
        "max": "b12479"
      },
      "E1040": {
        "count": 12,
        "min": "b12480",
        "max": "b12491"
      },
      "E1041": {
        "count": 12,
        "min": "b12492",
        "max": "b12503"
      },
      "E1042": {
        "count": 12,
        "min": "b12504",
        "max": "b12515"
      },
      "E1043": {
        "count": 12,
        "min": "b12516",
        "max": "b12527"
      },
      "E1044": {
        "count": 12,
        "min": "b12528",
        "max": "b12539"
      },
      "E1045": {
        "count": 12,
        "min": "b12540",
        "max": "b12551"
      },
      "E1046": {
        "count": 12,
        "min": "b12552",
        "max": "b12563"
      },
      "E1047": {
        "count": 12,
        "min": "b12564",
        "max": "b12575"
      },
      "E1048": {
        "count": 12,
        "min": "b12576",
        "max": "b12587"
      },
      "E1049": {
        "count": 12,
        "min": "b12588",
        "max": "b12599"
      },
      "E1050": {
        "count": 12,
        "min": "b12600",
        "max": "b12611"
      },
      "E1051": {
        "count": 12,
        "min": "b12612",
        "max": "b12623"
      },
      "E1052": {
        "count": 12,
        "min": "b12624",
        "max": "b12635"
      },
      "E1053": {
        "count": 12,
        "min": "b12636",
        "max": "b12647"
      },
      "E1054": {
        "count": 12,
        "min": "b12648",
        "max": "b12659"
      },
      "E1055": {
        "count": 12,
        "min": "b12660",
        "max": "b12671"
      },
      "E1056": {
        "count": 12,
        "min": "b12672",
        "max": "b12683"
      },
      "E1057": {
        "count": 12,
        "min": "b12684",
        "max": "b12695"
      },
      "E1058": {
        "count": 12,
        "min": "b12696",
        "max": "b12707"
      },
      "E1059": {
        "count": 12,
        "min": "b12708",
        "max": "b12719"
      },
      "E1060": {
        "count": 12,
        "min": "b12720",
        "max": "b12731"
      },
      "E1061": {
        "count": 12,
        "min": "b12732",
        "max": "b12743"
      },
      "E1062": {
        "count": 12,
        "min": "b12744",
        "max": "b12755"
      },
      "E1063": {
        "count": 12,
        "min": "b12756",
        "max": "b12767"
      },
      "E1064": {
        "count": 12,
        "min": "b12768",
        "max": "b12779"
      },
      "E1065": {
        "count": 12,
        "min": "b12780",
        "max": "b12791"
      },
      "E1066": {
        "count": 12,
        "min": "b12792",
        "max": "b12803"
      },
      "E1067": {
        "count": 12,
        "min": "b12804",
        "max": "b12815"
      },
      "E1068": {
        "count": 12,
        "min": "b12816",
        "max": "b12827"
      },
      "E1069": {
        "count": 12,
        "min": "b12828",
        "max": "b12839"
      },
      "E1070": {
        "count": 12,
        "min": "b12840",
        "max": "b12851"
      },
      "E1071": {
        "count": 12,
        "min": "b12852",
        "max": "b12863"
      },
      "E1072": {
        "count": 12,
        "min": "b12864",
        "max": "b12875"
      },
      "E1073": {
        "count": 12,
        "min": "b12876",
        "max": "b12887"
      },
      "E1074": {
        "count": 12,
        "min": "b12888",
        "max": "b12899"
      },
      "E1075": {
        "count": 12,
        "min": "b12900",
        "max": "b12911"
      },
      "E1076": {
        "count": 12,
        "min": "b12912",
        "max": "b12923"
      },
      "E1077": {
        "count": 12,
        "min": "b12924",
        "max": "b12935"
      },
      "E1078": {
        "count": 12,
        "min": "b12936",
        "max": "b12947"
      },
      "E1079": {
        "count": 12,
        "min": "b12948",
        "max": "b12959"
      },
      "E1080": {
        "count": 12,
        "min": "b12960",
        "max": "b12971"
      },
      "E1081": {
        "count": 12,
        "min": "b12972",
        "max": "b12983"
      },
      "E1082": {
        "count": 12,
        "min": "b12984",
        "max": "b12995"
      },
      "E1083": {
        "count": 12,
        "min": "b12996",
        "max": "b13007"
      },
      "E1084": {
        "count": 12,
        "min": "b13008",
        "max": "b13019"
      },
      "E1085": {
        "count": 12,
        "min": "b13020",
        "max": "b13031"
      },
      "E1086": {
        "count": 12,
        "min": "b13032",
        "max": "b13043"
      },
      "E1087": {
        "count": 12,
        "min": "b13044",
        "max": "b13055"
      },
      "E1088": {
        "count": 12,
        "min": "b13056",
        "max": "b13067"
      },
      "E1089": {
        "count": 12,
        "min": "b13068",
        "max": "b13079"
      },
      "E1090": {
        "count": 12,
        "min": "b13080",
        "max": "b13091"
      },
      "E1091": {
        "count": 12,
        "min": "b13092",
        "max": "b13103"
      },
      "E1092": {
        "count": 12,
        "min": "b13104",
        "max": "b13115"
      },
      "E1093": {
        "count": 12,
        "min": "b13116",
        "max": "b13127"
      },
      "E1094": {
        "count": 12,
        "min": "b13128",
        "max": "b13139"
      },
      "E1095": {
        "count": 12,
        "min": "b13140",
        "max": "b13151"
      },
      "E1096": {
        "count": 12,
        "min": "b13152",
        "max": "b13163"
      },
      "E1097": {
        "count": 12,
        "min": "b13164",
        "max": "b13175"
      },
      "E1098": {
        "count": 12,
        "min": "b13176",
        "max": "b13187"
      },
      "E1099": {
        "count": 12,
        "min": "b13188",
        "max": "b13199"
      },
      "E1100": {
        "count": 12,
        "min": "b13200",
        "max": "b13211"
      },
      "E1101": {
        "count": 12,
        "min": "b13212",
        "max": "b13223"
      },
      "E1102": {
        "count": 12,
        "min": "b13224",
        "max": "b13235"
      },
      "E1103": {
        "count": 12,
        "min": "b13236",
        "max": "b13247"
      },
      "E1104": {
        "count": 12,
        "min": "b13248",
        "max": "b13259"
      },
      "E1105": {
        "count": 12,
        "min": "b13260",
        "max": "b13271"
      },
      "E1106": {
        "count": 12,
        "min": "b13272",
        "max": "b13283"
      },
      "E1107": {
        "count": 12,
        "min": "b13284",
        "max": "b13295"
      },
      "E1108": {
        "count": 12,
        "min": "b13296",
        "max": "b13307"
      },
      "E1109": {
        "count": 12,
        "min": "b13308",
        "max": "b13319"
      },
      "E1110": {
        "count": 12,
        "min": "b13320",
        "max": "b13331"
      },
      "E1111": {
        "count": 12,
        "min": "b13332",
        "max": "b13343"
      },
      "E1112": {
        "count": 12,
        "min": "b13344",
        "max": "b13355"
      },
      "E1113": {
        "count": 12,
        "min": "b13356",
        "max": "b13367"
      },
      "E1114": {
        "count": 12,
        "min": "b13368",
        "max": "b13379"
      },
      "E1115": {
        "count": 12,
        "min": "b13380",
        "max": "b13391"
      },
      "E1116": {
        "count": 12,
        "min": "b13392",
        "max": "b13403"
      },
      "E1117": {
        "count": 12,
        "min": "b13404",
        "max": "b13415"
      },
      "E1118": {
        "count": 12,
        "min": "b13416",
        "max": "b13427"
      },
      "E1119": {
        "count": 12,
        "min": "b13428",
        "max": "b13439"
      },
      "E1120": {
        "count": 12,
        "min": "b13440",
        "max": "b13451"
      },
      "E1121": {
        "count": 12,
        "min": "b13452",
        "max": "b13463"
      },
      "E1122": {
        "count": 12,
        "min": "b13464",
        "max": "b13475"
      },
      "E1123": {
        "count": 12,
        "min": "b13476",
        "max": "b13487"
      },
      "E1124": {
        "count": 12,
        "min": "b13488",
        "max": "b13499"
      },
      "E1125": {
        "count": 12,
        "min": "b13500",
        "max": "b13511"
      },
      "E1126": {
        "count": 12,
        "min": "b13512",
        "max": "b13523"
      },
      "E1127": {
        "count": 12,
        "min": "b13524",
        "max": "b13535"
      },
      "E1128": {
        "count": 12,
        "min": "b13536",
        "max": "b13547"
      },
      "E1129": {
        "count": 12,
        "min": "b13548",
        "max": "b13559"
      },
      "E1130": {
        "count": 12,
        "min": "b13560",
        "max": "b13571"
      },
      "E1131": {
        "count": 12,
        "min": "b13572",
        "max": "b13583"
      },
      "E1132": {
        "count": 12,
        "min": "b13584",
        "max": "b13595"
      },
      "E1133": {
        "count": 12,
        "min": "b13596",
        "max": "b13607"
      },
      "E1134": {
        "count": 12,
        "min": "b13608",
        "max": "b13619"
      },
      "E1135": {
        "count": 12,
        "min": "b13620",
        "max": "b13631"
      },
      "E1136": {
        "count": 12,
        "min": "b13632",
        "max": "b13643"
      },
      "E1137": {
        "count": 12,
        "min": "b13644",
        "max": "b13655"
      },
      "E1138": {
        "count": 12,
        "min": "b13656",
        "max": "b13667"
      },
      "E1139": {
        "count": 12,
        "min": "b13668",
        "max": "b13679"
      },
      "E1140": {
        "count": 12,
        "min": "b13680",
        "max": "b13691"
      },
      "E1141": {
        "count": 12,
        "min": "b13692",
        "max": "b13703"
      },
      "E1142": {
        "count": 12,
        "min": "b13704",
        "max": "b13715"
      },
      "E1143": {
        "count": 12,
        "min": "b13716",
        "max": "b13727"
      },
      "E1144": {
        "count": 12,
        "min": "b13728",
        "max": "b13739"
      },
      "E1145": {
        "count": 12,
        "min": "b13740",
        "max": "b13751"
      },
      "E1146": {
        "count": 12,
        "min": "b13752",
        "max": "b13763"
      },
      "E1147": {
        "count": 12,
        "min": "b13764",
        "max": "b13775"
      },
      "E1148": {
        "count": 12,
        "min": "b13776",
        "max": "b13787"
      },
      "E1149": {
        "count": 12,
        "min": "b13788",
        "max": "b13799"
      },
      "E1150": {
        "count": 12,
        "min": "b13800",
        "max": "b13811"
      },
      "E1151": {
        "count": 12,
        "min": "b13812",
        "max": "b13823"
      },
      "E1152": {
        "count": 12,
        "min": "b13824",
        "max": "b13835"
      },
      "E1153": {
        "count": 12,
        "min": "b13836",
        "max": "b13847"
      },
      "E1154": {
        "count": 12,
        "min": "b13848",
        "max": "b13859"
      },
      "E1155": {
        "count": 12,
        "min": "b13860",
        "max": "b13871"
      },
      "E1156": {
        "count": 12,
        "min": "b13872",
        "max": "b13883"
      },
      "E1157": {
        "count": 12,
        "min": "b13884",
        "max": "b13895"
      },
      "E1158": {
        "count": 12,
        "min": "b13896",
        "max": "b13907"
      },
      "E1159": {
        "count": 12,
        "min": "b13908",
        "max": "b13919"
      },
      "E1160": {
        "count": 12,
        "min": "b13920",
        "max": "b13931"
      },
      "E1161": {
        "count": 12,
        "min": "b13932",
        "max": "b13943"
      },
      "E1162": {
        "count": 12,
        "min": "b13944",
        "max": "b13955"
      },
      "E1163": {
        "count": 12,
        "min": "b13956",
        "max": "b13967"
      },
      "E1164": {
        "count": 12,
        "min": "b13968",
        "max": "b13979"
      },
      "E1165": {
        "count": 12,
        "min": "b13980",
        "max": "b13991"
      },
      "E1166": {
        "count": 12,
        "min": "b13992",
        "max": "b14003"
      },
      "E1167": {
        "count": 12,
        "min": "b14004",
        "max": "b14015"
      },
      "E1168": {
        "count": 12,
        "min": "b14016",
        "max": "b14027"
      },
      "E1169": {
        "count": 12,
        "min": "b14028",
        "max": "b14039"
      },
      "E1170": {
        "count": 12,
        "min": "b14040",
        "max": "b14051"
      },
      "E1171": {
        "count": 12,
        "min": "b14052",
        "max": "b14063"
      },
      "E1172": {
        "count": 12,
        "min": "b14064",
        "max": "b14075"
      },
      "E1173": {
        "count": 12,
        "min": "b14076",
        "max": "b14087"
      },
      "E1174": {
        "count": 12,
        "min": "b14088",
        "max": "b14099"
      },
      "E1175": {
        "count": 12,
        "min": "b14100",
        "max": "b14111"
      },
      "E1176": {
        "count": 12,
        "min": "b14112",
        "max": "b14123"
      },
      "E1177": {
        "count": 12,
        "min": "b14124",
        "max": "b14135"
      },
      "E1178": {
        "count": 12,
        "min": "b14136",
        "max": "b14147"
      },
      "E1179": {
        "count": 12,
        "min": "b14148",
        "max": "b14159"
      },
      "E1180": {
        "count": 12,
        "min": "b14160",
        "max": "b14171"
      },
      "E1181": {
        "count": 12,
        "min": "b14172",
        "max": "b14183"
      },
      "E1182": {
        "count": 12,
        "min": "b14184",
        "max": "b14195"
      },
      "E1183": {
        "count": 12,
        "min": "b14196",
        "max": "b14207"
      },
      "E1184": {
        "count": 12,
        "min": "b14208",
        "max": "b14219"
      },
      "E1185": {
        "count": 12,
        "min": "b14220",
        "max": "b14231"
      },
      "E1186": {
        "count": 12,
        "min": "b14232",
        "max": "b14243"
      },
      "E1187": {
        "count": 12,
        "min": "b14244",
        "max": "b14255"
      },
      "E1188": {
        "count": 12,
        "min": "b14256",
        "max": "b14267"
      },
      "E1189": {
        "count": 12,
        "min": "b14268",
        "max": "b14279"
      },
      "E1190": {
        "count": 12,
        "min": "b14280",
        "max": "b14291"
      },
      "E1191": {
        "count": 12,
        "min": "b14292",
        "max": "b14303"
      },
      "E1192": {
        "count": 12,
        "min": "b14304",
        "max": "b14315"
      },
      "E1193": {
        "count": 12,
        "min": "b14316",
        "max": "b14327"
      },
      "E1194": {
        "count": 12,
        "min": "b14328",
        "max": "b14339"
      },
      "E1195": {
        "count": 12,
        "min": "b14340",
        "max": "b14351"
      },
      "E1196": {
        "count": 12,
        "min": "b14352",
        "max": "b14363"
      },
      "E1197": {
        "count": 12,
        "min": "b14364",
        "max": "b14375"
      },
      "E1198": {
        "count": 12,
        "min": "b14376",
        "max": "b14387"
      },
      "E1199": {
        "count": 12,
        "min": "b14388",
        "max": "b14399"
      },
      "E1200": {
        "count": 12,
        "min": "b14400",
        "max": "b14411"
      },
      "E1201": {
        "count": 12,
        "min": "b14412",
        "max": "b14423"
      },
      "E1202": {
        "count": 12,
        "min": "b14424",
        "max": "b14435"
      },
      "E1203": {
        "count": 12,
        "min": "b14436",
        "max": "b14447"
      },
      "E1204": {
        "count": 12,
        "min": "b14448",
        "max": "b14459"
      },
      "E1205": {
        "count": 12,
        "min": "b14460",
        "max": "b14471"
      },
      "E1206": {
        "count": 12,
        "min": "b14472",
        "max": "b14483"
      },
      "E1207": {
        "count": 12,
        "min": "b14484",
        "max": "b14495"
      },
      "E1208": {
        "count": 12,
        "min": "b14496",
        "max": "b14507"
      },
      "E1209": {
        "count": 12,
        "min": "b14508",
        "max": "b14519"
      },
      "E1210": {
        "count": 12,
        "min": "b14520",
        "max": "b14531"
      },
      "E1211": {
        "count": 12,
        "min": "b14532",
        "max": "b14543"
      },
      "E1212": {
        "count": 12,
        "min": "b14544",
        "max": "b14555"
      },
      "E1213": {
        "count": 12,
        "min": "b14556",
        "max": "b14567"
      },
      "E1214": {
        "count": 12,
        "min": "b14568",
        "max": "b14579"
      },
      "E1215": {
        "count": 12,
        "min": "b14580",
        "max": "b14591"
      },
      "E1216": {
        "count": 12,
        "min": "b14592",
        "max": "b14603"
      },
      "E1217": {
        "count": 12,
        "min": "b14604",
        "max": "b14615"
      },
      "E1218": {
        "count": 12,
        "min": "b14616",
        "max": "b14627"
      },
      "E1219": {
        "count": 12,
        "min": "b14628",
        "max": "b14639"
      },
      "E1220": {
        "count": 12,
        "min": "b14640",
        "max": "b14651"
      },
      "E1221": {
        "count": 12,
        "min": "b14652",
        "max": "b14663"
      },
      "E1222": {
        "count": 12,
        "min": "b14664",
        "max": "b14675"
      },
      "E1223": {
        "count": 12,
        "min": "b14676",
        "max": "b14687"
      },
      "E1224": {
        "count": 12,
        "min": "b14688",
        "max": "b14699"
      },
      "E1225": {
        "count": 12,
        "min": "b14700",
        "max": "b14711"
      },
      "E1226": {
        "count": 12,
        "min": "b14712",
        "max": "b14723"
      },
      "E1227": {
        "count": 12,
        "min": "b14724",
        "max": "b14735"
      },
      "E1228": {
        "count": 12,
        "min": "b14736",
        "max": "b14747"
      },
      "E1229": {
        "count": 12,
        "min": "b14748",
        "max": "b14759"
      },
      "E1230": {
        "count": 12,
        "min": "b14760",
        "max": "b14771"
      },
      "E1231": {
        "count": 12,
        "min": "b14772",
        "max": "b14783"
      },
      "E1232": {
        "count": 12,
        "min": "b14784",
        "max": "b14795"
      },
      "E1233": {
        "count": 12,
        "min": "b14796",
        "max": "b14807"
      },
      "E1234": {
        "count": 12,
        "min": "b14808",
        "max": "b14819"
      },
      "E1235": {
        "count": 12,
        "min": "b14820",
        "max": "b14831"
      },
      "E1236": {
        "count": 12,
        "min": "b14832",
        "max": "b14843"
      },
      "E1237": {
        "count": 12,
        "min": "b14844",
        "max": "b14855"
      },
      "E1238": {
        "count": 12,
        "min": "b14856",
        "max": "b14867"
      },
      "E1239": {
        "count": 12,
        "min": "b14868",
        "max": "b14879"
      },
      "E1240": {
        "count": 12,
        "min": "b14880",
        "max": "b14891"
      },
      "E1241": {
        "count": 12,
        "min": "b14892",
        "max": "b14903"
      },
      "E1242": {
        "count": 12,
        "min": "b14904",
        "max": "b14915"
      },
      "E1243": {
        "count": 12,
        "min": "b14916",
        "max": "b14927"
      },
      "E1244": {
        "count": 12,
        "min": "b14928",
        "max": "b14939"
      },
      "E1245": {
        "count": 12,
        "min": "b14940",
        "max": "b14951"
      },
      "E1246": {
        "count": 12,
        "min": "b14952",
        "max": "b14963"
      },
      "E1247": {
        "count": 12,
        "min": "b14964",
        "max": "b14975"
      },
      "E1248": {
        "count": 12,
        "min": "b14976",
        "max": "b14987"
      },
      "E1249": {
        "count": 12,
        "min": "b14988",
        "max": "b14999"
      },
      "E1250": {
        "count": 12,
        "min": "b15000",
        "max": "b15011"
      },
      "E1251": {
        "count": 12,
        "min": "b15012",
        "max": "b15023"
      },
      "E1252": {
        "count": 12,
        "min": "b15024",
        "max": "b15035"
      },
      "E1253": {
        "count": 12,
        "min": "b15036",
        "max": "b15047"
      },
      "E1254": {
        "count": 12,
        "min": "b15048",
        "max": "b15059"
      },
      "E1255": {
        "count": 12,
        "min": "b15060",
        "max": "b15071"
      },
      "E1256": {
        "count": 12,
        "min": "b15072",
        "max": "b15083"
      },
      "E1257": {
        "count": 12,
        "min": "b15084",
        "max": "b15095"
      },
      "E1258": {
        "count": 12,
        "min": "b15096",
        "max": "b15107"
      },
      "E1259": {
        "count": 12,
        "min": "b15108",
        "max": "b15119"
      },
      "E1260": {
        "count": 12,
        "min": "b15120",
        "max": "b15131"
      },
      "E1261": {
        "count": 12,
        "min": "b15132",
        "max": "b15143"
      },
      "E1262": {
        "count": 12,
        "min": "b15144",
        "max": "b15155"
      },
      "E1263": {
        "count": 12,
        "min": "b15156",
        "max": "b15167"
      },
      "E1264": {
        "count": 12,
        "min": "b15168",
        "max": "b15179"
      },
      "E1265": {
        "count": 12,
        "min": "b15180",
        "max": "b15191"
      },
      "E1266": {
        "count": 12,
        "min": "b15192",
        "max": "b15203"
      },
      "E1267": {
        "count": 12,
        "min": "b15204",
        "max": "b15215"
      },
      "E1268": {
        "count": 12,
        "min": "b15216",
        "max": "b15227"
      },
      "E1269": {
        "count": 12,
        "min": "b15228",
        "max": "b15239"
      },
      "E1270": {
        "count": 12,
        "min": "b15240",
        "max": "b15251"
      },
      "E1271": {
        "count": 12,
        "min": "b15252",
        "max": "b15263"
      },
      "E1272": {
        "count": 12,
        "min": "b15264",
        "max": "b15275"
      },
      "E1273": {
        "count": 12,
        "min": "b15276",
        "max": "b15287"
      },
      "E1274": {
        "count": 12,
        "min": "b15288",
        "max": "b15299"
      },
      "E1275": {
        "count": 12,
        "min": "b15300",
        "max": "b15311"
      },
      "E1276": {
        "count": 12,
        "min": "b15312",
        "max": "b15323"
      },
      "E1277": {
        "count": 12,
        "min": "b15324",
        "max": "b15335"
      },
      "E1278": {
        "count": 12,
        "min": "b15336",
        "max": "b15347"
      },
      "E1279": {
        "count": 12,
        "min": "b15348",
        "max": "b15359"
      },
      "E1280": {
        "count": 12,
        "min": "b15360",
        "max": "b15371"
      },
      "E1281": {
        "count": 12,
        "min": "b15372",
        "max": "b15383"
      },
      "E1282": {
        "count": 12,
        "min": "b15384",
        "max": "b15395"
      },
      "E1283": {
        "count": 12,
        "min": "b15396",
        "max": "b15407"
      },
      "E1284": {
        "count": 12,
        "min": "b15408",
        "max": "b15419"
      },
      "E1285": {
        "count": 12,
        "min": "b15420",
        "max": "b15431"
      },
      "E1286": {
        "count": 12,
        "min": "b15432",
        "max": "b15443"
      },
      "E1287": {
        "count": 12,
        "min": "b15444",
        "max": "b15455"
      },
      "E1288": {
        "count": 12,
        "min": "b15456",
        "max": "b15467"
      },
      "E1289": {
        "count": 12,
        "min": "b15468",
        "max": "b15479"
      },
      "E1290": {
        "count": 12,
        "min": "b15480",
        "max": "b15491"
      },
      "E1291": {
        "count": 12,
        "min": "b15492",
        "max": "b15503"
      },
      "E1292": {
        "count": 12,
        "min": "b15504",
        "max": "b15515"
      },
      "E1293": {
        "count": 12,
        "min": "b15516",
        "max": "b15527"
      },
      "E1294": {
        "count": 12,
        "min": "b15528",
        "max": "b15539"
      },
      "E1295": {
        "count": 12,
        "min": "b15540",
        "max": "b15551"
      },
      "E1296": {
        "count": 12,
        "min": "b15552",
        "max": "b15563"
      },
      "E1297": {
        "count": 12,
        "min": "b15564",
        "max": "b15575"
      },
      "E1298": {
        "count": 12,
        "min": "b15576",
        "max": "b15587"
      },
      "E1299": {
        "count": 12,
        "min": "b15588",
        "max": "b15599"
      },
      "E1300": {
        "count": 12,
        "min": "b15600",
        "max": "b15611"
      },
      "E1301": {
        "count": 12,
        "min": "b15612",
        "max": "b15623"
      },
      "E1302": {
        "count": 12,
        "min": "b15624",
        "max": "b15635"
      },
      "E1303": {
        "count": 12,
        "min": "b15636",
        "max": "b15647"
      },
      "E1304": {
        "count": 12,
        "min": "b15648",
        "max": "b15659"
      },
      "E1305": {
        "count": 12,
        "min": "b15660",
        "max": "b15671"
      },
      "E1306": {
        "count": 12,
        "min": "b15672",
        "max": "b15683"
      },
      "E1307": {
        "count": 12,
        "min": "b15684",
        "max": "b15695"
      },
      "E1308": {
        "count": 12,
        "min": "b15696",
        "max": "b15707"
      },
      "E1309": {
        "count": 12,
        "min": "b15708",
        "max": "b15719"
      },
      "E1310": {
        "count": 12,
        "min": "b15720",
        "max": "b15731"
      },
      "E1311": {
        "count": 12,
        "min": "b15732",
        "max": "b15743"
      },
      "E1312": {
        "count": 12,
        "min": "b15744",
        "max": "b15755"
      },
      "E1313": {
        "count": 12,
        "min": "b15756",
        "max": "b15767"
      },
      "E1314": {
        "count": 12,
        "min": "b15768",
        "max": "b15779"
      },
      "E1315": {
        "count": 12,
        "min": "b15780",
        "max": "b15791"
      },
      "E1316": {
        "count": 12,
        "min": "b15792",
        "max": "b15803"
      },
      "E1317": {
        "count": 12,
        "min": "b15804",
        "max": "b15815"
      },
      "E1318": {
        "count": 12,
        "min": "b15816",
        "max": "b15827"
      },
      "E1319": {
        "count": 12,
        "min": "b15828",
        "max": "b15839"
      },
      "E1320": {
        "count": 12,
        "min": "b15840",
        "max": "b15851"
      },
      "E1321": {
        "count": 12,
        "min": "b15852",
        "max": "b15863"
      },
      "E1322": {
        "count": 12,
        "min": "b15864",
        "max": "b15875"
      },
      "E1323": {
        "count": 12,
        "min": "b15876",
        "max": "b15887"
      },
      "E1324": {
        "count": 12,
        "min": "b15888",
        "max": "b15899"
      },
      "E1325": {
        "count": 12,
        "min": "b15900",
        "max": "b15911"
      },
      "E1326": {
        "count": 12,
        "min": "b15912",
        "max": "b15923"
      },
      "E1327": {
        "count": 12,
        "min": "b15924",
        "max": "b15935"
      },
      "E1328": {
        "count": 12,
        "min": "b15936",
        "max": "b15947"
      },
      "E1329": {
        "count": 12,
        "min": "b15948",
        "max": "b15959"
      },
      "E1330": {
        "count": 12,
        "min": "b15960",
        "max": "b15971"
      },
      "E1331": {
        "count": 12,
        "min": "b15972",
        "max": "b15983"
      },
      "E1332": {
        "count": 12,
        "min": "b15984",
        "max": "b15995"
      },
      "E1333": {
        "count": 12,
        "min": "b15996",
        "max": "b16007"
      },
      "E1334": {
        "count": 12,
        "min": "b16008",
        "max": "b16019"
      },
      "E1335": {
        "count": 12,
        "min": "b16020",
        "max": "b16031"
      },
      "E1336": {
        "count": 12,
        "min": "b16032",
        "max": "b16043"
      },
      "E1337": {
        "count": 12,
        "min": "b16044",
        "max": "b16055"
      },
      "E1338": {
        "count": 12,
        "min": "b16056",
        "max": "b16067"
      },
      "E1339": {
        "count": 12,
        "min": "b16068",
        "max": "b16079"
      },
      "E1340": {
        "count": 12,
        "min": "b16080",
        "max": "b16091"
      },
      "E1341": {
        "count": 12,
        "min": "b16092",
        "max": "b16103"
      },
      "E1342": {
        "count": 12,
        "min": "b16104",
        "max": "b16115"
      },
      "E1343": {
        "count": 12,
        "min": "b16116",
        "max": "b16127"
      },
      "E1344": {
        "count": 12,
        "min": "b16128",
        "max": "b16139"
      },
      "E1345": {
        "count": 12,
        "min": "b16140",
        "max": "b16151"
      },
      "E1346": {
        "count": 12,
        "min": "b16152",
        "max": "b16163"
      },
      "E1347": {
        "count": 12,
        "min": "b16164",
        "max": "b16175"
      },
      "E1348": {
        "count": 12,
        "min": "b16176",
        "max": "b16187"
      },
      "E1349": {
        "count": 12,
        "min": "b16188",
        "max": "b16199"
      },
      "E1350": {
        "count": 12,
        "min": "b16200",
        "max": "b16211"
      },
      "E1351": {
        "count": 12,
        "min": "b16212",
        "max": "b16223"
      },
      "E1352": {
        "count": 12,
        "min": "b16224",
        "max": "b16235"
      },
      "E1353": {
        "count": 12,
        "min": "b16236",
        "max": "b16247"
      },
      "E1354": {
        "count": 12,
        "min": "b16248",
        "max": "b16259"
      },
      "E1355": {
        "count": 12,
        "min": "b16260",
        "max": "b16271"
      },
      "E1356": {
        "count": 12,
        "min": "b16272",
        "max": "b16283"
      },
      "E1357": {
        "count": 12,
        "min": "b16284",
        "max": "b16295"
      },
      "E1358": {
        "count": 12,
        "min": "b16296",
        "max": "b16307"
      },
      "E1359": {
        "count": 12,
        "min": "b16308",
        "max": "b16319"
      },
      "E1360": {
        "count": 12,
        "min": "b16320",
        "max": "b16331"
      },
      "E1361": {
        "count": 12,
        "min": "b16332",
        "max": "b16343"
      },
      "E1362": {
        "count": 12,
        "min": "b16344",
        "max": "b16355"
      },
      "E1363": {
        "count": 12,
        "min": "b16356",
        "max": "b16367"
      },
      "E1364": {
        "count": 12,
        "min": "b16368",
        "max": "b16379"
      },
      "E1365": {
        "count": 12,
        "min": "b16380",
        "max": "b16391"
      },
      "E1366": {
        "count": 12,
        "min": "b16392",
        "max": "b16403"
      },
      "E1367": {
        "count": 12,
        "min": "b16404",
        "max": "b16415"
      },
      "E1368": {
        "count": 12,
        "min": "b16416",
        "max": "b16427"
      },
      "E1369": {
        "count": 12,
        "min": "b16428",
        "max": "b16439"
      },
      "E1370": {
        "count": 12,
        "min": "b16440",
        "max": "b16451"
      },
      "E1371": {
        "count": 12,
        "min": "b16452",
        "max": "b16463"
      },
      "E1372": {
        "count": 12,
        "min": "b16464",
        "max": "b16475"
      },
      "E1373": {
        "count": 12,
        "min": "b16476",
        "max": "b16487"
      },
      "E1374": {
        "count": 12,
        "min": "b16488",
        "max": "b16499"
      },
      "E1375": {
        "count": 12,
        "min": "b16500",
        "max": "b16511"
      },
      "E1376": {
        "count": 12,
        "min": "b16512",
        "max": "b16523"
      },
      "E1377": {
        "count": 12,
        "min": "b16524",
        "max": "b16535"
      },
      "E1378": {
        "count": 12,
        "min": "b16536",
        "max": "b16547"
      },
      "E1379": {
        "count": 12,
        "min": "b16548",
        "max": "b16559"
      },
      "E1380": {
        "count": 12,
        "min": "b16560",
        "max": "b16571"
      },
      "E1381": {
        "count": 12,
        "min": "b16572",
        "max": "b16583"
      },
      "E1382": {
        "count": 12,
        "min": "b16584",
        "max": "b16595"
      },
      "E1383": {
        "count": 12,
        "min": "b16596",
        "max": "b16607"
      },
      "E1384": {
        "count": 12,
        "min": "b16608",
        "max": "b16619"
      },
      "E1385": {
        "count": 12,
        "min": "b16620",
        "max": "b16631"
      },
      "E1386": {
        "count": 12,
        "min": "b16632",
        "max": "b16643"
      },
      "E1387": {
        "count": 12,
        "min": "b16644",
        "max": "b16655"
      },
      "E1388": {
        "count": 12,
        "min": "b16656",
        "max": "b16667"
      },
      "E1389": {
        "count": 12,
        "min": "b16668",
        "max": "b16679"
      },
      "E1390": {
        "count": 12,
        "min": "b16680",
        "max": "b16691"
      },
      "E1391": {
        "count": 12,
        "min": "b16692",
        "max": "b16703"
      },
      "E1392": {
        "count": 12,
        "min": "b16704",
        "max": "b16715"
      },
      "E1393": {
        "count": 12,
        "min": "b16716",
        "max": "b16727"
      },
      "E1394": {
        "count": 12,
        "min": "b16728",
        "max": "b16739"
      },
      "E1395": {
        "count": 12,
        "min": "b16740",
        "max": "b16751"
      },
      "E1396": {
        "count": 12,
        "min": "b16752",
        "max": "b16763"
      },
      "E1397": {
        "count": 12,
        "min": "b16764",
        "max": "b16775"
      },
      "E1398": {
        "count": 12,
        "min": "b16776",
        "max": "b16787"
      },
      "E1399": {
        "count": 12,
        "min": "b16788",
        "max": "b16799"
      },
      "E1400": {
        "count": 12,
        "min": "b16800",
        "max": "b16811"
      },
      "E1401": {
        "count": 12,
        "min": "b16812",
        "max": "b16823"
      },
      "E1402": {
        "count": 12,
        "min": "b16824",
        "max": "b16835"
      },
      "E1403": {
        "count": 12,
        "min": "b16836",
        "max": "b16847"
      },
      "E1404": {
        "count": 12,
        "min": "b16848",
        "max": "b16859"
      },
      "E1405": {
        "count": 12,
        "min": "b16860",
        "max": "b16871"
      },
      "E1406": {
        "count": 12,
        "min": "b16872",
        "max": "b16883"
      },
      "E1407": {
        "count": 12,
        "min": "b16884",
        "max": "b16895"
      },
      "E1408": {
        "count": 12,
        "min": "b16896",
        "max": "b16907"
      },
      "E1409": {
        "count": 12,
        "min": "b16908",
        "max": "b16919"
      },
      "E1410": {
        "count": 12,
        "min": "b16920",
        "max": "b16931"
      },
      "E1411": {
        "count": 12,
        "min": "b16932",
        "max": "b16943"
      },
      "E1412": {
        "count": 12,
        "min": "b16944",
        "max": "b16955"
      },
      "E1413": {
        "count": 12,
        "min": "b16956",
        "max": "b16967"
      },
      "E1414": {
        "count": 12,
        "min": "b16968",
        "max": "b16979"
      },
      "E1415": {
        "count": 12,
        "min": "b16980",
        "max": "b16991"
      },
      "E1416": {
        "count": 12,
        "min": "b16992",
        "max": "b17003"
      },
      "E1417": {
        "count": 12,
        "min": "b17004",
        "max": "b17015"
      },
      "E1418": {
        "count": 12,
        "min": "b17016",
        "max": "b17027"
      },
      "E1419": {
        "count": 12,
        "min": "b17028",
        "max": "b17039"
      },
      "E1420": {
        "count": 12,
        "min": "b17040",
        "max": "b17051"
      },
      "E1421": {
        "count": 12,
        "min": "b17052",
        "max": "b17063"
      },
      "E1422": {
        "count": 12,
        "min": "b17064",
        "max": "b17075"
      },
      "E1423": {
        "count": 12,
        "min": "b17076",
        "max": "b17087"
      },
      "E1424": {
        "count": 12,
        "min": "b17088",
        "max": "b17099"
      },
      "E1425": {
        "count": 12,
        "min": "b17100",
        "max": "b17111"
      },
      "E1426": {
        "count": 12,
        "min": "b17112",
        "max": "b17123"
      },
      "E1427": {
        "count": 12,
        "min": "b17124",
        "max": "b17135"
      },
      "E1428": {
        "count": 12,
        "min": "b17136",
        "max": "b17147"
      },
      "E1429": {
        "count": 12,
        "min": "b17148",
        "max": "b17159"
      },
      "E1430": {
        "count": 12,
        "min": "b17160",
        "max": "b17171"
      },
      "E1431": {
        "count": 12,
        "min": "b17172",
        "max": "b17183"
      },
      "E1432": {
        "count": 12,
        "min": "b17184",
        "max": "b17195"
      },
      "E1433": {
        "count": 12,
        "min": "b17196",
        "max": "b17207"
      },
      "E1434": {
        "count": 12,
        "min": "b17208",
        "max": "b17219"
      },
      "E1435": {
        "count": 12,
        "min": "b17220",
        "max": "b17231"
      },
      "E1436": {
        "count": 12,
        "min": "b17232",
        "max": "b17243"
      },
      "E1437": {
        "count": 12,
        "min": "b17244",
        "max": "b17255"
      },
      "E1438": {
        "count": 12,
        "min": "b17256",
        "max": "b17267"
      },
      "E1439": {
        "count": 12,
        "min": "b17268",
        "max": "b17279"
      },
      "E1440": {
        "count": 12,
        "min": "b17280",
        "max": "b17291"
      },
      "E1441": {
        "count": 12,
        "min": "b17292",
        "max": "b17303"
      },
      "E1442": {
        "count": 12,
        "min": "b17304",
        "max": "b17315"
      },
      "E1443": {
        "count": 12,
        "min": "b17316",
        "max": "b17327"
      },
      "E1444": {
        "count": 12,
        "min": "b17328",
        "max": "b17339"
      },
      "E1445": {
        "count": 12,
        "min": "b17340",
        "max": "b17351"
      },
      "E1446": {
        "count": 12,
        "min": "b17352",
        "max": "b17363"
      },
      "E1447": {
        "count": 12,
        "min": "b17364",
        "max": "b17375"
      },
      "E1448": {
        "count": 12,
        "min": "b17376",
        "max": "b17387"
      },
      "E1449": {
        "count": 12,
        "min": "b17388",
        "max": "b17399"
      },
      "E1450": {
        "count": 12,
        "min": "b17400",
        "max": "b17411"
      },
      "E1451": {
        "count": 12,
        "min": "b17412",
        "max": "b17423"
      },
      "E1452": {
        "count": 12,
        "min": "b17424",
        "max": "b17435"
      },
      "E1453": {
        "count": 12,
        "min": "b17436",
        "max": "b17447"
      },
      "E1454": {
        "count": 12,
        "min": "b17448",
        "max": "b17459"
      },
      "E1455": {
        "count": 12,
        "min": "b17460",
        "max": "b17471"
      },
      "E1456": {
        "count": 12,
        "min": "b17472",
        "max": "b17483"
      },
      "E1457": {
        "count": 12,
        "min": "b17484",
        "max": "b17495"
      },
      "E1458": {
        "count": 12,
        "min": "b17496",
        "max": "b17507"
      },
      "E1459": {
        "count": 12,
        "min": "b17508",
        "max": "b17519"
      },
      "E1460": {
        "count": 12,
        "min": "b17520",
        "max": "b17531"
      },
      "E1461": {
        "count": 12,
        "min": "b17532",
        "max": "b17543"
      },
      "E1462": {
        "count": 12,
        "min": "b17544",
        "max": "b17555"
      },
      "E1463": {
        "count": 12,
        "min": "b17556",
        "max": "b17567"
      },
      "E1464": {
        "count": 12,
        "min": "b17568",
        "max": "b17579"
      },
      "E1465": {
        "count": 12,
        "min": "b17580",
        "max": "b17591"
      },
      "E1466": {
        "count": 12,
        "min": "b17592",
        "max": "b17603"
      },
      "E1467": {
        "count": 12,
        "min": "b17604",
        "max": "b17615"
      },
      "E1468": {
        "count": 12,
        "min": "b17616",
        "max": "b17627"
      },
      "E1469": {
        "count": 12,
        "min": "b17628",
        "max": "b17639"
      },
      "E1470": {
        "count": 12,
        "min": "b17640",
        "max": "b17651"
      },
      "E1471": {
        "count": 12,
        "min": "b17652",
        "max": "b17663"
      },
      "E1472": {
        "count": 12,
        "min": "b17664",
        "max": "b17675"
      },
      "E1473": {
        "count": 12,
        "min": "b17676",
        "max": "b17687"
      },
      "E1474": {
        "count": 12,
        "min": "b17688",
        "max": "b17699"
      },
      "E1475": {
        "count": 12,
        "min": "b17700",
        "max": "b17711"
      },
      "E1476": {
        "count": 12,
        "min": "b17712",
        "max": "b17723"
      },
      "E1477": {
        "count": 12,
        "min": "b17724",
        "max": "b17735"
      },
      "E1478": {
        "count": 12,
        "min": "b17736",
        "max": "b17747"
      },
      "E1479": {
        "count": 12,
        "min": "b17748",
        "max": "b17759"
      },
      "E1480": {
        "count": 12,
        "min": "b17760",
        "max": "b17771"
      },
      "E1481": {
        "count": 12,
        "min": "b17772",
        "max": "b17783"
      },
      "E1482": {
        "count": 12,
        "min": "b17784",
        "max": "b17795"
      },
      "E1483": {
        "count": 12,
        "min": "b17796",
        "max": "b17807"
      },
      "E1484": {
        "count": 12,
        "min": "b17808",
        "max": "b17819"
      },
      "E1485": {
        "count": 12,
        "min": "b17820",
        "max": "b17831"
      },
      "E1486": {
        "count": 12,
        "min": "b17832",
        "max": "b17843"
      },
      "E1487": {
        "count": 12,
        "min": "b17844",
        "max": "b17855"
      },
      "E1488": {
        "count": 12,
        "min": "b17856",
        "max": "b17867"
      },
      "E1489": {
        "count": 12,
        "min": "b17868",
        "max": "b17879"
      },
      "E1490": {
        "count": 12,
        "min": "b17880",
        "max": "b17891"
      },
      "E1491": {
        "count": 12,
        "min": "b17892",
        "max": "b17903"
      },
      "E1492": {
        "count": 12,
        "min": "b17904",
        "max": "b17915"
      },
      "E1493": {
        "count": 12,
        "min": "b17916",
        "max": "b17927"
      },
      "E1494": {
        "count": 12,
        "min": "b17928",
        "max": "b17939"
      },
      "E1495": {
        "count": 12,
        "min": "b17940",
        "max": "b17951"
      },
      "E1496": {
        "count": 12,
        "min": "b17952",
        "max": "b17963"
      },
      "E1497": {
        "count": 12,
        "min": "b17964",
        "max": "b17975"
      },
      "E1498": {
        "count": 12,
        "min": "b17976",
        "max": "b17987"
      },
      "E1499": {
        "count": 12,
        "min": "b17988",
        "max": "b17999"
      },
      "E1500": {
        "count": 12,
        "min": "b18000",
        "max": "b18011"
      },
      "E1501": {
        "count": 12,
        "min": "b18012",
        "max": "b18023"
      },
      "E1502": {
        "count": 12,
        "min": "b18024",
        "max": "b18035"
      },
      "E1503": {
        "count": 12,
        "min": "b18036",
        "max": "b18047"
      },
      "E1504": {
        "count": 12,
        "min": "b18048",
        "max": "b18059"
      },
      "E1505": {
        "count": 12,
        "min": "b18060",
        "max": "b18071"
      },
      "E1506": {
        "count": 12,
        "min": "b18072",
        "max": "b18083"
      },
      "E1507": {
        "count": 12,
        "min": "b18084",
        "max": "b18095"
      },
      "E1508": {
        "count": 12,
        "min": "b18096",
        "max": "b18107"
      },
      "E1509": {
        "count": 12,
        "min": "b18108",
        "max": "b18119"
      },
      "E1510": {
        "count": 12,
        "min": "b18120",
        "max": "b18131"
      },
      "E1511": {
        "count": 12,
        "min": "b18132",
        "max": "b18143"
      },
      "E1512": {
        "count": 12,
        "min": "b18144",
        "max": "b18155"
      },
      "E1513": {
        "count": 12,
        "min": "b18156",
        "max": "b18167"
      },
      "E1514": {
        "count": 12,
        "min": "b18168",
        "max": "b18179"
      },
      "E1515": {
        "count": 12,
        "min": "b18180",
        "max": "b18191"
      },
      "E1516": {
        "count": 12,
        "min": "b18192",
        "max": "b18203"
      },
      "E1517": {
        "count": 12,
        "min": "b18204",
        "max": "b18215"
      },
      "E1518": {
        "count": 12,
        "min": "b18216",
        "max": "b18227"
      },
      "E1519": {
        "count": 12,
        "min": "b18228",
        "max": "b18239"
      },
      "E1520": {
        "count": 12,
        "min": "b18240",
        "max": "b18251"
      },
      "E1521": {
        "count": 12,
        "min": "b18252",
        "max": "b18263"
      },
      "E1522": {
        "count": 12,
        "min": "b18264",
        "max": "b18275"
      },
      "E1523": {
        "count": 12,
        "min": "b18276",
        "max": "b18287"
      },
      "E1524": {
        "count": 12,
        "min": "b18288",
        "max": "b18299"
      },
      "E1525": {
        "count": 12,
        "min": "b18300",
        "max": "b18311"
      },
      "E1526": {
        "count": 12,
        "min": "b18312",
        "max": "b18323"
      },
      "E1527": {
        "count": 12,
        "min": "b18324",
        "max": "b18335"
      },
      "E1528": {
        "count": 12,
        "min": "b18336",
        "max": "b18347"
      },
      "E1529": {
        "count": 12,
        "min": "b18348",
        "max": "b18359"
      },
      "E1530": {
        "count": 12,
        "min": "b18360",
        "max": "b18371"
      },
      "E1531": {
        "count": 12,
        "min": "b18372",
        "max": "b18383"
      },
      "E1532": {
        "count": 12,
        "min": "b18384",
        "max": "b18395"
      },
      "E1533": {
        "count": 12,
        "min": "b18396",
        "max": "b18407"
      },
      "E1534": {
        "count": 12,
        "min": "b18408",
        "max": "b18419"
      },
      "E1535": {
        "count": 12,
        "min": "b18420",
        "max": "b18431"
      },
      "E1536": {
        "count": 12,
        "min": "b18432",
        "max": "b18443"
      },
      "E1537": {
        "count": 12,
        "min": "b18444",
        "max": "b18455"
      },
      "E1538": {
        "count": 12,
        "min": "b18456",
        "max": "b18467"
      },
      "E1539": {
        "count": 12,
        "min": "b18468",
        "max": "b18479"
      },
      "E1540": {
        "count": 12,
        "min": "b18480",
        "max": "b18491"
      },
      "E1541": {
        "count": 12,
        "min": "b18492",
        "max": "b18503"
      },
      "E1542": {
        "count": 12,
        "min": "b18504",
        "max": "b18515"
      },
      "E1543": {
        "count": 12,
        "min": "b18516",
        "max": "b18527"
      },
      "E1544": {
        "count": 12,
        "min": "b18528",
        "max": "b18539"
      },
      "E1545": {
        "count": 12,
        "min": "b18540",
        "max": "b18551"
      },
      "E1546": {
        "count": 12,
        "min": "b18552",
        "max": "b18563"
      },
      "E1547": {
        "count": 12,
        "min": "b18564",
        "max": "b18575"
      },
      "E1548": {
        "count": 12,
        "min": "b18576",
        "max": "b18587"
      },
      "E1549": {
        "count": 12,
        "min": "b18588",
        "max": "b18599"
      },
      "E1550": {
        "count": 12,
        "min": "b18600",
        "max": "b18611"
      },
      "E1551": {
        "count": 12,
        "min": "b18612",
        "max": "b18623"
      },
      "E1552": {
        "count": 12,
        "min": "b18624",
        "max": "b18635"
      },
      "E1553": {
        "count": 12,
        "min": "b18636",
        "max": "b18647"
      },
      "E1554": {
        "count": 12,
        "min": "b18648",
        "max": "b18659"
      },
      "E1555": {
        "count": 12,
        "min": "b18660",
        "max": "b18671"
      },
      "E1556": {
        "count": 12,
        "min": "b18672",
        "max": "b18683"
      },
      "E1557": {
        "count": 12,
        "min": "b18684",
        "max": "b18695"
      },
      "E1558": {
        "count": 12,
        "min": "b18696",
        "max": "b18707"
      },
      "E1559": {
        "count": 12,
        "min": "b18708",
        "max": "b18719"
      },
      "E1560": {
        "count": 12,
        "min": "b18720",
        "max": "b18731"
      },
      "E1561": {
        "count": 12,
        "min": "b18732",
        "max": "b18743"
      },
      "E1562": {
        "count": 12,
        "min": "b18744",
        "max": "b18755"
      },
      "E1563": {
        "count": 12,
        "min": "b18756",
        "max": "b18767"
      },
      "E1564": {
        "count": 12,
        "min": "b18768",
        "max": "b18779"
      },
      "E1565": {
        "count": 12,
        "min": "b18780",
        "max": "b18791"
      },
      "E1566": {
        "count": 12,
        "min": "b18792",
        "max": "b18803"
      },
      "E1567": {
        "count": 12,
        "min": "b18804",
        "max": "b18815"
      },
      "E1568": {
        "count": 12,
        "min": "b18816",
        "max": "b18827"
      },
      "E1569": {
        "count": 12,
        "min": "b18828",
        "max": "b18839"
      },
      "E1570": {
        "count": 12,
        "min": "b18840",
        "max": "b18851"
      },
      "E1571": {
        "count": 12,
        "min": "b18852",
        "max": "b18863"
      },
      "E1572": {
        "count": 12,
        "min": "b18864",
        "max": "b18875"
      },
      "E1573": {
        "count": 12,
        "min": "b18876",
        "max": "b18887"
      },
      "E1574": {
        "count": 12,
        "min": "b18888",
        "max": "b18899"
      },
      "E1575": {
        "count": 12,
        "min": "b18900",
        "max": "b18911"
      },
      "E1576": {
        "count": 12,
        "min": "b18912",
        "max": "b18923"
      },
      "E1577": {
        "count": 12,
        "min": "b18924",
        "max": "b18935"
      },
      "E1578": {
        "count": 12,
        "min": "b18936",
        "max": "b18947"
      },
      "E1579": {
        "count": 12,
        "min": "b18948",
        "max": "b18959"
      },
      "E1580": {
        "count": 12,
        "min": "b18960",
        "max": "b18971"
      },
      "E1581": {
        "count": 12,
        "min": "b18972",
        "max": "b18983"
      },
      "E1582": {
        "count": 12,
        "min": "b18984",
        "max": "b18995"
      },
      "E1583": {
        "count": 12,
        "min": "b18996",
        "max": "b19007"
      },
      "E1584": {
        "count": 12,
        "min": "b19008",
        "max": "b19019"
      },
      "E1585": {
        "count": 12,
        "min": "b19020",
        "max": "b19031"
      },
      "E1586": {
        "count": 12,
        "min": "b19032",
        "max": "b19043"
      },
      "E1587": {
        "count": 12,
        "min": "b19044",
        "max": "b19055"
      },
      "E1588": {
        "count": 12,
        "min": "b19056",
        "max": "b19067"
      },
      "E1589": {
        "count": 12,
        "min": "b19068",
        "max": "b19079"
      },
      "E1590": {
        "count": 12,
        "min": "b19080",
        "max": "b19091"
      },
      "E1591": {
        "count": 12,
        "min": "b19092",
        "max": "b19103"
      },
      "E1592": {
        "count": 12,
        "min": "b19104",
        "max": "b19115"
      },
      "E1593": {
        "count": 12,
        "min": "b19116",
        "max": "b19127"
      },
      "E1594": {
        "count": 12,
        "min": "b19128",
        "max": "b19139"
      },
      "E1595": {
        "count": 12,
        "min": "b19140",
        "max": "b19151"
      },
      "E1596": {
        "count": 12,
        "min": "b19152",
        "max": "b19163"
      },
      "E1597": {
        "count": 12,
        "min": "b19164",
        "max": "b19175"
      },
      "E1598": {
        "count": 12,
        "min": "b19176",
        "max": "b19187"
      },
      "E1599": {
        "count": 12,
        "min": "b19188",
        "max": "b19199"
      },
      "E1600": {
        "count": 12,
        "min": "b19200",
        "max": "b19211"
      },
      "E1601": {
        "count": 12,
        "min": "b19212",
        "max": "b19223"
      },
      "E1602": {
        "count": 12,
        "min": "b19224",
        "max": "b19235"
      },
      "E1603": {
        "count": 12,
        "min": "b19236",
        "max": "b19247"
      },
      "E1604": {
        "count": 12,
        "min": "b19248",
        "max": "b19259"
      },
      "E1605": {
        "count": 12,
        "min": "b19260",
        "max": "b19271"
      },
      "E1606": {
        "count": 12,
        "min": "b19272",
        "max": "b19283"
      },
      "E1607": {
        "count": 12,
        "min": "b19284",
        "max": "b19295"
      },
      "E1608": {
        "count": 12,
        "min": "b19296",
        "max": "b19307"
      },
      "E1609": {
        "count": 12,
        "min": "b19308",
        "max": "b19319"
      },
      "E1610": {
        "count": 12,
        "min": "b19320",
        "max": "b19331"
      },
      "E1611": {
        "count": 12,
        "min": "b19332",
        "max": "b19343"
      },
      "E1612": {
        "count": 12,
        "min": "b19344",
        "max": "b19355"
      },
      "E1613": {
        "count": 12,
        "min": "b19356",
        "max": "b19367"
      },
      "E1614": {
        "count": 12,
        "min": "b19368",
        "max": "b19379"
      },
      "E1615": {
        "count": 12,
        "min": "b19380",
        "max": "b19391"
      },
      "E1616": {
        "count": 12,
        "min": "b19392",
        "max": "b19403"
      },
      "E1617": {
        "count": 12,
        "min": "b19404",
        "max": "b19415"
      },
      "E1618": {
        "count": 12,
        "min": "b19416",
        "max": "b19427"
      },
      "E1619": {
        "count": 12,
        "min": "b19428",
        "max": "b19439"
      },
      "E1620": {
        "count": 12,
        "min": "b19440",
        "max": "b19451"
      },
      "E1621": {
        "count": 12,
        "min": "b19452",
        "max": "b19463"
      },
      "E1622": {
        "count": 12,
        "min": "b19464",
        "max": "b19475"
      },
      "E1623": {
        "count": 12,
        "min": "b19476",
        "max": "b19487"
      },
      "E1624": {
        "count": 12,
        "min": "b19488",
        "max": "b19499"
      },
      "E1625": {
        "count": 12,
        "min": "b19500",
        "max": "b19511"
      },
      "E1626": {
        "count": 12,
        "min": "b19512",
        "max": "b19523"
      },
      "E1627": {
        "count": 12,
        "min": "b19524",
        "max": "b19535"
      },
      "E1628": {
        "count": 12,
        "min": "b19536",
        "max": "b19547"
      },
      "E1629": {
        "count": 12,
        "min": "b19548",
        "max": "b19559"
      },
      "E1630": {
        "count": 12,
        "min": "b19560",
        "max": "b19571"
      },
      "E1631": {
        "count": 12,
        "min": "b19572",
        "max": "b19583"
      },
      "E1632": {
        "count": 12,
        "min": "b19584",
        "max": "b19595"
      },
      "E1633": {
        "count": 12,
        "min": "b19596",
        "max": "b19607"
      },
      "E1634": {
        "count": 12,
        "min": "b19608",
        "max": "b19619"
      },
      "E1635": {
        "count": 12,
        "min": "b19620",
        "max": "b19631"
      },
      "E1636": {
        "count": 12,
        "min": "b19632",
        "max": "b19643"
      },
      "E1637": {
        "count": 12,
        "min": "b19644",
        "max": "b19655"
      },
      "E1638": {
        "count": 12,
        "min": "b19656",
        "max": "b19667"
      },
      "E1639": {
        "count": 12,
        "min": "b19668",
        "max": "b19679"
      },
      "E1640": {
        "count": 12,
        "min": "b19680",
        "max": "b19691"
      },
      "E1641": {
        "count": 12,
        "min": "b19692",
        "max": "b19703"
      },
      "E1642": {
        "count": 12,
        "min": "b19704",
        "max": "b19715"
      },
      "E1643": {
        "count": 12,
        "min": "b19716",
        "max": "b19727"
      },
      "E1644": {
        "count": 12,
        "min": "b19728",
        "max": "b19739"
      },
      "E1645": {
        "count": 12,
        "min": "b19740",
        "max": "b19751"
      },
      "E1646": {
        "count": 12,
        "min": "b19752",
        "max": "b19763"
      },
      "E1647": {
        "count": 12,
        "min": "b19764",
        "max": "b19775"
      },
      "E1648": {
        "count": 12,
        "min": "b19776",
        "max": "b19787"
      },
      "E1649": {
        "count": 12,
        "min": "b19788",
        "max": "b19799"
      },
      "E1650": {
        "count": 12,
        "min": "b19800",
        "max": "b19811"
      },
      "E1651": {
        "count": 12,
        "min": "b19812",
        "max": "b19823"
      },
      "E1652": {
        "count": 12,
        "min": "b19824",
        "max": "b19835"
      },
      "E1653": {
        "count": 12,
        "min": "b19836",
        "max": "b19847"
      },
      "E1654": {
        "count": 12,
        "min": "b19848",
        "max": "b19859"
      },
      "E1655": {
        "count": 12,
        "min": "b19860",
        "max": "b19871"
      },
      "E1656": {
        "count": 12,
        "min": "b19872",
        "max": "b19883"
      },
      "E1657": {
        "count": 12,
        "min": "b19884",
        "max": "b19895"
      },
      "E1658": {
        "count": 12,
        "min": "b19896",
        "max": "b19907"
      },
      "E1659": {
        "count": 12,
        "min": "b19908",
        "max": "b19919"
      },
      "E1660": {
        "count": 12,
        "min": "b19920",
        "max": "b19931"
      },
      "E1661": {
        "count": 12,
        "min": "b19932",
        "max": "b19943"
      },
      "E1662": {
        "count": 12,
        "min": "b19944",
        "max": "b19955"
      },
      "E1663": {
        "count": 12,
        "min": "b19956",
        "max": "b19967"
      },
      "E1664": {
        "count": 12,
        "min": "b19968",
        "max": "b19979"
      },
      "E1665": {
        "count": 12,
        "min": "b19980",
        "max": "b19991"
      },
      "E1666": {
        "count": 12,
        "min": "b19992",
        "max": "b20003"
      },
      "E1667": {
        "count": 12,
        "min": "b20004",
        "max": "b20015"
      },
      "E1668": {
        "count": 12,
        "min": "b20016",
        "max": "b20027"
      },
      "E1669": {
        "count": 12,
        "min": "b20028",
        "max": "b20039"
      },
      "E1670": {
        "count": 12,
        "min": "b20040",
        "max": "b20051"
      },
      "E1671": {
        "count": 12,
        "min": "b20052",
        "max": "b20063"
      },
      "E1672": {
        "count": 12,
        "min": "b20064",
        "max": "b20075"
      },
      "E1673": {
        "count": 12,
        "min": "b20076",
        "max": "b20087"
      },
      "E1674": {
        "count": 12,
        "min": "b20088",
        "max": "b20099"
      },
      "E1675": {
        "count": 12,
        "min": "b20100",
        "max": "b20111"
      },
      "E1676": {
        "count": 12,
        "min": "b20112",
        "max": "b20123"
      },
      "E1677": {
        "count": 12,
        "min": "b20124",
        "max": "b20135"
      },
      "E1678": {
        "count": 12,
        "min": "b20136",
        "max": "b20147"
      },
      "E1679": {
        "count": 12,
        "min": "b20148",
        "max": "b20159"
      },
      "E1680": {
        "count": 12,
        "min": "b20160",
        "max": "b20171"
      },
      "E1681": {
        "count": 12,
        "min": "b20172",
        "max": "b20183"
      },
      "E1682": {
        "count": 12,
        "min": "b20184",
        "max": "b20195"
      },
      "E1683": {
        "count": 12,
        "min": "b20196",
        "max": "b20207"
      },
      "E1684": {
        "count": 12,
        "min": "b20208",
        "max": "b20219"
      },
      "E1685": {
        "count": 12,
        "min": "b20220",
        "max": "b20231"
      },
      "E1686": {
        "count": 12,
        "min": "b20232",
        "max": "b20243"
      },
      "E1687": {
        "count": 12,
        "min": "b20244",
        "max": "b20255"
      },
      "E1688": {
        "count": 12,
        "min": "b20256",
        "max": "b20267"
      },
      "E1689": {
        "count": 12,
        "min": "b20268",
        "max": "b20279"
      },
      "E1690": {
        "count": 12,
        "min": "b20280",
        "max": "b20291"
      },
      "E1691": {
        "count": 12,
        "min": "b20292",
        "max": "b20303"
      },
      "E1692": {
        "count": 12,
        "min": "b20304",
        "max": "b20315"
      },
      "E1693": {
        "count": 12,
        "min": "b20316",
        "max": "b20327"
      },
      "E1694": {
        "count": 12,
        "min": "b20328",
        "max": "b20339"
      },
      "E1695": {
        "count": 12,
        "min": "b20340",
        "max": "b20351"
      },
      "E1696": {
        "count": 12,
        "min": "b20352",
        "max": "b20363"
      },
      "E1697": {
        "count": 12,
        "min": "b20364",
        "max": "b20375"
      },
      "E1698": {
        "count": 12,
        "min": "b20376",
        "max": "b20387"
      },
      "E1699": {
        "count": 12,
        "min": "b20388",
        "max": "b20399"
      },
      "E1700": {
        "count": 12,
        "min": "b20400",
        "max": "b20411"
      },
      "E1701": {
        "count": 12,
        "min": "b20412",
        "max": "b20423"
      },
      "E1702": {
        "count": 12,
        "min": "b20424",
        "max": "b20435"
      },
      "E1703": {
        "count": 12,
        "min": "b20436",
        "max": "b20447"
      },
      "E1704": {
        "count": 12,
        "min": "b20448",
        "max": "b20459"
      },
      "E1705": {
        "count": 12,
        "min": "b20460",
        "max": "b20471"
      },
      "E1706": {
        "count": 12,
        "min": "b20472",
        "max": "b20483"
      },
      "E1707": {
        "count": 12,
        "min": "b20484",
        "max": "b20495"
      },
      "E1708": {
        "count": 12,
        "min": "b20496",
        "max": "b20507"
      },
      "E1709": {
        "count": 12,
        "min": "b20508",
        "max": "b20519"
      },
      "E1710": {
        "count": 12,
        "min": "b20520",
        "max": "b20531"
      },
      "E1711": {
        "count": 12,
        "min": "b20532",
        "max": "b20543"
      },
      "E1712": {
        "count": 12,
        "min": "b20544",
        "max": "b20555"
      },
      "E1713": {
        "count": 12,
        "min": "b20556",
        "max": "b20567"
      },
      "E1714": {
        "count": 12,
        "min": "b20568",
        "max": "b20579"
      },
      "E1715": {
        "count": 12,
        "min": "b20580",
        "max": "b20591"
      },
      "E1716": {
        "count": 12,
        "min": "b20592",
        "max": "b20603"
      },
      "E1717": {
        "count": 12,
        "min": "b20604",
        "max": "b20615"
      },
      "E1718": {
        "count": 12,
        "min": "b20616",
        "max": "b20627"
      },
      "E1719": {
        "count": 12,
        "min": "b20628",
        "max": "b20639"
      },
      "E1720": {
        "count": 12,
        "min": "b20640",
        "max": "b20651"
      },
      "E1721": {
        "count": 12,
        "min": "b20652",
        "max": "b20663"
      },
      "E1722": {
        "count": 12,
        "min": "b20664",
        "max": "b20675"
      },
      "E1723": {
        "count": 12,
        "min": "b20676",
        "max": "b20687"
      },
      "E1724": {
        "count": 12,
        "min": "b20688",
        "max": "b20699"
      },
      "E1725": {
        "count": 12,
        "min": "b20700",
        "max": "b20711"
      },
      "E1726": {
        "count": 12,
        "min": "b20712",
        "max": "b20723"
      },
      "E1727": {
        "count": 12,
        "min": "b20724",
        "max": "b20735"
      },
      "E1728": {
        "count": 12,
        "min": "b20736",
        "max": "b20747"
      },
      "E1729": {
        "count": 12,
        "min": "b20748",
        "max": "b20759"
      },
      "E1730": {
        "count": 12,
        "min": "b20760",
        "max": "b20771"
      },
      "E1731": {
        "count": 12,
        "min": "b20772",
        "max": "b20783"
      },
      "E1732": {
        "count": 12,
        "min": "b20784",
        "max": "b20795"
      },
      "E1733": {
        "count": 12,
        "min": "b20796",
        "max": "b20807"
      },
      "E1734": {
        "count": 12,
        "min": "b20808",
        "max": "b20819"
      },
      "E1735": {
        "count": 12,
        "min": "b20820",
        "max": "b20831"
      },
      "E1736": {
        "count": 12,
        "min": "b20832",
        "max": "b20843"
      },
      "E1737": {
        "count": 12,
        "min": "b20844",
        "max": "b20855"
      },
      "E1738": {
        "count": 12,
        "min": "b20856",
        "max": "b20867"
      },
      "E1739": {
        "count": 12,
        "min": "b20868",
        "max": "b20879"
      },
      "E1740": {
        "count": 12,
        "min": "b20880",
        "max": "b20891"
      },
      "E1741": {
        "count": 12,
        "min": "b20892",
        "max": "b20903"
      },
      "E1742": {
        "count": 12,
        "min": "b20904",
        "max": "b20915"
      },
      "E1743": {
        "count": 12,
        "min": "b20916",
        "max": "b20927"
      },
      "E1744": {
        "count": 12,
        "min": "b20928",
        "max": "b20939"
      },
      "E1745": {
        "count": 12,
        "min": "b20940",
        "max": "b20951"
      },
      "E1746": {
        "count": 12,
        "min": "b20952",
        "max": "b20963"
      },
      "E1747": {
        "count": 12,
        "min": "b20964",
        "max": "b20975"
      },
      "E1748": {
        "count": 12,
        "min": "b20976",
        "max": "b20987"
      },
      "E1749": {
        "count": 12,
        "min": "b20988",
        "max": "b20999"
      },
      "E1750": {
        "count": 12,
        "min": "b21000",
        "max": "b21011"
      },
      "E1751": {
        "count": 12,
        "min": "b21012",
        "max": "b21023"
      },
      "E1752": {
        "count": 12,
        "min": "b21024",
        "max": "b21035"
      },
      "E1753": {
        "count": 12,
        "min": "b21036",
        "max": "b21047"
      },
      "E1754": {
        "count": 12,
        "min": "b21048",
        "max": "b21059"
      },
      "E1755": {
        "count": 12,
        "min": "b21060",
        "max": "b21071"
      },
      "E1756": {
        "count": 12,
        "min": "b21072",
        "max": "b21083"
      },
      "E1757": {
        "count": 12,
        "min": "b21084",
        "max": "b21095"
      },
      "E1758": {
        "count": 12,
        "min": "b21096",
        "max": "b21107"
      },
      "E1759": {
        "count": 12,
        "min": "b21108",
        "max": "b21119"
      },
      "E1760": {
        "count": 12,
        "min": "b21120",
        "max": "b21131"
      },
      "E1761": {
        "count": 12,
        "min": "b21132",
        "max": "b21143"
      },
      "E1762": {
        "count": 12,
        "min": "b21144",
        "max": "b21155"
      },
      "E1763": {
        "count": 12,
        "min": "b21156",
        "max": "b21167"
      },
      "E1764": {
        "count": 12,
        "min": "b21168",
        "max": "b21179"
      },
      "E1765": {
        "count": 12,
        "min": "b21180",
        "max": "b21191"
      },
      "E1766": {
        "count": 12,
        "min": "b21192",
        "max": "b21203"
      },
      "E1767": {
        "count": 12,
        "min": "b21204",
        "max": "b21215"
      },
      "E1768": {
        "count": 12,
        "min": "b21216",
        "max": "b21227"
      },
      "E1769": {
        "count": 12,
        "min": "b21228",
        "max": "b21239"
      },
      "E1770": {
        "count": 12,
        "min": "b21240",
        "max": "b21251"
      },
      "E1771": {
        "count": 12,
        "min": "b21252",
        "max": "b21263"
      },
      "E1772": {
        "count": 12,
        "min": "b21264",
        "max": "b21275"
      },
      "E1773": {
        "count": 12,
        "min": "b21276",
        "max": "b21287"
      },
      "E1774": {
        "count": 12,
        "min": "b21288",
        "max": "b21299"
      },
      "E1775": {
        "count": 12,
        "min": "b21300",
        "max": "b21311"
      },
      "E1776": {
        "count": 12,
        "min": "b21312",
        "max": "b21323"
      },
      "E1777": {
        "count": 12,
        "min": "b21324",
        "max": "b21335"
      },
      "E1778": {
        "count": 12,
        "min": "b21336",
        "max": "b21347"
      },
      "E1779": {
        "count": 12,
        "min": "b21348",
        "max": "b21359"
      },
      "E1780": {
        "count": 12,
        "min": "b21360",
        "max": "b21371"
      },
      "E1781": {
        "count": 12,
        "min": "b21372",
        "max": "b21383"
      },
      "E1782": {
        "count": 12,
        "min": "b21384",
        "max": "b21395"
      },
      "E1783": {
        "count": 12,
        "min": "b21396",
        "max": "b21407"
      },
      "E1784": {
        "count": 12,
        "min": "b21408",
        "max": "b21419"
      },
      "E1785": {
        "count": 12,
        "min": "b21420",
        "max": "b21431"
      },
      "E1786": {
        "count": 12,
        "min": "b21432",
        "max": "b21443"
      },
      "E1787": {
        "count": 12,
        "min": "b21444",
        "max": "b21455"
      },
      "E1788": {
        "count": 12,
        "min": "b21456",
        "max": "b21467"
      },
      "E1789": {
        "count": 12,
        "min": "b21468",
        "max": "b21479"
      },
      "E1790": {
        "count": 12,
        "min": "b21480",
        "max": "b21491"
      },
      "E1791": {
        "count": 12,
        "min": "b21492",
        "max": "b21503"
      },
      "E1792": {
        "count": 12,
        "min": "b21504",
        "max": "b21515"
      },
      "E1793": {
        "count": 12,
        "min": "b21516",
        "max": "b21527"
      },
      "E1794": {
        "count": 12,
        "min": "b21528",
        "max": "b21539"
      },
      "E1795": {
        "count": 12,
        "min": "b21540",
        "max": "b21551"
      },
      "E1796": {
        "count": 12,
        "min": "b21552",
        "max": "b21563"
      },
      "E1797": {
        "count": 12,
        "min": "b21564",
        "max": "b21575"
      },
      "E1798": {
        "count": 12,
        "min": "b21576",
        "max": "b21587"
      },
      "E1799": {
        "count": 12,
        "min": "b21588",
        "max": "b21599"
      },
      "E1800": {
        "count": 12,
        "min": "b21600",
        "max": "b21611"
      },
      "E1801": {
        "count": 12,
        "min": "b21612",
        "max": "b21623"
      },
      "E1802": {
        "count": 12,
        "min": "b21624",
        "max": "b21635"
      },
      "E1803": {
        "count": 12,
        "min": "b21636",
        "max": "b21647"
      },
      "E1804": {
        "count": 12,
        "min": "b21648",
        "max": "b21659"
      },
      "E1805": {
        "count": 12,
        "min": "b21660",
        "max": "b21671"
      },
      "E1806": {
        "count": 12,
        "min": "b21672",
        "max": "b21683"
      },
      "E1807": {
        "count": 12,
        "min": "b21684",
        "max": "b21695"
      },
      "E1808": {
        "count": 12,
        "min": "b21696",
        "max": "b21707"
      },
      "E1809": {
        "count": 12,
        "min": "b21708",
        "max": "b21719"
      },
      "E1810": {
        "count": 12,
        "min": "b21720",
        "max": "b21731"
      },
      "E1811": {
        "count": 12,
        "min": "b21732",
        "max": "b21743"
      },
      "E1812": {
        "count": 12,
        "min": "b21744",
        "max": "b21755"
      },
      "E1813": {
        "count": 12,
        "min": "b21756",
        "max": "b21767"
      },
      "E1814": {
        "count": 12,
        "min": "b21768",
        "max": "b21779"
      },
      "E1815": {
        "count": 12,
        "min": "b21780",
        "max": "b21791"
      },
      "E1816": {
        "count": 12,
        "min": "b21792",
        "max": "b21803"
      },
      "E1817": {
        "count": 12,
        "min": "b21804",
        "max": "b21815"
      },
      "E1818": {
        "count": 12,
        "min": "b21816",
        "max": "b21827"
      },
      "E1819": {
        "count": 12,
        "min": "b21828",
        "max": "b21839"
      },
      "E1820": {
        "count": 12,
        "min": "b21840",
        "max": "b21851"
      },
      "E1821": {
        "count": 12,
        "min": "b21852",
        "max": "b21863"
      },
      "E1822": {
        "count": 12,
        "min": "b21864",
        "max": "b21875"
      },
      "E1823": {
        "count": 12,
        "min": "b21876",
        "max": "b21887"
      },
      "E1824": {
        "count": 12,
        "min": "b21888",
        "max": "b21899"
      },
      "E1825": {
        "count": 12,
        "min": "b21900",
        "max": "b21911"
      },
      "E1826": {
        "count": 12,
        "min": "b21912",
        "max": "b21923"
      },
      "E1827": {
        "count": 12,
        "min": "b21924",
        "max": "b21935"
      },
      "E1828": {
        "count": 12,
        "min": "b21936",
        "max": "b21947"
      },
      "E1829": {
        "count": 12,
        "min": "b21948",
        "max": "b21959"
      },
      "E1830": {
        "count": 12,
        "min": "b21960",
        "max": "b21971"
      },
      "E1831": {
        "count": 12,
        "min": "b21972",
        "max": "b21983"
      },
      "E1832": {
        "count": 12,
        "min": "b21984",
        "max": "b21995"
      },
      "E1833": {
        "count": 12,
        "min": "b21996",
        "max": "b22007"
      },
      "E1834": {
        "count": 12,
        "min": "b22008",
        "max": "b22019"
      },
      "E1835": {
        "count": 12,
        "min": "b22020",
        "max": "b22031"
      },
      "E1836": {
        "count": 12,
        "min": "b22032",
        "max": "b22043"
      },
      "E1837": {
        "count": 12,
        "min": "b22044",
        "max": "b22055"
      },
      "E1838": {
        "count": 12,
        "min": "b22056",
        "max": "b22067"
      },
      "E1839": {
        "count": 12,
        "min": "b22068",
        "max": "b22079"
      },
      "E1840": {
        "count": 12,
        "min": "b22080",
        "max": "b22091"
      },
      "E1841": {
        "count": 12,
        "min": "b22092",
        "max": "b22103"
      },
      "E1842": {
        "count": 12,
        "min": "b22104",
        "max": "b22115"
      },
      "E1843": {
        "count": 12,
        "min": "b22116",
        "max": "b22127"
      },
      "E1844": {
        "count": 12,
        "min": "b22128",
        "max": "b22139"
      },
      "E1845": {
        "count": 12,
        "min": "b22140",
        "max": "b22151"
      },
      "E1846": {
        "count": 12,
        "min": "b22152",
        "max": "b22163"
      },
      "E1847": {
        "count": 12,
        "min": "b22164",
        "max": "b22175"
      },
      "E1848": {
        "count": 12,
        "min": "b22176",
        "max": "b22187"
      },
      "E1849": {
        "count": 12,
        "min": "b22188",
        "max": "b22199"
      },
      "E1850": {
        "count": 12,
        "min": "b22200",
        "max": "b22211"
      },
      "E1851": {
        "count": 12,
        "min": "b22212",
        "max": "b22223"
      },
      "E1852": {
        "count": 12,
        "min": "b22224",
        "max": "b22235"
      },
      "E1853": {
        "count": 12,
        "min": "b22236",
        "max": "b22247"
      },
      "E1854": {
        "count": 12,
        "min": "b22248",
        "max": "b22259"
      },
      "E1855": {
        "count": 12,
        "min": "b22260",
        "max": "b22271"
      },
      "E1856": {
        "count": 12,
        "min": "b22272",
        "max": "b22283"
      },
      "E1857": {
        "count": 12,
        "min": "b22284",
        "max": "b22295"
      },
      "E1858": {
        "count": 12,
        "min": "b22296",
        "max": "b22307"
      },
      "E1859": {
        "count": 12,
        "min": "b22308",
        "max": "b22319"
      },
      "E1860": {
        "count": 12,
        "min": "b22320",
        "max": "b22331"
      },
      "E1861": {
        "count": 12,
        "min": "b22332",
        "max": "b22343"
      },
      "E1862": {
        "count": 12,
        "min": "b22344",
        "max": "b22355"
      },
      "E1863": {
        "count": 12,
        "min": "b22356",
        "max": "b22367"
      },
      "E1864": {
        "count": 12,
        "min": "b22368",
        "max": "b22379"
      },
      "E1865": {
        "count": 12,
        "min": "b22380",
        "max": "b22391"
      },
      "E1866": {
        "count": 12,
        "min": "b22392",
        "max": "b22403"
      },
      "E1867": {
        "count": 12,
        "min": "b22404",
        "max": "b22415"
      },
      "E1868": {
        "count": 12,
        "min": "b22416",
        "max": "b22427"
      },
      "E1869": {
        "count": 12,
        "min": "b22428",
        "max": "b22439"
      },
      "E1870": {
        "count": 12,
        "min": "b22440",
        "max": "b22451"
      },
      "E1871": {
        "count": 12,
        "min": "b22452",
        "max": "b22463"
      },
      "E1872": {
        "count": 12,
        "min": "b22464",
        "max": "b22475"
      },
      "E1873": {
        "count": 12,
        "min": "b22476",
        "max": "b22487"
      },
      "E1874": {
        "count": 12,
        "min": "b22488",
        "max": "b22499"
      },
      "E1875": {
        "count": 12,
        "min": "b22500",
        "max": "b22511"
      },
      "E1876": {
        "count": 12,
        "min": "b22512",
        "max": "b22523"
      },
      "E1877": {
        "count": 12,
        "min": "b22524",
        "max": "b22535"
      },
      "E1878": {
        "count": 12,
        "min": "b22536",
        "max": "b22547"
      },
      "E1879": {
        "count": 12,
        "min": "b22548",
        "max": "b22559"
      },
      "E1880": {
        "count": 12,
        "min": "b22560",
        "max": "b22571"
      },
      "E1881": {
        "count": 12,
        "min": "b22572",
        "max": "b22583"
      },
      "E1882": {
        "count": 12,
        "min": "b22584",
        "max": "b22595"
      },
      "E1883": {
        "count": 12,
        "min": "b22596",
        "max": "b22607"
      },
      "E1884": {
        "count": 12,
        "min": "b22608",
        "max": "b22619"
      },
      "E1885": {
        "count": 12,
        "min": "b22620",
        "max": "b22631"
      },
      "E1886": {
        "count": 12,
        "min": "b22632",
        "max": "b22643"
      },
      "E1887": {
        "count": 12,
        "min": "b22644",
        "max": "b22655"
      },
      "E1888": {
        "count": 12,
        "min": "b22656",
        "max": "b22667"
      },
      "E1889": {
        "count": 12,
        "min": "b22668",
        "max": "b22679"
      },
      "E1890": {
        "count": 12,
        "min": "b22680",
        "max": "b22691"
      },
      "E1891": {
        "count": 12,
        "min": "b22692",
        "max": "b22703"
      },
      "E1892": {
        "count": 12,
        "min": "b22704",
        "max": "b22715"
      },
      "E1893": {
        "count": 12,
        "min": "b22716",
        "max": "b22727"
      },
      "E1894": {
        "count": 12,
        "min": "b22728",
        "max": "b22739"
      },
      "E1895": {
        "count": 12,
        "min": "b22740",
        "max": "b22751"
      },
      "E1896": {
        "count": 12,
        "min": "b22752",
        "max": "b22763"
      },
      "E1897": {
        "count": 12,
        "min": "b22764",
        "max": "b22775"
      },
      "E1898": {
        "count": 12,
        "min": "b22776",
        "max": "b22787"
      },
      "E1899": {
        "count": 12,
        "min": "b22788",
        "max": "b22799"
      },
      "E1900": {
        "count": 12,
        "min": "b22800",
        "max": "b22811"
      },
      "E1901": {
        "count": 12,
        "min": "b22812",
        "max": "b22823"
      },
      "E1902": {
        "count": 12,
        "min": "b22824",
        "max": "b22835"
      },
      "E1903": {
        "count": 12,
        "min": "b22836",
        "max": "b22847"
      },
      "E1904": {
        "count": 12,
        "min": "b22848",
        "max": "b22859"
      },
      "E1905": {
        "count": 12,
        "min": "b22860",
        "max": "b22871"
      },
      "E1906": {
        "count": 12,
        "min": "b22872",
        "max": "b22883"
      },
      "E1907": {
        "count": 12,
        "min": "b22884",
        "max": "b22895"
      },
      "E1908": {
        "count": 12,
        "min": "b22896",
        "max": "b22907"
      },
      "E1909": {
        "count": 12,
        "min": "b22908",
        "max": "b22919"
      },
      "E1910": {
        "count": 12,
        "min": "b22920",
        "max": "b22931"
      },
      "E1911": {
        "count": 12,
        "min": "b22932",
        "max": "b22943"
      },
      "E1912": {
        "count": 12,
        "min": "b22944",
        "max": "b22955"
      },
      "E1913": {
        "count": 12,
        "min": "b22956",
        "max": "b22967"
      },
      "E1914": {
        "count": 12,
        "min": "b22968",
        "max": "b22979"
      },
      "E1915": {
        "count": 12,
        "min": "b22980",
        "max": "b22991"
      },
      "E1916": {
        "count": 12,
        "min": "b22992",
        "max": "b23003"
      },
      "E1917": {
        "count": 12,
        "min": "b23004",
        "max": "b23015"
      },
      "E1918": {
        "count": 12,
        "min": "b23016",
        "max": "b23027"
      },
      "E1919": {
        "count": 12,
        "min": "b23028",
        "max": "b23039"
      },
      "E1920": {
        "count": 12,
        "min": "b23040",
        "max": "b23051"
      },
      "E1921": {
        "count": 12,
        "min": "b23052",
        "max": "b23063"
      },
      "E1922": {
        "count": 12,
        "min": "b23064",
        "max": "b23075"
      },
      "E1923": {
        "count": 12,
        "min": "b23076",
        "max": "b23087"
      },
      "E1924": {
        "count": 12,
        "min": "b23088",
        "max": "b23099"
      },
      "E1925": {
        "count": 12,
        "min": "b23100",
        "max": "b23111"
      },
      "E1926": {
        "count": 12,
        "min": "b23112",
        "max": "b23123"
      },
      "E1927": {
        "count": 12,
        "min": "b23124",
        "max": "b23135"
      },
      "E1928": {
        "count": 12,
        "min": "b23136",
        "max": "b23147"
      },
      "E1929": {
        "count": 12,
        "min": "b23148",
        "max": "b23159"
      },
      "E1930": {
        "count": 12,
        "min": "b23160",
        "max": "b23171"
      },
      "E1931": {
        "count": 12,
        "min": "b23172",
        "max": "b23183"
      },
      "E1932": {
        "count": 12,
        "min": "b23184",
        "max": "b23195"
      },
      "E1933": {
        "count": 12,
        "min": "b23196",
        "max": "b23207"
      },
      "E1934": {
        "count": 12,
        "min": "b23208",
        "max": "b23219"
      },
      "E1935": {
        "count": 12,
        "min": "b23220",
        "max": "b23231"
      },
      "E1936": {
        "count": 12,
        "min": "b23232",
        "max": "b23243"
      },
      "E1937": {
        "count": 12,
        "min": "b23244",
        "max": "b23255"
      },
      "E1938": {
        "count": 12,
        "min": "b23256",
        "max": "b23267"
      },
      "E1939": {
        "count": 12,
        "min": "b23268",
        "max": "b23279"
      },
      "E1940": {
        "count": 12,
        "min": "b23280",
        "max": "b23291"
      },
      "E1941": {
        "count": 12,
        "min": "b23292",
        "max": "b23303"
      },
      "E1942": {
        "count": 12,
        "min": "b23304",
        "max": "b23315"
      },
      "E1943": {
        "count": 12,
        "min": "b23316",
        "max": "b23327"
      },
      "E1944": {
        "count": 12,
        "min": "b23328",
        "max": "b23339"
      },
      "E1945": {
        "count": 12,
        "min": "b23340",
        "max": "b23351"
      },
      "E1946": {
        "count": 12,
        "min": "b23352",
        "max": "b23363"
      },
      "E1947": {
        "count": 12,
        "min": "b23364",
        "max": "b23375"
      },
      "E1948": {
        "count": 12,
        "min": "b23376",
        "max": "b23387"
      },
      "E1949": {
        "count": 12,
        "min": "b23388",
        "max": "b23399"
      },
      "E1950": {
        "count": 12,
        "min": "b23400",
        "max": "b23411"
      },
      "E1951": {
        "count": 12,
        "min": "b23412",
        "max": "b23423"
      },
      "E1952": {
        "count": 12,
        "min": "b23424",
        "max": "b23435"
      },
      "E1953": {
        "count": 12,
        "min": "b23436",
        "max": "b23447"
      },
      "E1954": {
        "count": 12,
        "min": "b23448",
        "max": "b23459"
      },
      "E1955": {
        "count": 12,
        "min": "b23460",
        "max": "b23471"
      },
      "E1956": {
        "count": 12,
        "min": "b23472",
        "max": "b23483"
      },
      "E1957": {
        "count": 12,
        "min": "b23484",
        "max": "b23495"
      },
      "E1958": {
        "count": 12,
        "min": "b23496",
        "max": "b23507"
      },
      "E1959": {
        "count": 12,
        "min": "b23508",
        "max": "b23519"
      },
      "E1960": {
        "count": 12,
        "min": "b23520",
        "max": "b23531"
      },
      "E1961": {
        "count": 12,
        "min": "b23532",
        "max": "b23543"
      },
      "E1962": {
        "count": 12,
        "min": "b23544",
        "max": "b23555"
      },
      "E1963": {
        "count": 12,
        "min": "b23556",
        "max": "b23567"
      },
      "E1964": {
        "count": 12,
        "min": "b23568",
        "max": "b23579"
      },
      "E1965": {
        "count": 12,
        "min": "b23580",
        "max": "b23591"
      },
      "E1966": {
        "count": 12,
        "min": "b23592",
        "max": "b23603"
      },
      "E1967": {
        "count": 12,
        "min": "b23604",
        "max": "b23615"
      },
      "E1968": {
        "count": 12,
        "min": "b23616",
        "max": "b23627"
      },
      "E1969": {
        "count": 12,
        "min": "b23628",
        "max": "b23639"
      },
      "E1970": {
        "count": 12,
        "min": "b23640",
        "max": "b23651"
      },
      "E1971": {
        "count": 12,
        "min": "b23652",
        "max": "b23663"
      },
      "E1972": {
        "count": 12,
        "min": "b23664",
        "max": "b23675"
      },
      "E1973": {
        "count": 12,
        "min": "b23676",
        "max": "b23687"
      },
      "E1974": {
        "count": 12,
        "min": "b23688",
        "max": "b23699"
      },
      "E1975": {
        "count": 12,
        "min": "b23700",
        "max": "b23711"
      },
      "E1976": {
        "count": 12,
        "min": "b23712",
        "max": "b23723"
      },
      "E1977": {
        "count": 12,
        "min": "b23724",
        "max": "b23735"
      },
      "E1978": {
        "count": 12,
        "min": "b23736",
        "max": "b23747"
      },
      "E1979": {
        "count": 12,
        "min": "b23748",
        "max": "b23759"
      },
      "E1980": {
        "count": 12,
        "min": "b23760",
        "max": "b23771"
      },
      "E1981": {
        "count": 12,
        "min": "b23772",
        "max": "b23783"
      },
      "E1982": {
        "count": 12,
        "min": "b23784",
        "max": "b23795"
      },
      "E1983": {
        "count": 12,
        "min": "b23796",
        "max": "b23807"
      },
      "E1984": {
        "count": 12,
        "min": "b23808",
        "max": "b23819"
      },
      "E1985": {
        "count": 12,
        "min": "b23820",
        "max": "b23831"
      },
      "E1986": {
        "count": 12,
        "min": "b23832",
        "max": "b23843"
      },
      "E1987": {
        "count": 12,
        "min": "b23844",
        "max": "b23855"
      },
      "E1988": {
        "count": 12,
        "min": "b23856",
        "max": "b23867"
      },
      "E1989": {
        "count": 12,
        "min": "b23868",
        "max": "b23879"
      },
      "E1990": {
        "count": 12,
        "min": "b23880",
        "max": "b23891"
      },
      "E1991": {
        "count": 12,
        "min": "b23892",
        "max": "b23903"
      },
      "E1992": {
        "count": 12,
        "min": "b23904",
        "max": "b23915"
      },
      "E1993": {
        "count": 12,
        "min": "b23916",
        "max": "b23927"
      },
      "E1994": {
        "count": 12,
        "min": "b23928",
        "max": "b23939"
      },
      "E1995": {
        "count": 12,
        "min": "b23940",
        "max": "b23951"
      },
      "E1996": {
        "count": 12,
        "min": "b23952",
        "max": "b23963"
      },
      "E1997": {
        "count": 12,
        "min": "b23964",
        "max": "b23975"
      },
      "E1998": {
        "count": 12,
        "min": "b23976",
        "max": "b23987"
      },
      "E1999": {
        "count": 12,
        "min": "b23988",
        "max": "b23999"
      },
      "E2000": {
        "count": 12,
        "min": "b24000",
        "max": "b24011"
      },
      "E2001": {
        "count": 12,
        "min": "b24012",
        "max": "b24023"
      },
      "E2002": {
        "count": 12,
        "min": "b24024",
        "max": "b24035"
      },
      "E2003": {
        "count": 12,
        "min": "b24036",
        "max": "b24047"
      },
      "E2004": {
        "count": 12,
        "min": "b24048",
        "max": "b24059"
      },
      "E2005": {
        "count": 12,
        "min": "b24060",
        "max": "b24071"
      },
      "E2006": {
        "count": 12,
        "min": "b24072",
        "max": "b24083"
      },
      "E2007": {
        "count": 12,
        "min": "b24084",
        "max": "b24095"
      },
      "E2008": {
        "count": 12,
        "min": "b24096",
        "max": "b24107"
      },
      "E2009": {
        "count": 12,
        "min": "b24108",
        "max": "b24119"
      },
      "E2010": {
        "count": 12,
        "min": "b24120",
        "max": "b24131"
      },
      "E2011": {
        "count": 12,
        "min": "b24132",
        "max": "b24143"
      },
      "E2012": {
        "count": 12,
        "min": "b24144",
        "max": "b24155"
      },
      "E2013": {
        "count": 12,
        "min": "b24156",
        "max": "b24167"
      },
      "E2014": {
        "count": 12,
        "min": "b24168",
        "max": "b24179"
      },
      "E2015": {
        "count": 12,
        "min": "b24180",
        "max": "b24191"
      },
      "E2016": {
        "count": 12,
        "min": "b24192",
        "max": "b24203"
      },
      "E2017": {
        "count": 12,
        "min": "b24204",
        "max": "b24215"
      },
      "E2018": {
        "count": 12,
        "min": "b24216",
        "max": "b24227"
      },
      "E2019": {
        "count": 12,
        "min": "b24228",
        "max": "b24239"
      },
      "E2020": {
        "count": 12,
        "min": "b24240",
        "max": "b24251"
      },
      "E2021": {
        "count": 12,
        "min": "b24252",
        "max": "b24263"
      },
      "E2022": {
        "count": 12,
        "min": "b24264",
        "max": "b24275"
      },
      "E2023": {
        "count": 12,
        "min": "b24276",
        "max": "b24287"
      },
      "E2024": {
        "count": 12,
        "min": "b24288",
        "max": "b24299"
      },
      "E2025": {
        "count": 12,
        "min": "b24300",
        "max": "b24311"
      },
      "E2026": {
        "count": 12,
        "min": "b24312",
        "max": "b24323"
      },
      "E2027": {
        "count": 12,
        "min": "b24324",
        "max": "b24335"
      },
      "E2028": {
        "count": 12,
        "min": "b24336",
        "max": "b24347"
      },
      "E2029": {
        "count": 12,
        "min": "b24348",
        "max": "b24359"
      },
      "E2030": {
        "count": 12,
        "min": "b24360",
        "max": "b24371"
      },
      "E2031": {
        "count": 12,
        "min": "b24372",
        "max": "b24383"
      },
      "E2032": {
        "count": 12,
        "min": "b24384",
        "max": "b24395"
      },
      "E2033": {
        "count": 12,
        "min": "b24396",
        "max": "b24407"
      },
      "E2034": {
        "count": 12,
        "min": "b24408",
        "max": "b24419"
      },
      "E2035": {
        "count": 12,
        "min": "b24420",
        "max": "b24431"
      },
      "E2036": {
        "count": 12,
        "min": "b24432",
        "max": "b24443"
      },
      "E2037": {
        "count": 12,
        "min": "b24444",
        "max": "b24455"
      },
      "E2038": {
        "count": 12,
        "min": "b24456",
        "max": "b24467"
      },
      "E2039": {
        "count": 12,
        "min": "b24468",
        "max": "b24479"
      },
      "E2040": {
        "count": 12,
        "min": "b24480",
        "max": "b24491"
      },
      "E2041": {
        "count": 12,
        "min": "b24492",
        "max": "b24503"
      },
      "E2042": {
        "count": 12,
        "min": "b24504",
        "max": "b24515"
      },
      "E2043": {
        "count": 12,
        "min": "b24516",
        "max": "b24527"
      },
      "E2044": {
        "count": 12,
        "min": "b24528",
        "max": "b24539"
      },
      "E2045": {
        "count": 12,
        "min": "b24540",
        "max": "b24551"
      },
      "E2046": {
        "count": 12,
        "min": "b24552",
        "max": "b24563"
      },
      "E2047": {
        "count": 12,
        "min": "b24564",
        "max": "b24575"
      },
      "E2048": {
        "count": 12,
        "min": "b24576",
        "max": "b24587"
      },
      "E2049": {
        "count": 12,
        "min": "b24588",
        "max": "b24599"
      },
      "E2050": {
        "count": 12,
        "min": "b24600",
        "max": "b24611"
      },
      "E2051": {
        "count": 12,
        "min": "b24612",
        "max": "b24623"
      },
      "E2052": {
        "count": 12,
        "min": "b24624",
        "max": "b24635"
      },
      "E2053": {
        "count": 12,
        "min": "b24636",
        "max": "b24647"
      },
      "E2054": {
        "count": 12,
        "min": "b24648",
        "max": "b24659"
      },
      "E2055": {
        "count": 12,
        "min": "b24660",
        "max": "b24671"
      },
      "E2056": {
        "count": 12,
        "min": "b24672",
        "max": "b24683"
      },
      "E2057": {
        "count": 12,
        "min": "b24684",
        "max": "b24695"
      },
      "E2058": {
        "count": 12,
        "min": "b24696",
        "max": "b24707"
      },
      "E2059": {
        "count": 12,
        "min": "b24708",
        "max": "b24719"
      },
      "E2060": {
        "count": 12,
        "min": "b24720",
        "max": "b24731"
      },
      "E2061": {
        "count": 12,
        "min": "b24732",
        "max": "b24743"
      },
      "E2062": {
        "count": 12,
        "min": "b24744",
        "max": "b24755"
      },
      "E2063": {
        "count": 12,
        "min": "b24756",
        "max": "b24767"
      },
      "E2064": {
        "count": 12,
        "min": "b24768",
        "max": "b24779"
      },
      "E2065": {
        "count": 12,
        "min": "b24780",
        "max": "b24791"
      },
      "E2066": {
        "count": 12,
        "min": "b24792",
        "max": "b24803"
      },
      "E2067": {
        "count": 12,
        "min": "b24804",
        "max": "b24815"
      },
      "E2068": {
        "count": 12,
        "min": "b24816",
        "max": "b24827"
      },
      "E2069": {
        "count": 12,
        "min": "b24828",
        "max": "b24839"
      },
      "E2070": {
        "count": 12,
        "min": "b24840",
        "max": "b24851"
      },
      "E2071": {
        "count": 12,
        "min": "b24852",
        "max": "b24863"
      },
      "E2072": {
        "count": 12,
        "min": "b24864",
        "max": "b24875"
      },
      "E2073": {
        "count": 12,
        "min": "b24876",
        "max": "b24887"
      },
      "E2074": {
        "count": 12,
        "min": "b24888",
        "max": "b24899"
      },
      "E2075": {
        "count": 12,
        "min": "b24900",
        "max": "b24911"
      },
      "E2076": {
        "count": 12,
        "min": "b24912",
        "max": "b24923"
      },
      "E2077": {
        "count": 12,
        "min": "b24924",
        "max": "b24935"
      },
      "E2078": {
        "count": 12,
        "min": "b24936",
        "max": "b24947"
      },
      "E2079": {
        "count": 12,
        "min": "b24948",
        "max": "b24959"
      },
      "E2080": {
        "count": 12,
        "min": "b24960",
        "max": "b24971"
      },
      "E2081": {
        "count": 12,
        "min": "b24972",
        "max": "b24983"
      },
      "E2082": {
        "count": 12,
        "min": "b24984",
        "max": "b24995"
      },
      "E2083": {
        "count": 12,
        "min": "b24996",
        "max": "b25007"
      },
      "E2084": {
        "count": 12,
        "min": "b25008",
        "max": "b25019"
      },
      "E2085": {
        "count": 12,
        "min": "b25020",
        "max": "b25031"
      },
      "E2086": {
        "count": 12,
        "min": "b25032",
        "max": "b25043"
      },
      "E2087": {
        "count": 12,
        "min": "b25044",
        "max": "b25055"
      },
      "E2088": {
        "count": 12,
        "min": "b25056",
        "max": "b25067"
      },
      "E2089": {
        "count": 12,
        "min": "b25068",
        "max": "b25079"
      },
      "E2090": {
        "count": 12,
        "min": "b25080",
        "max": "b25091"
      },
      "E2091": {
        "count": 12,
        "min": "b25092",
        "max": "b25103"
      },
      "E2092": {
        "count": 12,
        "min": "b25104",
        "max": "b25115"
      },
      "E2093": {
        "count": 12,
        "min": "b25116",
        "max": "b25127"
      },
      "E2094": {
        "count": 12,
        "min": "b25128",
        "max": "b25139"
      },
      "E2095": {
        "count": 12,
        "min": "b25140",
        "max": "b25151"
      },
      "E2096": {
        "count": 12,
        "min": "b25152",
        "max": "b25163"
      },
      "E2097": {
        "count": 12,
        "min": "b25164",
        "max": "b25175"
      },
      "E2098": {
        "count": 12,
        "min": "b25176",
        "max": "b25187"
      },
      "E2099": {
        "count": 12,
        "min": "b25188",
        "max": "b25199"
      },
      "E2100": {
        "count": 12,
        "min": "b25200",
        "max": "b25211"
      },
      "E2101": {
        "count": 12,
        "min": "b25212",
        "max": "b25223"
      },
      "E2102": {
        "count": 12,
        "min": "b25224",
        "max": "b25235"
      },
      "E2103": {
        "count": 12,
        "min": "b25236",
        "max": "b25247"
      },
      "E2104": {
        "count": 12,
        "min": "b25248",
        "max": "b25259"
      },
      "E2105": {
        "count": 12,
        "min": "b25260",
        "max": "b25271"
      },
      "E2106": {
        "count": 12,
        "min": "b25272",
        "max": "b25283"
      },
      "E2107": {
        "count": 12,
        "min": "b25284",
        "max": "b25295"
      },
      "E2108": {
        "count": 12,
        "min": "b25296",
        "max": "b25307"
      },
      "E2109": {
        "count": 12,
        "min": "b25308",
        "max": "b25319"
      },
      "E2110": {
        "count": 12,
        "min": "b25320",
        "max": "b25331"
      },
      "E2111": {
        "count": 12,
        "min": "b25332",
        "max": "b25343"
      },
      "E2112": {
        "count": 12,
        "min": "b25344",
        "max": "b25355"
      },
      "E2113": {
        "count": 12,
        "min": "b25356",
        "max": "b25367"
      },
      "E2114": {
        "count": 12,
        "min": "b25368",
        "max": "b25379"
      },
      "E2115": {
        "count": 12,
        "min": "b25380",
        "max": "b25391"
      },
      "E2116": {
        "count": 12,
        "min": "b25392",
        "max": "b25403"
      },
      "E2117": {
        "count": 12,
        "min": "b25404",
        "max": "b25415"
      },
      "E2118": {
        "count": 12,
        "min": "b25416",
        "max": "b25427"
      },
      "E2119": {
        "count": 12,
        "min": "b25428",
        "max": "b25439"
      },
      "E2120": {
        "count": 12,
        "min": "b25440",
        "max": "b25451"
      },
      "E2121": {
        "count": 12,
        "min": "b25452",
        "max": "b25463"
      },
      "E2122": {
        "count": 12,
        "min": "b25464",
        "max": "b25475"
      },
      "E2123": {
        "count": 12,
        "min": "b25476",
        "max": "b25487"
      },
      "E2124": {
        "count": 12,
        "min": "b25488",
        "max": "b25499"
      },
      "E2125": {
        "count": 12,
        "min": "b25500",
        "max": "b25511"
      },
      "E2126": {
        "count": 12,
        "min": "b25512",
        "max": "b25523"
      },
      "E2127": {
        "count": 12,
        "min": "b25524",
        "max": "b25535"
      },
      "E2128": {
        "count": 12,
        "min": "b25536",
        "max": "b25547"
      },
      "E2129": {
        "count": 12,
        "min": "b25548",
        "max": "b25559"
      },
      "E2130": {
        "count": 12,
        "min": "b25560",
        "max": "b25571"
      },
      "E2131": {
        "count": 12,
        "min": "b25572",
        "max": "b25583"
      },
      "E2132": {
        "count": 12,
        "min": "b25584",
        "max": "b25595"
      },
      "E2133": {
        "count": 12,
        "min": "b25596",
        "max": "b25607"
      },
      "E2134": {
        "count": 12,
        "min": "b25608",
        "max": "b25619"
      },
      "E2135": {
        "count": 12,
        "min": "b25620",
        "max": "b25631"
      },
      "E2136": {
        "count": 12,
        "min": "b25632",
        "max": "b25643"
      },
      "E2137": {
        "count": 12,
        "min": "b25644",
        "max": "b25655"
      },
      "E2138": {
        "count": 12,
        "min": "b25656",
        "max": "b25667"
      },
      "E2139": {
        "count": 12,
        "min": "b25668",
        "max": "b25679"
      },
      "E2140": {
        "count": 12,
        "min": "b25680",
        "max": "b25691"
      },
      "E2141": {
        "count": 12,
        "min": "b25692",
        "max": "b25703"
      },
      "E2142": {
        "count": 12,
        "min": "b25704",
        "max": "b25715"
      },
      "E2143": {
        "count": 12,
        "min": "b25716",
        "max": "b25727"
      },
      "E2144": {
        "count": 12,
        "min": "b25728",
        "max": "b25739"
      },
      "E2145": {
        "count": 12,
        "min": "b25740",
        "max": "b25751"
      },
      "E2146": {
        "count": 12,
        "min": "b25752",
        "max": "b25763"
      },
      "E2147": {
        "count": 12,
        "min": "b25764",
        "max": "b25775"
      },
      "E2148": {
        "count": 12,
        "min": "b25776",
        "max": "b25787"
      },
      "E2149": {
        "count": 12,
        "min": "b25788",
        "max": "b25799"
      },
      "E2150": {
        "count": 12,
        "min": "b25800",
        "max": "b25811"
      },
      "E2151": {
        "count": 12,
        "min": "b25812",
        "max": "b25823"
      },
      "E2152": {
        "count": 12,
        "min": "b25824",
        "max": "b25835"
      },
      "E2153": {
        "count": 12,
        "min": "b25836",
        "max": "b25847"
      },
      "E2154": {
        "count": 12,
        "min": "b25848",
        "max": "b25859"
      },
      "E2155": {
        "count": 12,
        "min": "b25860",
        "max": "b25871"
      },
      "E2156": {
        "count": 12,
        "min": "b25872",
        "max": "b25883"
      },
      "E2157": {
        "count": 12,
        "min": "b25884",
        "max": "b25895"
      },
      "E2158": {
        "count": 12,
        "min": "b25896",
        "max": "b25907"
      },
      "E2159": {
        "count": 12,
        "min": "b25908",
        "max": "b25919"
      },
      "E2160": {
        "count": 12,
        "min": "b25920",
        "max": "b25931"
      },
      "E2161": {
        "count": 12,
        "min": "b25932",
        "max": "b25943"
      },
      "E2162": {
        "count": 12,
        "min": "b25944",
        "max": "b25955"
      },
      "E2163": {
        "count": 12,
        "min": "b25956",
        "max": "b25967"
      },
      "E2164": {
        "count": 12,
        "min": "b25968",
        "max": "b25979"
      },
      "E2165": {
        "count": 12,
        "min": "b25980",
        "max": "b25991"
      },
      "E2166": {
        "count": 12,
        "min": "b25992",
        "max": "b26003"
      },
      "E2167": {
        "count": 12,
        "min": "b26004",
        "max": "b26015"
      },
      "E2168": {
        "count": 12,
        "min": "b26016",
        "max": "b26027"
      },
      "E2169": {
        "count": 12,
        "min": "b26028",
        "max": "b26039"
      },
      "E2170": {
        "count": 12,
        "min": "b26040",
        "max": "b26051"
      },
      "E2171": {
        "count": 12,
        "min": "b26052",
        "max": "b26063"
      },
      "E2172": {
        "count": 12,
        "min": "b26064",
        "max": "b26075"
      },
      "E2173": {
        "count": 12,
        "min": "b26076",
        "max": "b26087"
      },
      "E2174": {
        "count": 12,
        "min": "b26088",
        "max": "b26099"
      },
      "E2175": {
        "count": 12,
        "min": "b26100",
        "max": "b26111"
      },
      "E2176": {
        "count": 12,
        "min": "b26112",
        "max": "b26123"
      },
      "E2177": {
        "count": 12,
        "min": "b26124",
        "max": "b26135"
      },
      "E2178": {
        "count": 12,
        "min": "b26136",
        "max": "b26147"
      },
      "E2179": {
        "count": 12,
        "min": "b26148",
        "max": "b26159"
      },
      "E2180": {
        "count": 12,
        "min": "b26160",
        "max": "b26171"
      },
      "E2181": {
        "count": 12,
        "min": "b26172",
        "max": "b26183"
      },
      "E2182": {
        "count": 12,
        "min": "b26184",
        "max": "b26195"
      },
      "E2183": {
        "count": 12,
        "min": "b26196",
        "max": "b26207"
      },
      "E2184": {
        "count": 12,
        "min": "b26208",
        "max": "b26219"
      },
      "E2185": {
        "count": 12,
        "min": "b26220",
        "max": "b26231"
      },
      "E2186": {
        "count": 12,
        "min": "b26232",
        "max": "b26243"
      },
      "E2187": {
        "count": 12,
        "min": "b26244",
        "max": "b26255"
      },
      "E2188": {
        "count": 12,
        "min": "b26256",
        "max": "b26267"
      },
      "E2189": {
        "count": 12,
        "min": "b26268",
        "max": "b26279"
      },
      "E2190": {
        "count": 12,
        "min": "b26280",
        "max": "b26291"
      },
      "E2191": {
        "count": 12,
        "min": "b26292",
        "max": "b26303"
      },
      "E2192": {
        "count": 12,
        "min": "b26304",
        "max": "b26315"
      },
      "E2193": {
        "count": 12,
        "min": "b26316",
        "max": "b26327"
      },
      "E2194": {
        "count": 12,
        "min": "b26328",
        "max": "b26339"
      },
      "E2195": {
        "count": 12,
        "min": "b26340",
        "max": "b26351"
      },
      "E2196": {
        "count": 12,
        "min": "b26352",
        "max": "b26363"
      },
      "E2197": {
        "count": 12,
        "min": "b26364",
        "max": "b26375"
      },
      "E2198": {
        "count": 12,
        "min": "b26376",
        "max": "b26387"
      },
      "E2199": {
        "count": 12,
        "min": "b26388",
        "max": "b26399"
      },
      "E2200": {
        "count": 12,
        "min": "b26400",
        "max": "b26411"
      },
      "E2201": {
        "count": 12,
        "min": "b26412",
        "max": "b26423"
      },
      "E2202": {
        "count": 12,
        "min": "b26424",
        "max": "b26435"
      },
      "E2203": {
        "count": 12,
        "min": "b26436",
        "max": "b26447"
      },
      "E2204": {
        "count": 12,
        "min": "b26448",
        "max": "b26459"
      },
      "E2205": {
        "count": 12,
        "min": "b26460",
        "max": "b26471"
      },
      "E2206": {
        "count": 12,
        "min": "b26472",
        "max": "b26483"
      },
      "E2207": {
        "count": 12,
        "min": "b26484",
        "max": "b26495"
      },
      "E2208": {
        "count": 12,
        "min": "b26496",
        "max": "b26507"
      },
      "E2209": {
        "count": 12,
        "min": "b26508",
        "max": "b26519"
      },
      "E2210": {
        "count": 12,
        "min": "b26520",
        "max": "b26531"
      },
      "E2211": {
        "count": 12,
        "min": "b26532",
        "max": "b26543"
      },
      "E2212": {
        "count": 12,
        "min": "b26544",
        "max": "b26555"
      },
      "E2213": {
        "count": 12,
        "min": "b26556",
        "max": "b26567"
      },
      "E2214": {
        "count": 12,
        "min": "b26568",
        "max": "b26579"
      },
      "E2215": {
        "count": 12,
        "min": "b26580",
        "max": "b26591"
      },
      "E2216": {
        "count": 12,
        "min": "b26592",
        "max": "b26603"
      },
      "E2217": {
        "count": 12,
        "min": "b26604",
        "max": "b26615"
      },
      "E2218": {
        "count": 12,
        "min": "b26616",
        "max": "b26627"
      },
      "E2219": {
        "count": 12,
        "min": "b26628",
        "max": "b26639"
      },
      "E2220": {
        "count": 12,
        "min": "b26640",
        "max": "b26651"
      },
      "E2221": {
        "count": 12,
        "min": "b26652",
        "max": "b26663"
      },
      "E2222": {
        "count": 12,
        "min": "b26664",
        "max": "b26675"
      },
      "E2223": {
        "count": 12,
        "min": "b26676",
        "max": "b26687"
      },
      "E2224": {
        "count": 12,
        "min": "b26688",
        "max": "b26699"
      },
      "E2225": {
        "count": 12,
        "min": "b26700",
        "max": "b26711"
      },
      "E2226": {
        "count": 12,
        "min": "b26712",
        "max": "b26723"
      },
      "E2227": {
        "count": 12,
        "min": "b26724",
        "max": "b26735"
      },
      "E2228": {
        "count": 12,
        "min": "b26736",
        "max": "b26747"
      },
      "E2229": {
        "count": 12,
        "min": "b26748",
        "max": "b26759"
      },
      "E2230": {
        "count": 12,
        "min": "b26760",
        "max": "b26771"
      },
      "E2231": {
        "count": 12,
        "min": "b26772",
        "max": "b26783"
      },
      "E2232": {
        "count": 12,
        "min": "b26784",
        "max": "b26795"
      },
      "E2233": {
        "count": 12,
        "min": "b26796",
        "max": "b26807"
      },
      "E2234": {
        "count": 12,
        "min": "b26808",
        "max": "b26819"
      },
      "E2235": {
        "count": 12,
        "min": "b26820",
        "max": "b26831"
      },
      "E2236": {
        "count": 12,
        "min": "b26832",
        "max": "b26843"
      },
      "E2237": {
        "count": 12,
        "min": "b26844",
        "max": "b26855"
      },
      "E2238": {
        "count": 12,
        "min": "b26856",
        "max": "b26867"
      },
      "E2239": {
        "count": 12,
        "min": "b26868",
        "max": "b26879"
      },
      "E2240": {
        "count": 12,
        "min": "b26880",
        "max": "b26891"
      },
      "E2241": {
        "count": 12,
        "min": "b26892",
        "max": "b26903"
      },
      "E2242": {
        "count": 12,
        "min": "b26904",
        "max": "b26915"
      },
      "E2243": {
        "count": 12,
        "min": "b26916",
        "max": "b26927"
      },
      "E2244": {
        "count": 12,
        "min": "b26928",
        "max": "b26939"
      },
      "E2245": {
        "count": 12,
        "min": "b26940",
        "max": "b26951"
      },
      "E2246": {
        "count": 12,
        "min": "b26952",
        "max": "b26963"
      },
      "E2247": {
        "count": 12,
        "min": "b26964",
        "max": "b26975"
      },
      "E2248": {
        "count": 12,
        "min": "b26976",
        "max": "b26987"
      },
      "E2249": {
        "count": 12,
        "min": "b26988",
        "max": "b26999"
      },
      "E2250": {
        "count": 12,
        "min": "b27000",
        "max": "b27011"
      },
      "E2251": {
        "count": 12,
        "min": "b27012",
        "max": "b27023"
      },
      "E2252": {
        "count": 12,
        "min": "b27024",
        "max": "b27035"
      },
      "E2253": {
        "count": 12,
        "min": "b27036",
        "max": "b27047"
      },
      "E2254": {
        "count": 12,
        "min": "b27048",
        "max": "b27059"
      },
      "E2255": {
        "count": 12,
        "min": "b27060",
        "max": "b27071"
      },
      "E2256": {
        "count": 12,
        "min": "b27072",
        "max": "b27083"
      },
      "E2257": {
        "count": 12,
        "min": "b27084",
        "max": "b27095"
      },
      "E2258": {
        "count": 12,
        "min": "b27096",
        "max": "b27107"
      },
      "E2259": {
        "count": 12,
        "min": "b27108",
        "max": "b27119"
      },
      "E2260": {
        "count": 12,
        "min": "b27120",
        "max": "b27131"
      },
      "E2261": {
        "count": 12,
        "min": "b27132",
        "max": "b27143"
      },
      "E2262": {
        "count": 12,
        "min": "b27144",
        "max": "b27155"
      },
      "E2263": {
        "count": 12,
        "min": "b27156",
        "max": "b27167"
      },
      "E2264": {
        "count": 12,
        "min": "b27168",
        "max": "b27179"
      },
      "E2265": {
        "count": 12,
        "min": "b27180",
        "max": "b27191"
      },
      "E2266": {
        "count": 12,
        "min": "b27192",
        "max": "b27203"
      },
      "E2267": {
        "count": 12,
        "min": "b27204",
        "max": "b27215"
      },
      "E2268": {
        "count": 12,
        "min": "b27216",
        "max": "b27227"
      },
      "E2269": {
        "count": 12,
        "min": "b27228",
        "max": "b27239"
      },
      "E2270": {
        "count": 12,
        "min": "b27240",
        "max": "b27251"
      },
      "E2271": {
        "count": 12,
        "min": "b27252",
        "max": "b27263"
      },
      "E2272": {
        "count": 12,
        "min": "b27264",
        "max": "b27275"
      },
      "E2273": {
        "count": 12,
        "min": "b27276",
        "max": "b27287"
      },
      "E2274": {
        "count": 12,
        "min": "b27288",
        "max": "b27299"
      },
      "E2275": {
        "count": 12,
        "min": "b27300",
        "max": "b27311"
      },
      "E2276": {
        "count": 12,
        "min": "b27312",
        "max": "b27323"
      },
      "E2277": {
        "count": 12,
        "min": "b27324",
        "max": "b27335"
      },
      "E2278": {
        "count": 12,
        "min": "b27336",
        "max": "b27347"
      },
      "E2279": {
        "count": 12,
        "min": "b27348",
        "max": "b27359"
      },
      "E2280": {
        "count": 12,
        "min": "b27360",
        "max": "b27371"
      },
      "E2281": {
        "count": 12,
        "min": "b27372",
        "max": "b27383"
      },
      "E2282": {
        "count": 12,
        "min": "b27384",
        "max": "b27395"
      },
      "E2283": {
        "count": 12,
        "min": "b27396",
        "max": "b27407"
      },
      "E2284": {
        "count": 12,
        "min": "b27408",
        "max": "b27419"
      },
      "E2285": {
        "count": 12,
        "min": "b27420",
        "max": "b27431"
      },
      "E2286": {
        "count": 12,
        "min": "b27432",
        "max": "b27443"
      },
      "E2287": {
        "count": 12,
        "min": "b27444",
        "max": "b27455"
      },
      "E2288": {
        "count": 12,
        "min": "b27456",
        "max": "b27467"
      },
      "E2289": {
        "count": 12,
        "min": "b27468",
        "max": "b27479"
      },
      "E2290": {
        "count": 12,
        "min": "b27480",
        "max": "b27491"
      },
      "E2291": {
        "count": 12,
        "min": "b27492",
        "max": "b27503"
      },
      "E2292": {
        "count": 12,
        "min": "b27504",
        "max": "b27515"
      },
      "E2293": {
        "count": 12,
        "min": "b27516",
        "max": "b27527"
      },
      "E2294": {
        "count": 12,
        "min": "b27528",
        "max": "b27539"
      },
      "E2295": {
        "count": 12,
        "min": "b27540",
        "max": "b27551"
      },
      "E2296": {
        "count": 12,
        "min": "b27552",
        "max": "b27563"
      },
      "E2297": {
        "count": 12,
        "min": "b27564",
        "max": "b27575"
      },
      "E2298": {
        "count": 12,
        "min": "b27576",
        "max": "b27587"
      },
      "E2299": {
        "count": 12,
        "min": "b27588",
        "max": "b27599"
      },
      "E2300": {
        "count": 12,
        "min": "b27600",
        "max": "b27611"
      },
      "E2301": {
        "count": 12,
        "min": "b27612",
        "max": "b27623"
      },
      "E2302": {
        "count": 12,
        "min": "b27624",
        "max": "b27635"
      },
      "E2303": {
        "count": 12,
        "min": "b27636",
        "max": "b27647"
      },
      "E2304": {
        "count": 12,
        "min": "b27648",
        "max": "b27659"
      },
      "E2305": {
        "count": 12,
        "min": "b27660",
        "max": "b27671"
      },
      "E2306": {
        "count": 12,
        "min": "b27672",
        "max": "b27683"
      },
      "E2307": {
        "count": 12,
        "min": "b27684",
        "max": "b27695"
      },
      "E2308": {
        "count": 12,
        "min": "b27696",
        "max": "b27707"
      },
      "E2309": {
        "count": 12,
        "min": "b27708",
        "max": "b27719"
      },
      "E2310": {
        "count": 12,
        "min": "b27720",
        "max": "b27731"
      },
      "E2311": {
        "count": 12,
        "min": "b27732",
        "max": "b27743"
      },
      "E2312": {
        "count": 12,
        "min": "b27744",
        "max": "b27755"
      },
      "E2313": {
        "count": 12,
        "min": "b27756",
        "max": "b27767"
      },
      "E2314": {
        "count": 12,
        "min": "b27768",
        "max": "b27779"
      },
      "E2315": {
        "count": 12,
        "min": "b27780",
        "max": "b27791"
      },
      "E2316": {
        "count": 12,
        "min": "b27792",
        "max": "b27803"
      },
      "E2317": {
        "count": 12,
        "min": "b27804",
        "max": "b27815"
      },
      "E2318": {
        "count": 12,
        "min": "b27816",
        "max": "b27827"
      },
      "E2319": {
        "count": 12,
        "min": "b27828",
        "max": "b27839"
      },
      "E2320": {
        "count": 12,
        "min": "b27840",
        "max": "b27851"
      },
      "E2321": {
        "count": 12,
        "min": "b27852",
        "max": "b27863"
      },
      "E2322": {
        "count": 12,
        "min": "b27864",
        "max": "b27875"
      },
      "E2323": {
        "count": 12,
        "min": "b27876",
        "max": "b27887"
      },
      "E2324": {
        "count": 12,
        "min": "b27888",
        "max": "b27899"
      },
      "E2325": {
        "count": 12,
        "min": "b27900",
        "max": "b27911"
      },
      "E2326": {
        "count": 12,
        "min": "b27912",
        "max": "b27923"
      },
      "E2327": {
        "count": 12,
        "min": "b27924",
        "max": "b27935"
      },
      "E2328": {
        "count": 12,
        "min": "b27936",
        "max": "b27947"
      },
      "E2329": {
        "count": 12,
        "min": "b27948",
        "max": "b27959"
      },
      "E2330": {
        "count": 12,
        "min": "b27960",
        "max": "b27971"
      },
      "E2331": {
        "count": 12,
        "min": "b27972",
        "max": "b27983"
      },
      "E2332": {
        "count": 12,
        "min": "b27984",
        "max": "b27995"
      },
      "E2333": {
        "count": 12,
        "min": "b27996",
        "max": "b28007"
      },
      "E2334": {
        "count": 12,
        "min": "b28008",
        "max": "b28019"
      },
      "E2335": {
        "count": 12,
        "min": "b28020",
        "max": "b28031"
      },
      "E2336": {
        "count": 12,
        "min": "b28032",
        "max": "b28043"
      },
      "E2337": {
        "count": 12,
        "min": "b28044",
        "max": "b28055"
      },
      "E2338": {
        "count": 12,
        "min": "b28056",
        "max": "b28067"
      },
      "E2339": {
        "count": 12,
        "min": "b28068",
        "max": "b28079"
      },
      "E2340": {
        "count": 12,
        "min": "b28080",
        "max": "b28091"
      },
      "E2341": {
        "count": 12,
        "min": "b28092",
        "max": "b28103"
      },
      "E2342": {
        "count": 12,
        "min": "b28104",
        "max": "b28115"
      },
      "E2343": {
        "count": 12,
        "min": "b28116",
        "max": "b28127"
      },
      "E2344": {
        "count": 12,
        "min": "b28128",
        "max": "b28139"
      },
      "E2345": {
        "count": 12,
        "min": "b28140",
        "max": "b28151"
      },
      "E2346": {
        "count": 12,
        "min": "b28152",
        "max": "b28163"
      },
      "E2347": {
        "count": 12,
        "min": "b28164",
        "max": "b28175"
      },
      "E2348": {
        "count": 12,
        "min": "b28176",
        "max": "b28187"
      },
      "E2349": {
        "count": 12,
        "min": "b28188",
        "max": "b28199"
      },
      "E2350": {
        "count": 12,
        "min": "b28200",
        "max": "b28211"
      },
      "E2351": {
        "count": 12,
        "min": "b28212",
        "max": "b28223"
      },
      "E2352": {
        "count": 12,
        "min": "b28224",
        "max": "b28235"
      },
      "E2353": {
        "count": 12,
        "min": "b28236",
        "max": "b28247"
      },
      "E2354": {
        "count": 12,
        "min": "b28248",
        "max": "b28259"
      },
      "E2355": {
        "count": 12,
        "min": "b28260",
        "max": "b28271"
      },
      "E2356": {
        "count": 12,
        "min": "b28272",
        "max": "b28283"
      },
      "E2357": {
        "count": 12,
        "min": "b28284",
        "max": "b28295"
      },
      "E2358": {
        "count": 12,
        "min": "b28296",
        "max": "b28307"
      },
      "E2359": {
        "count": 12,
        "min": "b28308",
        "max": "b28319"
      },
      "E2360": {
        "count": 12,
        "min": "b28320",
        "max": "b28331"
      },
      "E2361": {
        "count": 12,
        "min": "b28332",
        "max": "b28343"
      },
      "E2362": {
        "count": 12,
        "min": "b28344",
        "max": "b28355"
      },
      "E2363": {
        "count": 12,
        "min": "b28356",
        "max": "b28367"
      },
      "E2364": {
        "count": 12,
        "min": "b28368",
        "max": "b28379"
      },
      "E2365": {
        "count": 12,
        "min": "b28380",
        "max": "b28391"
      },
      "E2366": {
        "count": 12,
        "min": "b28392",
        "max": "b28403"
      },
      "E2367": {
        "count": 12,
        "min": "b28404",
        "max": "b28415"
      },
      "E2368": {
        "count": 12,
        "min": "b28416",
        "max": "b28427"
      },
      "E2369": {
        "count": 12,
        "min": "b28428",
        "max": "b28439"
      },
      "E2370": {
        "count": 12,
        "min": "b28440",
        "max": "b28451"
      },
      "E2371": {
        "count": 12,
        "min": "b28452",
        "max": "b28463"
      },
      "E2372": {
        "count": 12,
        "min": "b28464",
        "max": "b28475"
      },
      "E2373": {
        "count": 12,
        "min": "b28476",
        "max": "b28487"
      },
      "E2374": {
        "count": 12,
        "min": "b28488",
        "max": "b28499"
      },
      "E2375": {
        "count": 12,
        "min": "b28500",
        "max": "b28511"
      },
      "E2376": {
        "count": 12,
        "min": "b28512",
        "max": "b28523"
      },
      "E2377": {
        "count": 12,
        "min": "b28524",
        "max": "b28535"
      },
      "E2378": {
        "count": 12,
        "min": "b28536",
        "max": "b28547"
      },
      "E2379": {
        "count": 12,
        "min": "b28548",
        "max": "b28559"
      },
      "E2380": {
        "count": 12,
        "min": "b28560",
        "max": "b28571"
      },
      "E2381": {
        "count": 12,
        "min": "b28572",
        "max": "b28583"
      },
      "E2382": {
        "count": 12,
        "min": "b28584",
        "max": "b28595"
      },
      "E2383": {
        "count": 12,
        "min": "b28596",
        "max": "b28607"
      },
      "E2384": {
        "count": 12,
        "min": "b28608",
        "max": "b28619"
      },
      "E2385": {
        "count": 12,
        "min": "b28620",
        "max": "b28631"
      },
      "E2386": {
        "count": 12,
        "min": "b28632",
        "max": "b28643"
      },
      "E2387": {
        "count": 12,
        "min": "b28644",
        "max": "b28655"
      },
      "E2388": {
        "count": 12,
        "min": "b28656",
        "max": "b28667"
      },
      "E2389": {
        "count": 12,
        "min": "b28668",
        "max": "b28679"
      },
      "E2390": {
        "count": 12,
        "min": "b28680",
        "max": "b28691"
      },
      "E2391": {
        "count": 12,
        "min": "b28692",
        "max": "b28703"
      },
      "E2392": {
        "count": 12,
        "min": "b28704",
        "max": "b28715"
      },
      "E2393": {
        "count": 12,
        "min": "b28716",
        "max": "b28727"
      },
      "E2394": {
        "count": 12,
        "min": "b28728",
        "max": "b28739"
      },
      "E2395": {
        "count": 12,
        "min": "b28740",
        "max": "b28751"
      },
      "E2396": {
        "count": 12,
        "min": "b28752",
        "max": "b28763"
      },
      "E2397": {
        "count": 12,
        "min": "b28764",
        "max": "b28775"
      },
      "E2398": {
        "count": 12,
        "min": "b28776",
        "max": "b28787"
      },
      "E2399": {
        "count": 12,
        "min": "b28788",
        "max": "b28799"
      },
      "E2400": {
        "count": 12,
        "min": "b28800",
        "max": "b28811"
      },
      "E2401": {
        "count": 12,
        "min": "b28812",
        "max": "b28823"
      },
      "E2402": {
        "count": 12,
        "min": "b28824",
        "max": "b28835"
      },
      "E2403": {
        "count": 12,
        "min": "b28836",
        "max": "b28847"
      },
      "E2404": {
        "count": 12,
        "min": "b28848",
        "max": "b28859"
      },
      "E2405": {
        "count": 12,
        "min": "b28860",
        "max": "b28871"
      },
      "E2406": {
        "count": 12,
        "min": "b28872",
        "max": "b28883"
      },
      "E2407": {
        "count": 12,
        "min": "b28884",
        "max": "b28895"
      },
      "E2408": {
        "count": 12,
        "min": "b28896",
        "max": "b28907"
      },
      "E2409": {
        "count": 12,
        "min": "b28908",
        "max": "b28919"
      },
      "E2410": {
        "count": 12,
        "min": "b28920",
        "max": "b28931"
      },
      "E2411": {
        "count": 12,
        "min": "b28932",
        "max": "b28943"
      },
      "E2412": {
        "count": 12,
        "min": "b28944",
        "max": "b28955"
      },
      "E2413": {
        "count": 12,
        "min": "b28956",
        "max": "b28967"
      },
      "E2414": {
        "count": 12,
        "min": "b28968",
        "max": "b28979"
      },
      "E2415": {
        "count": 12,
        "min": "b28980",
        "max": "b28991"
      },
      "E2416": {
        "count": 12,
        "min": "b28992",
        "max": "b29003"
      },
      "E2417": {
        "count": 12,
        "min": "b29004",
        "max": "b29015"
      },
      "E2418": {
        "count": 12,
        "min": "b29016",
        "max": "b29027"
      },
      "E2419": {
        "count": 12,
        "min": "b29028",
        "max": "b29039"
      },
      "E2420": {
        "count": 12,
        "min": "b29040",
        "max": "b29051"
      },
      "E2421": {
        "count": 12,
        "min": "b29052",
        "max": "b29063"
      },
      "E2422": {
        "count": 12,
        "min": "b29064",
        "max": "b29075"
      },
      "E2423": {
        "count": 12,
        "min": "b29076",
        "max": "b29087"
      },
      "E2424": {
        "count": 12,
        "min": "b29088",
        "max": "b29099"
      },
      "E2425": {
        "count": 12,
        "min": "b29100",
        "max": "b29111"
      },
      "E2426": {
        "count": 12,
        "min": "b29112",
        "max": "b29123"
      },
      "E2427": {
        "count": 12,
        "min": "b29124",
        "max": "b29135"
      },
      "E2428": {
        "count": 12,
        "min": "b29136",
        "max": "b29147"
      },
      "E2429": {
        "count": 12,
        "min": "b29148",
        "max": "b29159"
      },
      "E2430": {
        "count": 12,
        "min": "b29160",
        "max": "b29171"
      },
      "E2431": {
        "count": 12,
        "min": "b29172",
        "max": "b29183"
      },
      "E2432": {
        "count": 12,
        "min": "b29184",
        "max": "b29195"
      },
      "E2433": {
        "count": 12,
        "min": "b29196",
        "max": "b29207"
      },
      "E2434": {
        "count": 12,
        "min": "b29208",
        "max": "b29219"
      },
      "E2435": {
        "count": 12,
        "min": "b29220",
        "max": "b29231"
      },
      "E2436": {
        "count": 12,
        "min": "b29232",
        "max": "b29243"
      },
      "E2437": {
        "count": 12,
        "min": "b29244",
        "max": "b29255"
      },
      "E2438": {
        "count": 12,
        "min": "b29256",
        "max": "b29267"
      },
      "E2439": {
        "count": 12,
        "min": "b29268",
        "max": "b29279"
      },
      "E2440": {
        "count": 12,
        "min": "b29280",
        "max": "b29291"
      },
      "E2441": {
        "count": 12,
        "min": "b29292",
        "max": "b29303"
      },
      "E2442": {
        "count": 12,
        "min": "b29304",
        "max": "b29315"
      },
      "E2443": {
        "count": 12,
        "min": "b29316",
        "max": "b29327"
      },
      "E2444": {
        "count": 12,
        "min": "b29328",
        "max": "b29339"
      },
      "E2445": {
        "count": 12,
        "min": "b29340",
        "max": "b29351"
      },
      "E2446": {
        "count": 12,
        "min": "b29352",
        "max": "b29363"
      },
      "E2447": {
        "count": 12,
        "min": "b29364",
        "max": "b29375"
      },
      "E2448": {
        "count": 12,
        "min": "b29376",
        "max": "b29387"
      },
      "E2449": {
        "count": 12,
        "min": "b29388",
        "max": "b29399"
      },
      "E2450": {
        "count": 12,
        "min": "b29400",
        "max": "b29411"
      },
      "E2451": {
        "count": 12,
        "min": "b29412",
        "max": "b29423"
      },
      "E2452": {
        "count": 12,
        "min": "b29424",
        "max": "b29435"
      },
      "E2453": {
        "count": 12,
        "min": "b29436",
        "max": "b29447"
      },
      "E2454": {
        "count": 12,
        "min": "b29448",
        "max": "b29459"
      },
      "E2455": {
        "count": 12,
        "min": "b29460",
        "max": "b29471"
      },
      "E2456": {
        "count": 12,
        "min": "b29472",
        "max": "b29483"
      },
      "E2457": {
        "count": 12,
        "min": "b29484",
        "max": "b29495"
      },
      "E2458": {
        "count": 12,
        "min": "b29496",
        "max": "b29507"
      },
      "E2459": {
        "count": 12,
        "min": "b29508",
        "max": "b29519"
      },
      "E2460": {
        "count": 12,
        "min": "b29520",
        "max": "b29531"
      },
      "E2461": {
        "count": 12,
        "min": "b29532",
        "max": "b29543"
      },
      "E2462": {
        "count": 12,
        "min": "b29544",
        "max": "b29555"
      },
      "E2463": {
        "count": 12,
        "min": "b29556",
        "max": "b29567"
      },
      "E2464": {
        "count": 12,
        "min": "b29568",
        "max": "b29579"
      },
      "E2465": {
        "count": 12,
        "min": "b29580",
        "max": "b29591"
      },
      "E2466": {
        "count": 12,
        "min": "b29592",
        "max": "b29603"
      },
      "E2467": {
        "count": 12,
        "min": "b29604",
        "max": "b29615"
      },
      "E2468": {
        "count": 12,
        "min": "b29616",
        "max": "b29627"
      },
      "E2469": {
        "count": 12,
        "min": "b29628",
        "max": "b29639"
      },
      "E2470": {
        "count": 12,
        "min": "b29640",
        "max": "b29651"
      },
      "E2471": {
        "count": 12,
        "min": "b29652",
        "max": "b29663"
      },
      "E2472": {
        "count": 12,
        "min": "b29664",
        "max": "b29675"
      },
      "E2473": {
        "count": 12,
        "min": "b29676",
        "max": "b29687"
      },
      "E2474": {
        "count": 12,
        "min": "b29688",
        "max": "b29699"
      },
      "E2475": {
        "count": 12,
        "min": "b29700",
        "max": "b29711"
      },
      "E2476": {
        "count": 12,
        "min": "b29712",
        "max": "b29723"
      },
      "E2477": {
        "count": 12,
        "min": "b29724",
        "max": "b29735"
      },
      "E2478": {
        "count": 12,
        "min": "b29736",
        "max": "b29747"
      },
      "E2479": {
        "count": 12,
        "min": "b29748",
        "max": "b29759"
      },
      "E2480": {
        "count": 12,
        "min": "b29760",
        "max": "b29771"
      },
      "E2481": {
        "count": 12,
        "min": "b29772",
        "max": "b29783"
      },
      "E2482": {
        "count": 12,
        "min": "b29784",
        "max": "b29795"
      },
      "E2483": {
        "count": 12,
        "min": "b29796",
        "max": "b29807"
      },
      "E2484": {
        "count": 12,
        "min": "b29808",
        "max": "b29819"
      },
      "E2485": {
        "count": 12,
        "min": "b29820",
        "max": "b29831"
      },
      "E2486": {
        "count": 12,
        "min": "b29832",
        "max": "b29843"
      },
      "E2487": {
        "count": 12,
        "min": "b29844",
        "max": "b29855"
      },
      "E2488": {
        "count": 12,
        "min": "b29856",
        "max": "b29867"
      },
      "E2489": {
        "count": 12,
        "min": "b29868",
        "max": "b29879"
      },
      "E2490": {
        "count": 12,
        "min": "b29880",
        "max": "b29891"
      },
      "E2491": {
        "count": 12,
        "min": "b29892",
        "max": "b29903"
      },
      "E2492": {
        "count": 12,
        "min": "b29904",
        "max": "b29915"
      },
      "E2493": {
        "count": 12,
        "min": "b29916",
        "max": "b29927"
      },
      "E2494": {
        "count": 12,
        "min": "b29928",
        "max": "b29939"
      },
      "E2495": {
        "count": 12,
        "min": "b29940",
        "max": "b29951"
      },
      "E2496": {
        "count": 12,
        "min": "b29952",
        "max": "b29963"
      },
      "E2497": {
        "count": 12,
        "min": "b29964",
        "max": "b29975"
      },
      "E2498": {
        "count": 12,
        "min": "b29976",
        "max": "b29987"
      },
      "E2499": {
        "count": 12,
        "min": "b29988",
        "max": "b29999"
      },
      "E2500": {
        "count": 12,
        "min": "b30000",
        "max": "b30011"
      },
      "E2501": {
        "count": 12,
        "min": "b30012",
        "max": "b30023"
      },
      "E2502": {
        "count": 12,
        "min": "b30024",
        "max": "b30035"
      },
      "E2503": {
        "count": 12,
        "min": "b30036",
        "max": "b30047"
      },
      "E2504": {
        "count": 12,
        "min": "b30048",
        "max": "b30059"
      },
      "E2505": {
        "count": 12,
        "min": "b30060",
        "max": "b30071"
      },
      "E2506": {
        "count": 12,
        "min": "b30072",
        "max": "b30083"
      },
      "E2507": {
        "count": 12,
        "min": "b30084",
        "max": "b30095"
      },
      "E2508": {
        "count": 12,
        "min": "b30096",
        "max": "b30107"
      },
      "E2509": {
        "count": 12,
        "min": "b30108",
        "max": "b30119"
      },
      "E2510": {
        "count": 12,
        "min": "b30120",
        "max": "b30131"
      },
      "E2511": {
        "count": 12,
        "min": "b30132",
        "max": "b30143"
      },
      "E2512": {
        "count": 12,
        "min": "b30144",
        "max": "b30155"
      },
      "E2513": {
        "count": 12,
        "min": "b30156",
        "max": "b30167"
      },
      "E2514": {
        "count": 12,
        "min": "b30168",
        "max": "b30179"
      },
      "E2515": {
        "count": 12,
        "min": "b30180",
        "max": "b30191"
      },
      "E2516": {
        "count": 12,
        "min": "b30192",
        "max": "b30203"
      },
      "E2517": {
        "count": 12,
        "min": "b30204",
        "max": "b30215"
      },
      "E2518": {
        "count": 12,
        "min": "b30216",
        "max": "b30227"
      },
      "E2519": {
        "count": 12,
        "min": "b30228",
        "max": "b30239"
      },
      "E2520": {
        "count": 12,
        "min": "b30240",
        "max": "b30251"
      },
      "E2521": {
        "count": 12,
        "min": "b30252",
        "max": "b30263"
      },
      "E2522": {
        "count": 12,
        "min": "b30264",
        "max": "b30275"
      },
      "E2523": {
        "count": 12,
        "min": "b30276",
        "max": "b30287"
      },
      "E2524": {
        "count": 12,
        "min": "b30288",
        "max": "b30299"
      },
      "E2525": {
        "count": 12,
        "min": "b30300",
        "max": "b30311"
      },
      "E2526": {
        "count": 12,
        "min": "b30312",
        "max": "b30323"
      },
      "E2527": {
        "count": 12,
        "min": "b30324",
        "max": "b30335"
      },
      "E2528": {
        "count": 12,
        "min": "b30336",
        "max": "b30347"
      },
      "E2529": {
        "count": 12,
        "min": "b30348",
        "max": "b30359"
      },
      "E2530": {
        "count": 12,
        "min": "b30360",
        "max": "b30371"
      },
      "E2531": {
        "count": 12,
        "min": "b30372",
        "max": "b30383"
      },
      "E2532": {
        "count": 12,
        "min": "b30384",
        "max": "b30395"
      },
      "E2533": {
        "count": 12,
        "min": "b30396",
        "max": "b30407"
      },
      "E2534": {
        "count": 12,
        "min": "b30408",
        "max": "b30419"
      },
      "E2535": {
        "count": 12,
        "min": "b30420",
        "max": "b30431"
      },
      "E2536": {
        "count": 12,
        "min": "b30432",
        "max": "b30443"
      },
      "E2537": {
        "count": 12,
        "min": "b30444",
        "max": "b30455"
      },
      "E2538": {
        "count": 12,
        "min": "b30456",
        "max": "b30467"
      },
      "E2539": {
        "count": 12,
        "min": "b30468",
        "max": "b30479"
      },
      "E2540": {
        "count": 12,
        "min": "b30480",
        "max": "b30491"
      },
      "E2541": {
        "count": 12,
        "min": "b30492",
        "max": "b30503"
      },
      "E2542": {
        "count": 12,
        "min": "b30504",
        "max": "b30515"
      },
      "E2543": {
        "count": 12,
        "min": "b30516",
        "max": "b30527"
      },
      "E2544": {
        "count": 12,
        "min": "b30528",
        "max": "b30539"
      },
      "E2545": {
        "count": 12,
        "min": "b30540",
        "max": "b30551"
      },
      "E2546": {
        "count": 12,
        "min": "b30552",
        "max": "b30563"
      },
      "E2547": {
        "count": 12,
        "min": "b30564",
        "max": "b30575"
      },
      "E2548": {
        "count": 12,
        "min": "b30576",
        "max": "b30587"
      },
      "E2549": {
        "count": 12,
        "min": "b30588",
        "max": "b30599"
      },
      "E2550": {
        "count": 12,
        "min": "b30600",
        "max": "b30611"
      },
      "E2551": {
        "count": 12,
        "min": "b30612",
        "max": "b30623"
      },
      "E2552": {
        "count": 12,
        "min": "b30624",
        "max": "b30635"
      },
      "E2553": {
        "count": 12,
        "min": "b30636",
        "max": "b30647"
      },
      "E2554": {
        "count": 12,
        "min": "b30648",
        "max": "b30659"
      },
      "E2555": {
        "count": 12,
        "min": "b30660",
        "max": "b30671"
      },
      "E2556": {
        "count": 12,
        "min": "b30672",
        "max": "b30683"
      },
      "E2557": {
        "count": 12,
        "min": "b30684",
        "max": "b30695"
      },
      "E2558": {
        "count": 12,
        "min": "b30696",
        "max": "b30707"
      },
      "E2559": {
        "count": 12,
        "min": "b30708",
        "max": "b30719"
      },
      "E2560": {
        "count": 12,
        "min": "b30720",
        "max": "b30731"
      },
      "E2561": {
        "count": 12,
        "min": "b30732",
        "max": "b30743"
      },
      "E2562": {
        "count": 12,
        "min": "b30744",
        "max": "b30755"
      },
      "E2563": {
        "count": 12,
        "min": "b30756",
        "max": "b30767"
      },
      "E2564": {
        "count": 12,
        "min": "b30768",
        "max": "b30779"
      },
      "E2565": {
        "count": 12,
        "min": "b30780",
        "max": "b30791"
      },
      "E2566": {
        "count": 12,
        "min": "b30792",
        "max": "b30803"
      },
      "E2567": {
        "count": 12,
        "min": "b30804",
        "max": "b30815"
      },
      "E2568": {
        "count": 12,
        "min": "b30816",
        "max": "b30827"
      },
      "E2569": {
        "count": 12,
        "min": "b30828",
        "max": "b30839"
      },
      "E2570": {
        "count": 12,
        "min": "b30840",
        "max": "b30851"
      },
      "E2571": {
        "count": 12,
        "min": "b30852",
        "max": "b30863"
      },
      "E2572": {
        "count": 12,
        "min": "b30864",
        "max": "b30875"
      },
      "E2573": {
        "count": 12,
        "min": "b30876",
        "max": "b30887"
      },
      "E2574": {
        "count": 12,
        "min": "b30888",
        "max": "b30899"
      },
      "E2575": {
        "count": 12,
        "min": "b30900",
        "max": "b30911"
      },
      "E2576": {
        "count": 12,
        "min": "b30912",
        "max": "b30923"
      },
      "E2577": {
        "count": 12,
        "min": "b30924",
        "max": "b30935"
      },
      "E2578": {
        "count": 12,
        "min": "b30936",
        "max": "b30947"
      },
      "E2579": {
        "count": 12,
        "min": "b30948",
        "max": "b30959"
      },
      "E2580": {
        "count": 12,
        "min": "b30960",
        "max": "b30971"
      },
      "E2581": {
        "count": 12,
        "min": "b30972",
        "max": "b30983"
      },
      "E2582": {
        "count": 12,
        "min": "b30984",
        "max": "b30995"
      },
      "E2583": {
        "count": 12,
        "min": "b30996",
        "max": "b31007"
      },
      "E2584": {
        "count": 12,
        "min": "b31008",
        "max": "b31019"
      },
      "E2585": {
        "count": 12,
        "min": "b31020",
        "max": "b31031"
      },
      "E2586": {
        "count": 12,
        "min": "b31032",
        "max": "b31043"
      },
      "E2587": {
        "count": 12,
        "min": "b31044",
        "max": "b31055"
      },
      "E2588": {
        "count": 12,
        "min": "b31056",
        "max": "b31067"
      },
      "E2589": {
        "count": 12,
        "min": "b31068",
        "max": "b31079"
      },
      "E2590": {
        "count": 12,
        "min": "b31080",
        "max": "b31091"
      },
      "E2591": {
        "count": 12,
        "min": "b31092",
        "max": "b31103"
      },
      "E2592": {
        "count": 12,
        "min": "b31104",
        "max": "b31115"
      },
      "E2593": {
        "count": 12,
        "min": "b31116",
        "max": "b31127"
      },
      "E2594": {
        "count": 12,
        "min": "b31128",
        "max": "b31139"
      },
      "E2595": {
        "count": 12,
        "min": "b31140",
        "max": "b31151"
      },
      "E2596": {
        "count": 12,
        "min": "b31152",
        "max": "b31163"
      },
      "E2597": {
        "count": 12,
        "min": "b31164",
        "max": "b31175"
      },
      "E2598": {
        "count": 12,
        "min": "b31176",
        "max": "b31187"
      },
      "E2599": {
        "count": 12,
        "min": "b31188",
        "max": "b31199"
      },
      "E2600": {
        "count": 12,
        "min": "b31200",
        "max": "b31211"
      },
      "E2601": {
        "count": 12,
        "min": "b31212",
        "max": "b31223"
      },
      "E2602": {
        "count": 12,
        "min": "b31224",
        "max": "b31235"
      },
      "E2603": {
        "count": 12,
        "min": "b31236",
        "max": "b31247"
      },
      "E2604": {
        "count": 12,
        "min": "b31248",
        "max": "b31259"
      },
      "E2605": {
        "count": 12,
        "min": "b31260",
        "max": "b31271"
      },
      "E2606": {
        "count": 12,
        "min": "b31272",
        "max": "b31283"
      },
      "E2607": {
        "count": 12,
        "min": "b31284",
        "max": "b31295"
      },
      "E2608": {
        "count": 12,
        "min": "b31296",
        "max": "b31307"
      },
      "E2609": {
        "count": 12,
        "min": "b31308",
        "max": "b31319"
      },
      "E2610": {
        "count": 12,
        "min": "b31320",
        "max": "b31331"
      },
      "E2611": {
        "count": 12,
        "min": "b31332",
        "max": "b31343"
      },
      "E2612": {
        "count": 12,
        "min": "b31344",
        "max": "b31355"
      },
      "E2613": {
        "count": 12,
        "min": "b31356",
        "max": "b31367"
      },
      "E2614": {
        "count": 12,
        "min": "b31368",
        "max": "b31379"
      },
      "E2615": {
        "count": 12,
        "min": "b31380",
        "max": "b31391"
      },
      "E2616": {
        "count": 12,
        "min": "b31392",
        "max": "b31403"
      },
      "E2617": {
        "count": 12,
        "min": "b31404",
        "max": "b31415"
      },
      "E2618": {
        "count": 12,
        "min": "b31416",
        "max": "b31427"
      },
      "E2619": {
        "count": 12,
        "min": "b31428",
        "max": "b31439"
      },
      "E2620": {
        "count": 12,
        "min": "b31440",
        "max": "b31451"
      },
      "E2621": {
        "count": 12,
        "min": "b31452",
        "max": "b31463"
      },
      "E2622": {
        "count": 12,
        "min": "b31464",
        "max": "b31475"
      },
      "E2623": {
        "count": 12,
        "min": "b31476",
        "max": "b31487"
      },
      "E2624": {
        "count": 12,
        "min": "b31488",
        "max": "b31499"
      },
      "E2625": {
        "count": 12,
        "min": "b31500",
        "max": "b31511"
      },
      "E2626": {
        "count": 12,
        "min": "b31512",
        "max": "b31523"
      },
      "E2627": {
        "count": 12,
        "min": "b31524",
        "max": "b31535"
      },
      "E2628": {
        "count": 12,
        "min": "b31536",
        "max": "b31547"
      },
      "E2629": {
        "count": 12,
        "min": "b31548",
        "max": "b31559"
      },
      "E2630": {
        "count": 12,
        "min": "b31560",
        "max": "b31571"
      },
      "E2631": {
        "count": 12,
        "min": "b31572",
        "max": "b31583"
      },
      "E2632": {
        "count": 12,
        "min": "b31584",
        "max": "b31595"
      },
      "E2633": {
        "count": 12,
        "min": "b31596",
        "max": "b31607"
      },
      "E2634": {
        "count": 12,
        "min": "b31608",
        "max": "b31619"
      },
      "E2635": {
        "count": 12,
        "min": "b31620",
        "max": "b31631"
      },
      "E2636": {
        "count": 12,
        "min": "b31632",
        "max": "b31643"
      },
      "E2637": {
        "count": 12,
        "min": "b31644",
        "max": "b31655"
      },
      "E2638": {
        "count": 12,
        "min": "b31656",
        "max": "b31667"
      },
      "E2639": {
        "count": 12,
        "min": "b31668",
        "max": "b31679"
      },
      "E2640": {
        "count": 12,
        "min": "b31680",
        "max": "b31691"
      },
      "E2641": {
        "count": 12,
        "min": "b31692",
        "max": "b31703"
      },
      "E2642": {
        "count": 12,
        "min": "b31704",
        "max": "b31715"
      },
      "E2643": {
        "count": 12,
        "min": "b31716",
        "max": "b31727"
      },
      "E2644": {
        "count": 12,
        "min": "b31728",
        "max": "b31739"
      },
      "E2645": {
        "count": 12,
        "min": "b31740",
        "max": "b31751"
      },
      "E2646": {
        "count": 12,
        "min": "b31752",
        "max": "b31763"
      },
      "E2647": {
        "count": 12,
        "min": "b31764",
        "max": "b31775"
      },
      "E2648": {
        "count": 12,
        "min": "b31776",
        "max": "b31787"
      },
      "E2649": {
        "count": 12,
        "min": "b31788",
        "max": "b31799"
      },
      "E2650": {
        "count": 12,
        "min": "b31800",
        "max": "b31811"
      },
      "E2651": {
        "count": 12,
        "min": "b31812",
        "max": "b31823"
      },
      "E2652": {
        "count": 12,
        "min": "b31824",
        "max": "b31835"
      },
      "E2653": {
        "count": 12,
        "min": "b31836",
        "max": "b31847"
      },
      "E2654": {
        "count": 12,
        "min": "b31848",
        "max": "b31859"
      },
      "E2655": {
        "count": 12,
        "min": "b31860",
        "max": "b31871"
      },
      "E2656": {
        "count": 12,
        "min": "b31872",
        "max": "b31883"
      },
      "E2657": {
        "count": 12,
        "min": "b31884",
        "max": "b31895"
      },
      "E2658": {
        "count": 12,
        "min": "b31896",
        "max": "b31907"
      },
      "E2659": {
        "count": 12,
        "min": "b31908",
        "max": "b31919"
      },
      "E2660": {
        "count": 12,
        "min": "b31920",
        "max": "b31931"
      },
      "E2661": {
        "count": 12,
        "min": "b31932",
        "max": "b31943"
      },
      "E2662": {
        "count": 12,
        "min": "b31944",
        "max": "b31955"
      },
      "E2663": {
        "count": 12,
        "min": "b31956",
        "max": "b31967"
      },
      "E2664": {
        "count": 12,
        "min": "b31968",
        "max": "b31979"
      },
      "E2665": {
        "count": 12,
        "min": "b31980",
        "max": "b31991"
      },
      "E2666": {
        "count": 12,
        "min": "b31992",
        "max": "b32003"
      },
      "E2667": {
        "count": 12,
        "min": "b32004",
        "max": "b32015"
      },
      "E2668": {
        "count": 12,
        "min": "b32016",
        "max": "b32027"
      },
      "E2669": {
        "count": 12,
        "min": "b32028",
        "max": "b32039"
      },
      "E2670": {
        "count": 12,
        "min": "b32040",
        "max": "b32051"
      },
      "E2671": {
        "count": 12,
        "min": "b32052",
        "max": "b32063"
      },
      "E2672": {
        "count": 12,
        "min": "b32064",
        "max": "b32075"
      },
      "E2673": {
        "count": 12,
        "min": "b32076",
        "max": "b32087"
      },
      "E2674": {
        "count": 12,
        "min": "b32088",
        "max": "b32099"
      },
      "E2675": {
        "count": 12,
        "min": "b32100",
        "max": "b32111"
      },
      "E2676": {
        "count": 12,
        "min": "b32112",
        "max": "b32123"
      },
      "E2677": {
        "count": 12,
        "min": "b32124",
        "max": "b32135"
      },
      "E2678": {
        "count": 12,
        "min": "b32136",
        "max": "b32147"
      },
      "E2679": {
        "count": 12,
        "min": "b32148",
        "max": "b32159"
      },
      "E2680": {
        "count": 12,
        "min": "b32160",
        "max": "b32171"
      },
      "E2681": {
        "count": 12,
        "min": "b32172",
        "max": "b32183"
      },
      "E2682": {
        "count": 12,
        "min": "b32184",
        "max": "b32195"
      },
      "E2683": {
        "count": 12,
        "min": "b32196",
        "max": "b32207"
      },
      "E2684": {
        "count": 12,
        "min": "b32208",
        "max": "b32219"
      },
      "E2685": {
        "count": 12,
        "min": "b32220",
        "max": "b32231"
      },
      "E2686": {
        "count": 12,
        "min": "b32232",
        "max": "b32243"
      },
      "E2687": {
        "count": 12,
        "min": "b32244",
        "max": "b32255"
      },
      "E2688": {
        "count": 12,
        "min": "b32256",
        "max": "b32267"
      },
      "E2689": {
        "count": 12,
        "min": "b32268",
        "max": "b32279"
      },
      "E2690": {
        "count": 12,
        "min": "b32280",
        "max": "b32291"
      },
      "E2691": {
        "count": 12,
        "min": "b32292",
        "max": "b32303"
      },
      "E2692": {
        "count": 12,
        "min": "b32304",
        "max": "b32315"
      },
      "E2693": {
        "count": 12,
        "min": "b32316",
        "max": "b32327"
      },
      "E2694": {
        "count": 12,
        "min": "b32328",
        "max": "b32339"
      },
      "E2695": {
        "count": 12,
        "min": "b32340",
        "max": "b32351"
      },
      "E2696": {
        "count": 12,
        "min": "b32352",
        "max": "b32363"
      },
      "E2697": {
        "count": 12,
        "min": "b32364",
        "max": "b32375"
      },
      "E2698": {
        "count": 12,
        "min": "b32376",
        "max": "b32387"
      },
      "E2699": {
        "count": 12,
        "min": "b32388",
        "max": "b32399"
      },
      "E2700": {
        "count": 12,
        "min": "b32400",
        "max": "b32411"
      },
      "E2701": {
        "count": 12,
        "min": "b32412",
        "max": "b32423"
      },
      "E2702": {
        "count": 12,
        "min": "b32424",
        "max": "b32435"
      },
      "E2703": {
        "count": 12,
        "min": "b32436",
        "max": "b32447"
      },
      "E2704": {
        "count": 12,
        "min": "b32448",
        "max": "b32459"
      },
      "E2705": {
        "count": 12,
        "min": "b32460",
        "max": "b32471"
      },
      "E2706": {
        "count": 12,
        "min": "b32472",
        "max": "b32483"
      },
      "E2707": {
        "count": 12,
        "min": "b32484",
        "max": "b32495"
      },
      "E2708": {
        "count": 12,
        "min": "b32496",
        "max": "b32507"
      },
      "E2709": {
        "count": 12,
        "min": "b32508",
        "max": "b32519"
      },
      "E2710": {
        "count": 12,
        "min": "b32520",
        "max": "b32531"
      },
      "E2711": {
        "count": 12,
        "min": "b32532",
        "max": "b32543"
      },
      "E2712": {
        "count": 12,
        "min": "b32544",
        "max": "b32555"
      },
      "E2713": {
        "count": 12,
        "min": "b32556",
        "max": "b32567"
      },
      "E2714": {
        "count": 12,
        "min": "b32568",
        "max": "b32579"
      },
      "E2715": {
        "count": 12,
        "min": "b32580",
        "max": "b32591"
      },
      "E2716": {
        "count": 12,
        "min": "b32592",
        "max": "b32603"
      },
      "E2717": {
        "count": 12,
        "min": "b32604",
        "max": "b32615"
      },
      "E2718": {
        "count": 12,
        "min": "b32616",
        "max": "b32627"
      },
      "E2719": {
        "count": 12,
        "min": "b32628",
        "max": "b32639"
      },
      "E2720": {
        "count": 12,
        "min": "b32640",
        "max": "b32651"
      },
      "E2721": {
        "count": 12,
        "min": "b32652",
        "max": "b32663"
      },
      "E2722": {
        "count": 12,
        "min": "b32664",
        "max": "b32675"
      },
      "E2723": {
        "count": 12,
        "min": "b32676",
        "max": "b32687"
      },
      "E2724": {
        "count": 12,
        "min": "b32688",
        "max": "b32699"
      },
      "E2725": {
        "count": 12,
        "min": "b32700",
        "max": "b32711"
      },
      "E2726": {
        "count": 12,
        "min": "b32712",
        "max": "b32723"
      },
      "E2727": {
        "count": 12,
        "min": "b32724",
        "max": "b32735"
      },
      "E2728": {
        "count": 12,
        "min": "b32736",
        "max": "b32747"
      },
      "E2729": {
        "count": 12,
        "min": "b32748",
        "max": "b32759"
      },
      "E2730": {
        "count": 12,
        "min": "b32760",
        "max": "b32771"
      },
      "E2731": {
        "count": 12,
        "min": "b32772",
        "max": "b32783"
      },
      "E2732": {
        "count": 12,
        "min": "b32784",
        "max": "b32795"
      },
      "E2733": {
        "count": 12,
        "min": "b32796",
        "max": "b32807"
      },
      "E2734": {
        "count": 12,
        "min": "b32808",
        "max": "b32819"
      },
      "E2735": {
        "count": 12,
        "min": "b32820",
        "max": "b32831"
      },
      "E2736": {
        "count": 12,
        "min": "b32832",
        "max": "b32843"
      },
      "E2737": {
        "count": 12,
        "min": "b32844",
        "max": "b32855"
      },
      "E2738": {
        "count": 12,
        "min": "b32856",
        "max": "b32867"
      },
      "E2739": {
        "count": 12,
        "min": "b32868",
        "max": "b32879"
      },
      "E2740": {
        "count": 12,
        "min": "b32880",
        "max": "b32891"
      },
      "E2741": {
        "count": 12,
        "min": "b32892",
        "max": "b32903"
      },
      "E2742": {
        "count": 12,
        "min": "b32904",
        "max": "b32915"
      },
      "E2743": {
        "count": 12,
        "min": "b32916",
        "max": "b32927"
      },
      "E2744": {
        "count": 12,
        "min": "b32928",
        "max": "b32939"
      },
      "E2745": {
        "count": 12,
        "min": "b32940",
        "max": "b32951"
      },
      "E2746": {
        "count": 12,
        "min": "b32952",
        "max": "b32963"
      },
      "E2747": {
        "count": 12,
        "min": "b32964",
        "max": "b32975"
      },
      "E2748": {
        "count": 12,
        "min": "b32976",
        "max": "b32987"
      },
      "E2749": {
        "count": 12,
        "min": "b32988",
        "max": "b32999"
      },
      "E2750": {
        "count": 12,
        "min": "b33000",
        "max": "b33011"
      },
      "E2751": {
        "count": 12,
        "min": "b33012",
        "max": "b33023"
      },
      "E2752": {
        "count": 12,
        "min": "b33024",
        "max": "b33035"
      },
      "E2753": {
        "count": 12,
        "min": "b33036",
        "max": "b33047"
      },
      "E2754": {
        "count": 12,
        "min": "b33048",
        "max": "b33059"
      },
      "E2755": {
        "count": 12,
        "min": "b33060",
        "max": "b33071"
      },
      "E2756": {
        "count": 12,
        "min": "b33072",
        "max": "b33083"
      },
      "E2757": {
        "count": 12,
        "min": "b33084",
        "max": "b33095"
      },
      "E2758": {
        "count": 12,
        "min": "b33096",
        "max": "b33107"
      },
      "E2759": {
        "count": 12,
        "min": "b33108",
        "max": "b33119"
      },
      "E2760": {
        "count": 12,
        "min": "b33120",
        "max": "b33131"
      },
      "E2761": {
        "count": 12,
        "min": "b33132",
        "max": "b33143"
      },
      "E2762": {
        "count": 12,
        "min": "b33144",
        "max": "b33155"
      },
      "E2763": {
        "count": 12,
        "min": "b33156",
        "max": "b33167"
      },
      "E2764": {
        "count": 12,
        "min": "b33168",
        "max": "b33179"
      },
      "E2765": {
        "count": 12,
        "min": "b33180",
        "max": "b33191"
      },
      "E2766": {
        "count": 12,
        "min": "b33192",
        "max": "b33203"
      },
      "E2767": {
        "count": 12,
        "min": "b33204",
        "max": "b33215"
      },
      "E2768": {
        "count": 12,
        "min": "b33216",
        "max": "b33227"
      },
      "E2769": {
        "count": 12,
        "min": "b33228",
        "max": "b33239"
      },
      "E2770": {
        "count": 12,
        "min": "b33240",
        "max": "b33251"
      },
      "E2771": {
        "count": 12,
        "min": "b33252",
        "max": "b33263"
      },
      "E2772": {
        "count": 12,
        "min": "b33264",
        "max": "b33275"
      },
      "E2773": {
        "count": 12,
        "min": "b33276",
        "max": "b33287"
      },
      "E2774": {
        "count": 12,
        "min": "b33288",
        "max": "b33299"
      },
      "E2775": {
        "count": 12,
        "min": "b33300",
        "max": "b33311"
      },
      "E2776": {
        "count": 12,
        "min": "b33312",
        "max": "b33323"
      },
      "E2777": {
        "count": 12,
        "min": "b33324",
        "max": "b33335"
      },
      "E2778": {
        "count": 12,
        "min": "b33336",
        "max": "b33347"
      },
      "E2779": {
        "count": 12,
        "min": "b33348",
        "max": "b33359"
      },
      "E2780": {
        "count": 12,
        "min": "b33360",
        "max": "b33371"
      },
      "E2781": {
        "count": 12,
        "min": "b33372",
        "max": "b33383"
      },
      "E2782": {
        "count": 12,
        "min": "b33384",
        "max": "b33395"
      },
      "E2783": {
        "count": 12,
        "min": "b33396",
        "max": "b33407"
      },
      "E2784": {
        "count": 12,
        "min": "b33408",
        "max": "b33419"
      },
      "E2785": {
        "count": 12,
        "min": "b33420",
        "max": "b33431"
      },
      "E2786": {
        "count": 12,
        "min": "b33432",
        "max": "b33443"
      },
      "E2787": {
        "count": 12,
        "min": "b33444",
        "max": "b33455"
      },
      "E2788": {
        "count": 12,
        "min": "b33456",
        "max": "b33467"
      },
      "E2789": {
        "count": 12,
        "min": "b33468",
        "max": "b33479"
      },
      "E2790": {
        "count": 12,
        "min": "b33480",
        "max": "b33491"
      },
      "E2791": {
        "count": 12,
        "min": "b33492",
        "max": "b33503"
      },
      "E2792": {
        "count": 12,
        "min": "b33504",
        "max": "b33515"
      },
      "E2793": {
        "count": 12,
        "min": "b33516",
        "max": "b33527"
      },
      "E2794": {
        "count": 12,
        "min": "b33528",
        "max": "b33539"
      },
      "E2795": {
        "count": 12,
        "min": "b33540",
        "max": "b33551"
      },
      "E2796": {
        "count": 12,
        "min": "b33552",
        "max": "b33563"
      },
      "E2797": {
        "count": 12,
        "min": "b33564",
        "max": "b33575"
      },
      "E2798": {
        "count": 12,
        "min": "b33576",
        "max": "b33587"
      },
      "E2799": {
        "count": 12,
        "min": "b33588",
        "max": "b33599"
      },
      "E2800": {
        "count": 12,
        "min": "b33600",
        "max": "b33611"
      },
      "E2801": {
        "count": 12,
        "min": "b33612",
        "max": "b33623"
      },
      "E2802": {
        "count": 12,
        "min": "b33624",
        "max": "b33635"
      },
      "E2803": {
        "count": 12,
        "min": "b33636",
        "max": "b33647"
      },
      "E2804": {
        "count": 12,
        "min": "b33648",
        "max": "b33659"
      },
      "E2805": {
        "count": 12,
        "min": "b33660",
        "max": "b33671"
      },
      "E2806": {
        "count": 12,
        "min": "b33672",
        "max": "b33683"
      },
      "E2807": {
        "count": 12,
        "min": "b33684",
        "max": "b33695"
      },
      "E2808": {
        "count": 12,
        "min": "b33696",
        "max": "b33707"
      },
      "E2809": {
        "count": 12,
        "min": "b33708",
        "max": "b33719"
      },
      "E2810": {
        "count": 12,
        "min": "b33720",
        "max": "b33731"
      },
      "E2811": {
        "count": 12,
        "min": "b33732",
        "max": "b33743"
      },
      "E2812": {
        "count": 12,
        "min": "b33744",
        "max": "b33755"
      },
      "E2813": {
        "count": 12,
        "min": "b33756",
        "max": "b33767"
      },
      "E2814": {
        "count": 12,
        "min": "b33768",
        "max": "b33779"
      },
      "E2815": {
        "count": 12,
        "min": "b33780",
        "max": "b33791"
      },
      "E2816": {
        "count": 12,
        "min": "b33792",
        "max": "b33803"
      },
      "E2817": {
        "count": 12,
        "min": "b33804",
        "max": "b33815"
      },
      "E2818": {
        "count": 12,
        "min": "b33816",
        "max": "b33827"
      },
      "E2819": {
        "count": 12,
        "min": "b33828",
        "max": "b33839"
      },
      "E2820": {
        "count": 12,
        "min": "b33840",
        "max": "b33851"
      },
      "E2821": {
        "count": 12,
        "min": "b33852",
        "max": "b33863"
      },
      "E2822": {
        "count": 12,
        "min": "b33864",
        "max": "b33875"
      },
      "E2823": {
        "count": 12,
        "min": "b33876",
        "max": "b33887"
      },
      "E2824": {
        "count": 12,
        "min": "b33888",
        "max": "b33899"
      },
      "E2825": {
        "count": 12,
        "min": "b33900",
        "max": "b33911"
      },
      "E2826": {
        "count": 12,
        "min": "b33912",
        "max": "b33923"
      },
      "E2827": {
        "count": 12,
        "min": "b33924",
        "max": "b33935"
      },
      "E2828": {
        "count": 12,
        "min": "b33936",
        "max": "b33947"
      },
      "E2829": {
        "count": 12,
        "min": "b33948",
        "max": "b33959"
      },
      "E2830": {
        "count": 12,
        "min": "b33960",
        "max": "b33971"
      },
      "E2831": {
        "count": 12,
        "min": "b33972",
        "max": "b33983"
      },
      "E2832": {
        "count": 12,
        "min": "b33984",
        "max": "b33995"
      },
      "E2833": {
        "count": 12,
        "min": "b33996",
        "max": "b34007"
      },
      "E2834": {
        "count": 12,
        "min": "b34008",
        "max": "b34019"
      },
      "E2835": {
        "count": 12,
        "min": "b34020",
        "max": "b34031"
      },
      "E2836": {
        "count": 12,
        "min": "b34032",
        "max": "b34043"
      },
      "E2837": {
        "count": 12,
        "min": "b34044",
        "max": "b34055"
      },
      "E2838": {
        "count": 12,
        "min": "b34056",
        "max": "b34067"
      },
      "E2839": {
        "count": 12,
        "min": "b34068",
        "max": "b34079"
      },
      "E2840": {
        "count": 12,
        "min": "b34080",
        "max": "b34091"
      },
      "E2841": {
        "count": 12,
        "min": "b34092",
        "max": "b34103"
      },
      "E2842": {
        "count": 12,
        "min": "b34104",
        "max": "b34115"
      },
      "E2843": {
        "count": 12,
        "min": "b34116",
        "max": "b34127"
      },
      "E2844": {
        "count": 12,
        "min": "b34128",
        "max": "b34139"
      },
      "E2845": {
        "count": 12,
        "min": "b34140",
        "max": "b34151"
      },
      "E2846": {
        "count": 12,
        "min": "b34152",
        "max": "b34163"
      },
      "E2847": {
        "count": 12,
        "min": "b34164",
        "max": "b34175"
      },
      "E2848": {
        "count": 12,
        "min": "b34176",
        "max": "b34187"
      },
      "E2849": {
        "count": 12,
        "min": "b34188",
        "max": "b34199"
      },
      "E2850": {
        "count": 12,
        "min": "b34200",
        "max": "b34211"
      },
      "E2851": {
        "count": 12,
        "min": "b34212",
        "max": "b34223"
      },
      "E2852": {
        "count": 12,
        "min": "b34224",
        "max": "b34235"
      },
      "E2853": {
        "count": 12,
        "min": "b34236",
        "max": "b34247"
      },
      "E2854": {
        "count": 12,
        "min": "b34248",
        "max": "b34259"
      },
      "E2855": {
        "count": 12,
        "min": "b34260",
        "max": "b34271"
      },
      "E2856": {
        "count": 12,
        "min": "b34272",
        "max": "b34283"
      },
      "E2857": {
        "count": 12,
        "min": "b34284",
        "max": "b34295"
      },
      "E2858": {
        "count": 12,
        "min": "b34296",
        "max": "b34307"
      },
      "E2859": {
        "count": 12,
        "min": "b34308",
        "max": "b34319"
      },
      "E2860": {
        "count": 12,
        "min": "b34320",
        "max": "b34331"
      },
      "E2861": {
        "count": 12,
        "min": "b34332",
        "max": "b34343"
      },
      "E2862": {
        "count": 12,
        "min": "b34344",
        "max": "b34355"
      },
      "E2863": {
        "count": 12,
        "min": "b34356",
        "max": "b34367"
      },
      "E2864": {
        "count": 12,
        "min": "b34368",
        "max": "b34379"
      },
      "E2865": {
        "count": 12,
        "min": "b34380",
        "max": "b34391"
      },
      "E2866": {
        "count": 12,
        "min": "b34392",
        "max": "b34403"
      },
      "E2867": {
        "count": 12,
        "min": "b34404",
        "max": "b34415"
      },
      "E2868": {
        "count": 12,
        "min": "b34416",
        "max": "b34427"
      },
      "E2869": {
        "count": 12,
        "min": "b34428",
        "max": "b34439"
      },
      "E2870": {
        "count": 12,
        "min": "b34440",
        "max": "b34451"
      },
      "E2871": {
        "count": 12,
        "min": "b34452",
        "max": "b34463"
      },
      "E2872": {
        "count": 12,
        "min": "b34464",
        "max": "b34475"
      },
      "E2873": {
        "count": 12,
        "min": "b34476",
        "max": "b34487"
      },
      "E2874": {
        "count": 12,
        "min": "b34488",
        "max": "b34499"
      },
      "E2875": {
        "count": 12,
        "min": "b34500",
        "max": "b34511"
      },
      "E2876": {
        "count": 12,
        "min": "b34512",
        "max": "b34523"
      },
      "E2877": {
        "count": 12,
        "min": "b34524",
        "max": "b34535"
      },
      "E2878": {
        "count": 12,
        "min": "b34536",
        "max": "b34547"
      },
      "E2879": {
        "count": 12,
        "min": "b34548",
        "max": "b34559"
      },
      "E2880": {
        "count": 12,
        "min": "b34560",
        "max": "b34571"
      },
      "E2881": {
        "count": 12,
        "min": "b34572",
        "max": "b34583"
      },
      "E2882": {
        "count": 12,
        "min": "b34584",
        "max": "b34595"
      },
      "E2883": {
        "count": 12,
        "min": "b34596",
        "max": "b34607"
      },
      "E2884": {
        "count": 12,
        "min": "b34608",
        "max": "b34619"
      },
      "E2885": {
        "count": 12,
        "min": "b34620",
        "max": "b34631"
      },
      "E2886": {
        "count": 12,
        "min": "b34632",
        "max": "b34643"
      },
      "E2887": {
        "count": 12,
        "min": "b34644",
        "max": "b34655"
      },
      "E2888": {
        "count": 12,
        "min": "b34656",
        "max": "b34667"
      },
      "E2889": {
        "count": 12,
        "min": "b34668",
        "max": "b34679"
      },
      "E2890": {
        "count": 12,
        "min": "b34680",
        "max": "b34691"
      },
      "E2891": {
        "count": 12,
        "min": "b34692",
        "max": "b34703"
      },
      "E2892": {
        "count": 12,
        "min": "b34704",
        "max": "b34715"
      },
      "E2893": {
        "count": 12,
        "min": "b34716",
        "max": "b34727"
      },
      "E2894": {
        "count": 12,
        "min": "b34728",
        "max": "b34739"
      },
      "E2895": {
        "count": 12,
        "min": "b34740",
        "max": "b34751"
      },
      "E2896": {
        "count": 12,
        "min": "b34752",
        "max": "b34763"
      },
      "E2897": {
        "count": 12,
        "min": "b34764",
        "max": "b34775"
      },
      "E2898": {
        "count": 12,
        "min": "b34776",
        "max": "b34787"
      },
      "E2899": {
        "count": 12,
        "min": "b34788",
        "max": "b34799"
      },
      "E2900": {
        "count": 12,
        "min": "b34800",
        "max": "b34811"
      },
      "E2901": {
        "count": 12,
        "min": "b34812",
        "max": "b34823"
      },
      "E2902": {
        "count": 12,
        "min": "b34824",
        "max": "b34835"
      },
      "E2903": {
        "count": 12,
        "min": "b34836",
        "max": "b34847"
      },
      "E2904": {
        "count": 12,
        "min": "b34848",
        "max": "b34859"
      },
      "E2905": {
        "count": 12,
        "min": "b34860",
        "max": "b34871"
      },
      "E2906": {
        "count": 12,
        "min": "b34872",
        "max": "b34883"
      },
      "E2907": {
        "count": 12,
        "min": "b34884",
        "max": "b34895"
      },
      "E2908": {
        "count": 12,
        "min": "b34896",
        "max": "b34907"
      },
      "E2909": {
        "count": 12,
        "min": "b34908",
        "max": "b34919"
      },
      "E2910": {
        "count": 12,
        "min": "b34920",
        "max": "b34931"
      },
      "E2911": {
        "count": 12,
        "min": "b34932",
        "max": "b34943"
      },
      "E2912": {
        "count": 12,
        "min": "b34944",
        "max": "b34955"
      },
      "E2913": {
        "count": 12,
        "min": "b34956",
        "max": "b34967"
      },
      "E2914": {
        "count": 12,
        "min": "b34968",
        "max": "b34979"
      },
      "E2915": {
        "count": 12,
        "min": "b34980",
        "max": "b34991"
      },
      "E2916": {
        "count": 12,
        "min": "b34992",
        "max": "b35003"
      },
      "E2917": {
        "count": 12,
        "min": "b35004",
        "max": "b35015"
      },
      "E2918": {
        "count": 12,
        "min": "b35016",
        "max": "b35027"
      },
      "E2919": {
        "count": 12,
        "min": "b35028",
        "max": "b35039"
      },
      "E2920": {
        "count": 12,
        "min": "b35040",
        "max": "b35051"
      },
      "E2921": {
        "count": 12,
        "min": "b35052",
        "max": "b35063"
      },
      "E2922": {
        "count": 12,
        "min": "b35064",
        "max": "b35075"
      },
      "E2923": {
        "count": 12,
        "min": "b35076",
        "max": "b35087"
      },
      "E2924": {
        "count": 12,
        "min": "b35088",
        "max": "b35099"
      },
      "E2925": {
        "count": 12,
        "min": "b35100",
        "max": "b35111"
      },
      "E2926": {
        "count": 12,
        "min": "b35112",
        "max": "b35123"
      },
      "E2927": {
        "count": 12,
        "min": "b35124",
        "max": "b35135"
      },
      "E2928": {
        "count": 12,
        "min": "b35136",
        "max": "b35147"
      },
      "E2929": {
        "count": 12,
        "min": "b35148",
        "max": "b35159"
      },
      "E2930": {
        "count": 12,
        "min": "b35160",
        "max": "b35171"
      },
      "E2931": {
        "count": 12,
        "min": "b35172",
        "max": "b35183"
      },
      "E2932": {
        "count": 12,
        "min": "b35184",
        "max": "b35195"
      },
      "E2933": {
        "count": 12,
        "min": "b35196",
        "max": "b35207"
      },
      "E2934": {
        "count": 12,
        "min": "b35208",
        "max": "b35219"
      },
      "E2935": {
        "count": 12,
        "min": "b35220",
        "max": "b35231"
      },
      "E2936": {
        "count": 12,
        "min": "b35232",
        "max": "b35243"
      },
      "E2937": {
        "count": 12,
        "min": "b35244",
        "max": "b35255"
      },
      "E2938": {
        "count": 12,
        "min": "b35256",
        "max": "b35267"
      },
      "E2939": {
        "count": 12,
        "min": "b35268",
        "max": "b35279"
      },
      "E2940": {
        "count": 12,
        "min": "b35280",
        "max": "b35291"
      },
      "E2941": {
        "count": 12,
        "min": "b35292",
        "max": "b35303"
      },
      "E2942": {
        "count": 12,
        "min": "b35304",
        "max": "b35315"
      },
      "E2943": {
        "count": 12,
        "min": "b35316",
        "max": "b35327"
      },
      "E2944": {
        "count": 12,
        "min": "b35328",
        "max": "b35339"
      },
      "E2945": {
        "count": 12,
        "min": "b35340",
        "max": "b35351"
      },
      "E2946": {
        "count": 12,
        "min": "b35352",
        "max": "b35363"
      },
      "E2947": {
        "count": 12,
        "min": "b35364",
        "max": "b35375"
      },
      "E2948": {
        "count": 12,
        "min": "b35376",
        "max": "b35387"
      },
      "E2949": {
        "count": 12,
        "min": "b35388",
        "max": "b35399"
      },
      "E2950": {
        "count": 12,
        "min": "b35400",
        "max": "b35411"
      },
      "E2951": {
        "count": 12,
        "min": "b35412",
        "max": "b35423"
      },
      "E2952": {
        "count": 12,
        "min": "b35424",
        "max": "b35435"
      },
      "E2953": {
        "count": 12,
        "min": "b35436",
        "max": "b35447"
      },
      "E2954": {
        "count": 12,
        "min": "b35448",
        "max": "b35459"
      },
      "E2955": {
        "count": 12,
        "min": "b35460",
        "max": "b35471"
      },
      "E2956": {
        "count": 12,
        "min": "b35472",
        "max": "b35483"
      },
      "E2957": {
        "count": 12,
        "min": "b35484",
        "max": "b35495"
      },
      "E2958": {
        "count": 12,
        "min": "b35496",
        "max": "b35507"
      },
      "E2959": {
        "count": 12,
        "min": "b35508",
        "max": "b35519"
      },
      "E2960": {
        "count": 12,
        "min": "b35520",
        "max": "b35531"
      },
      "E2961": {
        "count": 12,
        "min": "b35532",
        "max": "b35543"
      },
      "E2962": {
        "count": 12,
        "min": "b35544",
        "max": "b35555"
      },
      "E2963": {
        "count": 12,
        "min": "b35556",
        "max": "b35567"
      },
      "E2964": {
        "count": 12,
        "min": "b35568",
        "max": "b35579"
      },
      "E2965": {
        "count": 12,
        "min": "b35580",
        "max": "b35591"
      },
      "E2966": {
        "count": 12,
        "min": "b35592",
        "max": "b35603"
      },
      "E2967": {
        "count": 12,
        "min": "b35604",
        "max": "b35615"
      },
      "E2968": {
        "count": 12,
        "min": "b35616",
        "max": "b35627"
      },
      "E2969": {
        "count": 12,
        "min": "b35628",
        "max": "b35639"
      },
      "E2970": {
        "count": 12,
        "min": "b35640",
        "max": "b35651"
      },
      "E2971": {
        "count": 12,
        "min": "b35652",
        "max": "b35663"
      },
      "E2972": {
        "count": 12,
        "min": "b35664",
        "max": "b35675"
      },
      "E2973": {
        "count": 12,
        "min": "b35676",
        "max": "b35687"
      },
      "E2974": {
        "count": 12,
        "min": "b35688",
        "max": "b35699"
      },
      "E2975": {
        "count": 12,
        "min": "b35700",
        "max": "b35711"
      },
      "E2976": {
        "count": 12,
        "min": "b35712",
        "max": "b35723"
      },
      "E2977": {
        "count": 12,
        "min": "b35724",
        "max": "b35735"
      },
      "E2978": {
        "count": 12,
        "min": "b35736",
        "max": "b35747"
      },
      "E2979": {
        "count": 12,
        "min": "b35748",
        "max": "b35759"
      },
      "E2980": {
        "count": 12,
        "min": "b35760",
        "max": "b35771"
      },
      "E2981": {
        "count": 12,
        "min": "b35772",
        "max": "b35783"
      },
      "E2982": {
        "count": 12,
        "min": "b35784",
        "max": "b35795"
      },
      "E2983": {
        "count": 12,
        "min": "b35796",
        "max": "b35807"
      },
      "E2984": {
        "count": 12,
        "min": "b35808",
        "max": "b35819"
      },
      "E2985": {
        "count": 12,
        "min": "b35820",
        "max": "b35831"
      },
      "E2986": {
        "count": 12,
        "min": "b35832",
        "max": "b35843"
      },
      "E2987": {
        "count": 12,
        "min": "b35844",
        "max": "b35855"
      },
      "E2988": {
        "count": 12,
        "min": "b35856",
        "max": "b35867"
      },
      "E2989": {
        "count": 12,
        "min": "b35868",
        "max": "b35879"
      },
      "E2990": {
        "count": 12,
        "min": "b35880",
        "max": "b35891"
      },
      "E2991": {
        "count": 12,
        "min": "b35892",
        "max": "b35903"
      },
      "E2992": {
        "count": 12,
        "min": "b35904",
        "max": "b35915"
      },
      "E2993": {
        "count": 12,
        "min": "b35916",
        "max": "b35927"
      },
      "E2994": {
        "count": 12,
        "min": "b35928",
        "max": "b35939"
      },
      "E2995": {
        "count": 12,
        "min": "b35940",
        "max": "b35951"
      },
      "E2996": {
        "count": 12,
        "min": "b35952",
        "max": "b35963"
      },
      "E2997": {
        "count": 12,
        "min": "b35964",
        "max": "b35975"
      },
      "E2998": {
        "count": 12,
        "min": "b35976",
        "max": "b35987"
      },
      "E2999": {
        "count": 12,
        "min": "b35988",
        "max": "b35999"
      },
      "E3000": {
        "count": 12,
        "min": "b36000",
        "max": "b36011"
      },
      "E3001": {
        "count": 12,
        "min": "b36012",
        "max": "b36023"
      },
      "E3002": {
        "count": 12,
        "min": "b36024",
        "max": "b36035"
      },
      "E3003": {
        "count": 12,
        "min": "b36036",
        "max": "b36047"
      },
      "E3004": {
        "count": 12,
        "min": "b36048",
        "max": "b36059"
      },
      "E3005": {
        "count": 12,
        "min": "b36060",
        "max": "b36071"
      },
      "E3006": {
        "count": 12,
        "min": "b36072",
        "max": "b36083"
      },
      "E3007": {
        "count": 12,
        "min": "b36084",
        "max": "b36095"
      },
      "E3008": {
        "count": 12,
        "min": "b36096",
        "max": "b36107"
      },
      "E3009": {
        "count": 12,
        "min": "b36108",
        "max": "b36119"
      },
      "E3010": {
        "count": 12,
        "min": "b36120",
        "max": "b36131"
      },
      "E3011": {
        "count": 12,
        "min": "b36132",
        "max": "b36143"
      },
      "E3012": {
        "count": 12,
        "min": "b36144",
        "max": "b36155"
      },
      "E3013": {
        "count": 12,
        "min": "b36156",
        "max": "b36167"
      },
      "E3014": {
        "count": 12,
        "min": "b36168",
        "max": "b36179"
      },
      "E3015": {
        "count": 12,
        "min": "b36180",
        "max": "b36191"
      },
      "E3016": {
        "count": 12,
        "min": "b36192",
        "max": "b36203"
      },
      "E3017": {
        "count": 12,
        "min": "b36204",
        "max": "b36215"
      },
      "E3018": {
        "count": 12,
        "min": "b36216",
        "max": "b36227"
      },
      "E3019": {
        "count": 12,
        "min": "b36228",
        "max": "b36239"
      },
      "E3020": {
        "count": 12,
        "min": "b36240",
        "max": "b36251"
      },
      "E3021": {
        "count": 12,
        "min": "b36252",
        "max": "b36263"
      },
      "E3022": {
        "count": 12,
        "min": "b36264",
        "max": "b36275"
      },
      "E3023": {
        "count": 12,
        "min": "b36276",
        "max": "b36287"
      },
      "E3024": {
        "count": 12,
        "min": "b36288",
        "max": "b36299"
      },
      "E3025": {
        "count": 12,
        "min": "b36300",
        "max": "b36311"
      },
      "E3026": {
        "count": 12,
        "min": "b36312",
        "max": "b36323"
      },
      "E3027": {
        "count": 12,
        "min": "b36324",
        "max": "b36335"
      },
      "E3028": {
        "count": 12,
        "min": "b36336",
        "max": "b36347"
      },
      "E3029": {
        "count": 12,
        "min": "b36348",
        "max": "b36359"
      },
      "E3030": {
        "count": 12,
        "min": "b36360",
        "max": "b36371"
      },
      "E3031": {
        "count": 12,
        "min": "b36372",
        "max": "b36383"
      },
      "E3032": {
        "count": 12,
        "min": "b36384",
        "max": "b36395"
      },
      "E3033": {
        "count": 12,
        "min": "b36396",
        "max": "b36407"
      },
      "E3034": {
        "count": 12,
        "min": "b36408",
        "max": "b36419"
      },
      "E3035": {
        "count": 12,
        "min": "b36420",
        "max": "b36431"
      },
      "E3036": {
        "count": 12,
        "min": "b36432",
        "max": "b36443"
      },
      "E3037": {
        "count": 12,
        "min": "b36444",
        "max": "b36455"
      },
      "E3038": {
        "count": 12,
        "min": "b36456",
        "max": "b36467"
      },
      "E3039": {
        "count": 12,
        "min": "b36468",
        "max": "b36479"
      },
      "E3040": {
        "count": 12,
        "min": "b36480",
        "max": "b36491"
      },
      "E3041": {
        "count": 12,
        "min": "b36492",
        "max": "b36503"
      },
      "E3042": {
        "count": 12,
        "min": "b36504",
        "max": "b36515"
      },
      "E3043": {
        "count": 12,
        "min": "b36516",
        "max": "b36527"
      },
      "E3044": {
        "count": 12,
        "min": "b36528",
        "max": "b36539"
      },
      "E3045": {
        "count": 12,
        "min": "b36540",
        "max": "b36551"
      },
      "E3046": {
        "count": 12,
        "min": "b36552",
        "max": "b36563"
      },
      "E3047": {
        "count": 12,
        "min": "b36564",
        "max": "b36575"
      },
      "E3048": {
        "count": 12,
        "min": "b36576",
        "max": "b36587"
      },
      "E3049": {
        "count": 12,
        "min": "b36588",
        "max": "b36599"
      },
      "E3050": {
        "count": 12,
        "min": "b36600",
        "max": "b36611"
      },
      "E3051": {
        "count": 12,
        "min": "b36612",
        "max": "b36623"
      },
      "E3052": {
        "count": 12,
        "min": "b36624",
        "max": "b36635"
      },
      "E3053": {
        "count": 12,
        "min": "b36636",
        "max": "b36647"
      },
      "E3054": {
        "count": 12,
        "min": "b36648",
        "max": "b36659"
      },
      "E3055": {
        "count": 12,
        "min": "b36660",
        "max": "b36671"
      },
      "E3056": {
        "count": 12,
        "min": "b36672",
        "max": "b36683"
      },
      "E3057": {
        "count": 12,
        "min": "b36684",
        "max": "b36695"
      },
      "E3058": {
        "count": 12,
        "min": "b36696",
        "max": "b36707"
      },
      "E3059": {
        "count": 12,
        "min": "b36708",
        "max": "b36719"
      },
      "E3060": {
        "count": 12,
        "min": "b36720",
        "max": "b36731"
      },
      "E3061": {
        "count": 12,
        "min": "b36732",
        "max": "b36743"
      },
      "E3062": {
        "count": 12,
        "min": "b36744",
        "max": "b36755"
      },
      "E3063": {
        "count": 12,
        "min": "b36756",
        "max": "b36767"
      },
      "E3064": {
        "count": 12,
        "min": "b36768",
        "max": "b36779"
      },
      "E3065": {
        "count": 12,
        "min": "b36780",
        "max": "b36791"
      },
      "E3066": {
        "count": 12,
        "min": "b36792",
        "max": "b36803"
      },
      "E3067": {
        "count": 12,
        "min": "b36804",
        "max": "b36815"
      },
      "E3068": {
        "count": 12,
        "min": "b36816",
        "max": "b36827"
      },
      "E3069": {
        "count": 12,
        "min": "b36828",
        "max": "b36839"
      },
      "E3070": {
        "count": 12,
        "min": "b36840",
        "max": "b36851"
      },
      "E3071": {
        "count": 12,
        "min": "b36852",
        "max": "b36863"
      },
      "E3072": {
        "count": 12,
        "min": "b36864",
        "max": "b36875"
      },
      "E3073": {
        "count": 12,
        "min": "b36876",
        "max": "b36887"
      },
      "E3074": {
        "count": 12,
        "min": "b36888",
        "max": "b36899"
      },
      "E3075": {
        "count": 12,
        "min": "b36900",
        "max": "b36911"
      },
      "E3076": {
        "count": 12,
        "min": "b36912",
        "max": "b36923"
      },
      "E3077": {
        "count": 12,
        "min": "b36924",
        "max": "b36935"
      },
      "E3078": {
        "count": 12,
        "min": "b36936",
        "max": "b36947"
      },
      "E3079": {
        "count": 12,
        "min": "b36948",
        "max": "b36959"
      },
      "E3080": {
        "count": 12,
        "min": "b36960",
        "max": "b36971"
      },
      "E3081": {
        "count": 12,
        "min": "b36972",
        "max": "b36983"
      },
      "E3082": {
        "count": 12,
        "min": "b36984",
        "max": "b36995"
      },
      "E3083": {
        "count": 12,
        "min": "b36996",
        "max": "b37007"
      },
      "E3084": {
        "count": 12,
        "min": "b37008",
        "max": "b37019"
      },
      "E3085": {
        "count": 12,
        "min": "b37020",
        "max": "b37031"
      },
      "E3086": {
        "count": 12,
        "min": "b37032",
        "max": "b37043"
      },
      "E3087": {
        "count": 12,
        "min": "b37044",
        "max": "b37055"
      },
      "E3088": {
        "count": 12,
        "min": "b37056",
        "max": "b37067"
      },
      "E3089": {
        "count": 12,
        "min": "b37068",
        "max": "b37079"
      },
      "E3090": {
        "count": 12,
        "min": "b37080",
        "max": "b37091"
      },
      "E3091": {
        "count": 12,
        "min": "b37092",
        "max": "b37103"
      },
      "E3092": {
        "count": 12,
        "min": "b37104",
        "max": "b37115"
      },
      "E3093": {
        "count": 12,
        "min": "b37116",
        "max": "b37127"
      },
      "E3094": {
        "count": 12,
        "min": "b37128",
        "max": "b37139"
      },
      "E3095": {
        "count": 12,
        "min": "b37140",
        "max": "b37151"
      },
      "E3096": {
        "count": 12,
        "min": "b37152",
        "max": "b37163"
      },
      "E3097": {
        "count": 12,
        "min": "b37164",
        "max": "b37175"
      },
      "E3098": {
        "count": 12,
        "min": "b37176",
        "max": "b37187"
      },
      "E3099": {
        "count": 12,
        "min": "b37188",
        "max": "b37199"
      },
      "E3100": {
        "count": 12,
        "min": "b37200",
        "max": "b37211"
      },
      "E3101": {
        "count": 12,
        "min": "b37212",
        "max": "b37223"
      },
      "E3102": {
        "count": 12,
        "min": "b37224",
        "max": "b37235"
      },
      "E3103": {
        "count": 12,
        "min": "b37236",
        "max": "b37247"
      },
      "E3104": {
        "count": 12,
        "min": "b37248",
        "max": "b37259"
      },
      "E3105": {
        "count": 12,
        "min": "b37260",
        "max": "b37271"
      },
      "E3106": {
        "count": 12,
        "min": "b37272",
        "max": "b37283"
      },
      "E3107": {
        "count": 12,
        "min": "b37284",
        "max": "b37295"
      },
      "E3108": {
        "count": 12,
        "min": "b37296",
        "max": "b37307"
      },
      "E3109": {
        "count": 12,
        "min": "b37308",
        "max": "b37319"
      },
      "E3110": {
        "count": 12,
        "min": "b37320",
        "max": "b37331"
      },
      "E3111": {
        "count": 12,
        "min": "b37332",
        "max": "b37343"
      },
      "E3112": {
        "count": 12,
        "min": "b37344",
        "max": "b37355"
      },
      "E3113": {
        "count": 12,
        "min": "b37356",
        "max": "b37367"
      },
      "E3114": {
        "count": 12,
        "min": "b37368",
        "max": "b37379"
      },
      "E3115": {
        "count": 12,
        "min": "b37380",
        "max": "b37391"
      },
      "E3116": {
        "count": 12,
        "min": "b37392",
        "max": "b37403"
      },
      "E3117": {
        "count": 12,
        "min": "b37404",
        "max": "b37415"
      },
      "E3118": {
        "count": 12,
        "min": "b37416",
        "max": "b37427"
      },
      "E3119": {
        "count": 12,
        "min": "b37428",
        "max": "b37439"
      },
      "E3120": {
        "count": 12,
        "min": "b37440",
        "max": "b37451"
      },
      "E3121": {
        "count": 12,
        "min": "b37452",
        "max": "b37463"
      },
      "E3122": {
        "count": 12,
        "min": "b37464",
        "max": "b37475"
      },
      "E3123": {
        "count": 12,
        "min": "b37476",
        "max": "b37487"
      },
      "E3124": {
        "count": 12,
        "min": "b37488",
        "max": "b37499"
      },
      "E3125": {
        "count": 12,
        "min": "b37500",
        "max": "b37511"
      },
      "E3126": {
        "count": 12,
        "min": "b37512",
        "max": "b37523"
      },
      "E3127": {
        "count": 12,
        "min": "b37524",
        "max": "b37535"
      },
      "E3128": {
        "count": 12,
        "min": "b37536",
        "max": "b37547"
      },
      "E3129": {
        "count": 12,
        "min": "b37548",
        "max": "b37559"
      },
      "E3130": {
        "count": 12,
        "min": "b37560",
        "max": "b37571"
      },
      "E3131": {
        "count": 12,
        "min": "b37572",
        "max": "b37583"
      },
      "E3132": {
        "count": 12,
        "min": "b37584",
        "max": "b37595"
      },
      "E3133": {
        "count": 12,
        "min": "b37596",
        "max": "b37607"
      },
      "E3134": {
        "count": 12,
        "min": "b37608",
        "max": "b37619"
      },
      "E3135": {
        "count": 12,
        "min": "b37620",
        "max": "b37631"
      },
      "E3136": {
        "count": 12,
        "min": "b37632",
        "max": "b37643"
      },
      "E3137": {
        "count": 12,
        "min": "b37644",
        "max": "b37655"
      },
      "E3138": {
        "count": 12,
        "min": "b37656",
        "max": "b37667"
      },
      "E3139": {
        "count": 12,
        "min": "b37668",
        "max": "b37679"
      },
      "E3140": {
        "count": 12,
        "min": "b37680",
        "max": "b37691"
      },
      "E3141": {
        "count": 12,
        "min": "b37692",
        "max": "b37703"
      },
      "E3142": {
        "count": 12,
        "min": "b37704",
        "max": "b37715"
      },
      "E3143": {
        "count": 12,
        "min": "b37716",
        "max": "b37727"
      },
      "E3144": {
        "count": 12,
        "min": "b37728",
        "max": "b37739"
      },
      "E3145": {
        "count": 12,
        "min": "b37740",
        "max": "b37751"
      },
      "E3146": {
        "count": 12,
        "min": "b37752",
        "max": "b37763"
      },
      "E3147": {
        "count": 12,
        "min": "b37764",
        "max": "b37775"
      },
      "E3148": {
        "count": 12,
        "min": "b37776",
        "max": "b37787"
      },
      "E3149": {
        "count": 12,
        "min": "b37788",
        "max": "b37799"
      },
      "E3150": {
        "count": 12,
        "min": "b37800",
        "max": "b37811"
      },
      "E3151": {
        "count": 12,
        "min": "b37812",
        "max": "b37823"
      },
      "E3152": {
        "count": 12,
        "min": "b37824",
        "max": "b37835"
      },
      "E3153": {
        "count": 12,
        "min": "b37836",
        "max": "b37847"
      },
      "E3154": {
        "count": 12,
        "min": "b37848",
        "max": "b37859"
      },
      "E3155": {
        "count": 12,
        "min": "b37860",
        "max": "b37871"
      },
      "E3156": {
        "count": 12,
        "min": "b37872",
        "max": "b37883"
      },
      "E3157": {
        "count": 12,
        "min": "b37884",
        "max": "b37895"
      },
      "E3158": {
        "count": 12,
        "min": "b37896",
        "max": "b37907"
      },
      "E3159": {
        "count": 12,
        "min": "b37908",
        "max": "b37919"
      },
      "E3160": {
        "count": 12,
        "min": "b37920",
        "max": "b37931"
      },
      "E3161": {
        "count": 12,
        "min": "b37932",
        "max": "b37943"
      },
      "E3162": {
        "count": 12,
        "min": "b37944",
        "max": "b37955"
      },
      "E3163": {
        "count": 12,
        "min": "b37956",
        "max": "b37967"
      },
      "E3164": {
        "count": 12,
        "min": "b37968",
        "max": "b37979"
      },
      "E3165": {
        "count": 12,
        "min": "b37980",
        "max": "b37991"
      },
      "E3166": {
        "count": 12,
        "min": "b37992",
        "max": "b38003"
      },
      "E3167": {
        "count": 12,
        "min": "b38004",
        "max": "b38015"
      },
      "E3168": {
        "count": 12,
        "min": "b38016",
        "max": "b38027"
      },
      "E3169": {
        "count": 12,
        "min": "b38028",
        "max": "b38039"
      },
      "E3170": {
        "count": 12,
        "min": "b38040",
        "max": "b38051"
      },
      "E3171": {
        "count": 12,
        "min": "b38052",
        "max": "b38063"
      },
      "E3172": {
        "count": 12,
        "min": "b38064",
        "max": "b38075"
      },
      "E3173": {
        "count": 12,
        "min": "b38076",
        "max": "b38087"
      },
      "E3174": {
        "count": 12,
        "min": "b38088",
        "max": "b38099"
      },
      "E3175": {
        "count": 12,
        "min": "b38100",
        "max": "b38111"
      },
      "E3176": {
        "count": 12,
        "min": "b38112",
        "max": "b38123"
      },
      "E3177": {
        "count": 12,
        "min": "b38124",
        "max": "b38135"
      },
      "E3178": {
        "count": 12,
        "min": "b38136",
        "max": "b38147"
      },
      "E3179": {
        "count": 12,
        "min": "b38148",
        "max": "b38159"
      },
      "E3180": {
        "count": 12,
        "min": "b38160",
        "max": "b38171"
      },
      "E3181": {
        "count": 12,
        "min": "b38172",
        "max": "b38183"
      },
      "E3182": {
        "count": 12,
        "min": "b38184",
        "max": "b38195"
      },
      "E3183": {
        "count": 12,
        "min": "b38196",
        "max": "b38207"
      },
      "E3184": {
        "count": 12,
        "min": "b38208",
        "max": "b38219"
      },
      "E3185": {
        "count": 12,
        "min": "b38220",
        "max": "b38231"
      },
      "E3186": {
        "count": 12,
        "min": "b38232",
        "max": "b38243"
      },
      "E3187": {
        "count": 12,
        "min": "b38244",
        "max": "b38255"
      },
      "E3188": {
        "count": 12,
        "min": "b38256",
        "max": "b38267"
      },
      "E3189": {
        "count": 12,
        "min": "b38268",
        "max": "b38279"
      },
      "E3190": {
        "count": 12,
        "min": "b38280",
        "max": "b38291"
      },
      "E3191": {
        "count": 12,
        "min": "b38292",
        "max": "b38303"
      },
      "E3192": {
        "count": 12,
        "min": "b38304",
        "max": "b38315"
      },
      "E3193": {
        "count": 12,
        "min": "b38316",
        "max": "b38327"
      },
      "E3194": {
        "count": 12,
        "min": "b38328",
        "max": "b38339"
      },
      "E3195": {
        "count": 12,
        "min": "b38340",
        "max": "b38351"
      },
      "E3196": {
        "count": 12,
        "min": "b38352",
        "max": "b38363"
      },
      "E3197": {
        "count": 12,
        "min": "b38364",
        "max": "b38375"
      },
      "E3198": {
        "count": 12,
        "min": "b38376",
        "max": "b38387"
      },
      "E3199": {
        "count": 12,
        "min": "b38388",
        "max": "b38399"
      },
      "E3200": {
        "count": 12,
        "min": "b38400",
        "max": "b38411"
      },
      "E3201": {
        "count": 12,
        "min": "b38412",
        "max": "b38423"
      },
      "E3202": {
        "count": 12,
        "min": "b38424",
        "max": "b38435"
      },
      "E3203": {
        "count": 12,
        "min": "b38436",
        "max": "b38447"
      },
      "E3204": {
        "count": 12,
        "min": "b38448",
        "max": "b38459"
      },
      "E3205": {
        "count": 12,
        "min": "b38460",
        "max": "b38471"
      },
      "E3206": {
        "count": 12,
        "min": "b38472",
        "max": "b38483"
      },
      "E3207": {
        "count": 12,
        "min": "b38484",
        "max": "b38495"
      },
      "E3208": {
        "count": 12,
        "min": "b38496",
        "max": "b38507"
      },
      "E3209": {
        "count": 12,
        "min": "b38508",
        "max": "b38519"
      },
      "E3210": {
        "count": 12,
        "min": "b38520",
        "max": "b38531"
      },
      "E3211": {
        "count": 12,
        "min": "b38532",
        "max": "b38543"
      },
      "E3212": {
        "count": 12,
        "min": "b38544",
        "max": "b38555"
      },
      "E3213": {
        "count": 12,
        "min": "b38556",
        "max": "b38567"
      },
      "E3214": {
        "count": 12,
        "min": "b38568",
        "max": "b38579"
      },
      "E3215": {
        "count": 12,
        "min": "b38580",
        "max": "b38591"
      },
      "E3216": {
        "count": 12,
        "min": "b38592",
        "max": "b38603"
      },
      "E3217": {
        "count": 12,
        "min": "b38604",
        "max": "b38615"
      },
      "E3218": {
        "count": 12,
        "min": "b38616",
        "max": "b38627"
      },
      "E3219": {
        "count": 12,
        "min": "b38628",
        "max": "b38639"
      },
      "E3220": {
        "count": 12,
        "min": "b38640",
        "max": "b38651"
      },
      "E3221": {
        "count": 12,
        "min": "b38652",
        "max": "b38663"
      },
      "E3222": {
        "count": 12,
        "min": "b38664",
        "max": "b38675"
      },
      "E3223": {
        "count": 12,
        "min": "b38676",
        "max": "b38687"
      },
      "E3224": {
        "count": 12,
        "min": "b38688",
        "max": "b38699"
      },
      "E3225": {
        "count": 12,
        "min": "b38700",
        "max": "b38711"
      },
      "E3226": {
        "count": 12,
        "min": "b38712",
        "max": "b38723"
      },
      "E3227": {
        "count": 12,
        "min": "b38724",
        "max": "b38735"
      },
      "E3228": {
        "count": 12,
        "min": "b38736",
        "max": "b38747"
      },
      "E3229": {
        "count": 12,
        "min": "b38748",
        "max": "b38759"
      },
      "E3230": {
        "count": 12,
        "min": "b38760",
        "max": "b38771"
      },
      "E3231": {
        "count": 12,
        "min": "b38772",
        "max": "b38783"
      },
      "E3232": {
        "count": 12,
        "min": "b38784",
        "max": "b38795"
      },
      "E3233": {
        "count": 12,
        "min": "b38796",
        "max": "b38807"
      },
      "E3234": {
        "count": 12,
        "min": "b38808",
        "max": "b38819"
      },
      "E3235": {
        "count": 12,
        "min": "b38820",
        "max": "b38831"
      },
      "E3236": {
        "count": 12,
        "min": "b38832",
        "max": "b38843"
      },
      "E3237": {
        "count": 12,
        "min": "b38844",
        "max": "b38855"
      },
      "E3238": {
        "count": 12,
        "min": "b38856",
        "max": "b38867"
      },
      "E3239": {
        "count": 12,
        "min": "b38868",
        "max": "b38879"
      },
      "E3240": {
        "count": 12,
        "min": "b38880",
        "max": "b38891"
      },
      "E3241": {
        "count": 12,
        "min": "b38892",
        "max": "b38903"
      },
      "E3242": {
        "count": 12,
        "min": "b38904",
        "max": "b38915"
      },
      "E3243": {
        "count": 12,
        "min": "b38916",
        "max": "b38927"
      },
      "E3244": {
        "count": 12,
        "min": "b38928",
        "max": "b38939"
      },
      "E3245": {
        "count": 12,
        "min": "b38940",
        "max": "b38951"
      },
      "E3246": {
        "count": 12,
        "min": "b38952",
        "max": "b38963"
      },
      "E3247": {
        "count": 12,
        "min": "b38964",
        "max": "b38975"
      },
      "E3248": {
        "count": 12,
        "min": "b38976",
        "max": "b38987"
      },
      "E3249": {
        "count": 12,
        "min": "b38988",
        "max": "b38999"
      },
      "E3250": {
        "count": 12,
        "min": "b39000",
        "max": "b39011"
      },
      "E3251": {
        "count": 12,
        "min": "b39012",
        "max": "b39023"
      },
      "E3252": {
        "count": 12,
        "min": "b39024",
        "max": "b39035"
      },
      "E3253": {
        "count": 12,
        "min": "b39036",
        "max": "b39047"
      },
      "E3254": {
        "count": 12,
        "min": "b39048",
        "max": "b39059"
      },
      "E3255": {
        "count": 12,
        "min": "b39060",
        "max": "b39071"
      },
      "E3256": {
        "count": 12,
        "min": "b39072",
        "max": "b39083"
      },
      "E3257": {
        "count": 12,
        "min": "b39084",
        "max": "b39095"
      },
      "E3258": {
        "count": 12,
        "min": "b39096",
        "max": "b39107"
      },
      "E3259": {
        "count": 12,
        "min": "b39108",
        "max": "b39119"
      },
      "E3260": {
        "count": 12,
        "min": "b39120",
        "max": "b39131"
      },
      "E3261": {
        "count": 12,
        "min": "b39132",
        "max": "b39143"
      },
      "E3262": {
        "count": 12,
        "min": "b39144",
        "max": "b39155"
      },
      "E3263": {
        "count": 12,
        "min": "b39156",
        "max": "b39167"
      },
      "E3264": {
        "count": 12,
        "min": "b39168",
        "max": "b39179"
      },
      "E3265": {
        "count": 12,
        "min": "b39180",
        "max": "b39191"
      },
      "E3266": {
        "count": 12,
        "min": "b39192",
        "max": "b39203"
      },
      "E3267": {
        "count": 12,
        "min": "b39204",
        "max": "b39215"
      },
      "E3268": {
        "count": 12,
        "min": "b39216",
        "max": "b39227"
      },
      "E3269": {
        "count": 12,
        "min": "b39228",
        "max": "b39239"
      },
      "E3270": {
        "count": 12,
        "min": "b39240",
        "max": "b39251"
      },
      "E3271": {
        "count": 12,
        "min": "b39252",
        "max": "b39263"
      },
      "E3272": {
        "count": 12,
        "min": "b39264",
        "max": "b39275"
      },
      "E3273": {
        "count": 12,
        "min": "b39276",
        "max": "b39287"
      },
      "E3274": {
        "count": 12,
        "min": "b39288",
        "max": "b39299"
      },
      "E3275": {
        "count": 12,
        "min": "b39300",
        "max": "b39311"
      },
      "E3276": {
        "count": 12,
        "min": "b39312",
        "max": "b39323"
      },
      "E3277": {
        "count": 12,
        "min": "b39324",
        "max": "b39335"
      },
      "E3278": {
        "count": 12,
        "min": "b39336",
        "max": "b39347"
      },
      "E3279": {
        "count": 12,
        "min": "b39348",
        "max": "b39359"
      },
      "E3280": {
        "count": 12,
        "min": "b39360",
        "max": "b39371"
      },
      "E3281": {
        "count": 12,
        "min": "b39372",
        "max": "b39383"
      },
      "E3282": {
        "count": 12,
        "min": "b39384",
        "max": "b39395"
      },
      "E3283": {
        "count": 12,
        "min": "b39396",
        "max": "b39407"
      },
      "E3284": {
        "count": 12,
        "min": "b39408",
        "max": "b39419"
      },
      "E3285": {
        "count": 12,
        "min": "b39420",
        "max": "b39431"
      },
      "E3286": {
        "count": 12,
        "min": "b39432",
        "max": "b39443"
      },
      "E3287": {
        "count": 12,
        "min": "b39444",
        "max": "b39455"
      },
      "E3288": {
        "count": 12,
        "min": "b39456",
        "max": "b39467"
      },
      "E3289": {
        "count": 12,
        "min": "b39468",
        "max": "b39479"
      },
      "E3290": {
        "count": 12,
        "min": "b39480",
        "max": "b39491"
      },
      "E3291": {
        "count": 12,
        "min": "b39492",
        "max": "b39503"
      },
      "E3292": {
        "count": 12,
        "min": "b39504",
        "max": "b39515"
      },
      "E3293": {
        "count": 12,
        "min": "b39516",
        "max": "b39527"
      },
      "E3294": {
        "count": 12,
        "min": "b39528",
        "max": "b39539"
      },
      "E3295": {
        "count": 12,
        "min": "b39540",
        "max": "b39551"
      },
      "E3296": {
        "count": 12,
        "min": "b39552",
        "max": "b39563"
      },
      "E3297": {
        "count": 12,
        "min": "b39564",
        "max": "b39575"
      },
      "E3298": {
        "count": 12,
        "min": "b39576",
        "max": "b39587"
      },
      "E3299": {
        "count": 12,
        "min": "b39588",
        "max": "b39599"
      },
      "E3300": {
        "count": 12,
        "min": "b39600",
        "max": "b39611"
      },
      "E3301": {
        "count": 12,
        "min": "b39612",
        "max": "b39623"
      },
      "E3302": {
        "count": 12,
        "min": "b39624",
        "max": "b39635"
      },
      "E3303": {
        "count": 12,
        "min": "b39636",
        "max": "b39647"
      },
      "E3304": {
        "count": 12,
        "min": "b39648",
        "max": "b39659"
      },
      "E3305": {
        "count": 12,
        "min": "b39660",
        "max": "b39671"
      },
      "E3306": {
        "count": 12,
        "min": "b39672",
        "max": "b39683"
      },
      "E3307": {
        "count": 12,
        "min": "b39684",
        "max": "b39695"
      },
      "E3308": {
        "count": 12,
        "min": "b39696",
        "max": "b39707"
      },
      "E3309": {
        "count": 12,
        "min": "b39708",
        "max": "b39719"
      },
      "E3310": {
        "count": 12,
        "min": "b39720",
        "max": "b39731"
      },
      "E3311": {
        "count": 12,
        "min": "b39732",
        "max": "b39743"
      },
      "E3312": {
        "count": 12,
        "min": "b39744",
        "max": "b39755"
      },
      "E3313": {
        "count": 12,
        "min": "b39756",
        "max": "b39767"
      },
      "E3314": {
        "count": 12,
        "min": "b39768",
        "max": "b39779"
      },
      "E3315": {
        "count": 12,
        "min": "b39780",
        "max": "b39791"
      },
      "E3316": {
        "count": 12,
        "min": "b39792",
        "max": "b39803"
      },
      "E3317": {
        "count": 12,
        "min": "b39804",
        "max": "b39815"
      },
      "E3318": {
        "count": 12,
        "min": "b39816",
        "max": "b39827"
      },
      "E3319": {
        "count": 12,
        "min": "b39828",
        "max": "b39839"
      },
      "E3320": {
        "count": 12,
        "min": "b39840",
        "max": "b39851"
      },
      "E3321": {
        "count": 12,
        "min": "b39852",
        "max": "b39863"
      },
      "E3322": {
        "count": 12,
        "min": "b39864",
        "max": "b39875"
      },
      "E3323": {
        "count": 12,
        "min": "b39876",
        "max": "b39887"
      },
      "E3324": {
        "count": 12,
        "min": "b39888",
        "max": "b39899"
      },
      "E3325": {
        "count": 12,
        "min": "b39900",
        "max": "b39911"
      },
      "E3326": {
        "count": 12,
        "min": "b39912",
        "max": "b39923"
      },
      "E3327": {
        "count": 12,
        "min": "b39924",
        "max": "b39935"
      },
      "E3328": {
        "count": 12,
        "min": "b39936",
        "max": "b39947"
      },
      "E3329": {
        "count": 12,
        "min": "b39948",
        "max": "b39959"
      },
      "E3330": {
        "count": 12,
        "min": "b39960",
        "max": "b39971"
      },
      "E3331": {
        "count": 12,
        "min": "b39972",
        "max": "b39983"
      },
      "E3332": {
        "count": 12,
        "min": "b39984",
        "max": "b39995"
      },
      "E3333": {
        "count": 12,
        "min": "b39996",
        "max": "b40007"
      },
      "E3334": {
        "count": 12,
        "min": "b40008",
        "max": "b40019"
      },
      "E3335": {
        "count": 12,
        "min": "b40020",
        "max": "b40031"
      },
      "E3336": {
        "count": 12,
        "min": "b40032",
        "max": "b40043"
      },
      "E3337": {
        "count": 12,
        "min": "b40044",
        "max": "b40055"
      },
      "E3338": {
        "count": 12,
        "min": "b40056",
        "max": "b40067"
      },
      "E3339": {
        "count": 12,
        "min": "b40068",
        "max": "b40079"
      },
      "E3340": {
        "count": 12,
        "min": "b40080",
        "max": "b40091"
      },
      "E3341": {
        "count": 12,
        "min": "b40092",
        "max": "b40103"
      },
      "E3342": {
        "count": 12,
        "min": "b40104",
        "max": "b40115"
      },
      "E3343": {
        "count": 12,
        "min": "b40116",
        "max": "b40127"
      },
      "E3344": {
        "count": 12,
        "min": "b40128",
        "max": "b40139"
      },
      "E3345": {
        "count": 12,
        "min": "b40140",
        "max": "b40151"
      },
      "E3346": {
        "count": 12,
        "min": "b40152",
        "max": "b40163"
      },
      "E3347": {
        "count": 12,
        "min": "b40164",
        "max": "b40175"
      },
      "E3348": {
        "count": 12,
        "min": "b40176",
        "max": "b40187"
      },
      "E3349": {
        "count": 12,
        "min": "b40188",
        "max": "b40199"
      },
      "E3350": {
        "count": 12,
        "min": "b40200",
        "max": "b40211"
      },
      "E3351": {
        "count": 12,
        "min": "b40212",
        "max": "b40223"
      },
      "E3352": {
        "count": 12,
        "min": "b40224",
        "max": "b40235"
      },
      "E3353": {
        "count": 12,
        "min": "b40236",
        "max": "b40247"
      },
      "E3354": {
        "count": 12,
        "min": "b40248",
        "max": "b40259"
      },
      "E3355": {
        "count": 12,
        "min": "b40260",
        "max": "b40271"
      },
      "E3356": {
        "count": 12,
        "min": "b40272",
        "max": "b40283"
      },
      "E3357": {
        "count": 12,
        "min": "b40284",
        "max": "b40295"
      },
      "E3358": {
        "count": 12,
        "min": "b40296",
        "max": "b40307"
      },
      "E3359": {
        "count": 12,
        "min": "b40308",
        "max": "b40319"
      },
      "E3360": {
        "count": 12,
        "min": "b40320",
        "max": "b40331"
      },
      "E3361": {
        "count": 12,
        "min": "b40332",
        "max": "b40343"
      },
      "E3362": {
        "count": 12,
        "min": "b40344",
        "max": "b40355"
      },
      "E3363": {
        "count": 12,
        "min": "b40356",
        "max": "b40367"
      },
      "E3364": {
        "count": 12,
        "min": "b40368",
        "max": "b40379"
      },
      "E3365": {
        "count": 12,
        "min": "b40380",
        "max": "b40391"
      },
      "E3366": {
        "count": 12,
        "min": "b40392",
        "max": "b40403"
      },
      "E3367": {
        "count": 12,
        "min": "b40404",
        "max": "b40415"
      },
      "E3368": {
        "count": 12,
        "min": "b40416",
        "max": "b40427"
      },
      "E3369": {
        "count": 12,
        "min": "b40428",
        "max": "b40439"
      },
      "E3370": {
        "count": 12,
        "min": "b40440",
        "max": "b40451"
      },
      "E3371": {
        "count": 12,
        "min": "b40452",
        "max": "b40463"
      },
      "E3372": {
        "count": 12,
        "min": "b40464",
        "max": "b40475"
      },
      "E3373": {
        "count": 12,
        "min": "b40476",
        "max": "b40487"
      },
      "E3374": {
        "count": 12,
        "min": "b40488",
        "max": "b40499"
      },
      "E3375": {
        "count": 12,
        "min": "b40500",
        "max": "b40511"
      },
      "E3376": {
        "count": 12,
        "min": "b40512",
        "max": "b40523"
      },
      "E3377": {
        "count": 12,
        "min": "b40524",
        "max": "b40535"
      },
      "E3378": {
        "count": 12,
        "min": "b40536",
        "max": "b40547"
      },
      "E3379": {
        "count": 12,
        "min": "b40548",
        "max": "b40559"
      },
      "E3380": {
        "count": 12,
        "min": "b40560",
        "max": "b40571"
      },
      "E3381": {
        "count": 12,
        "min": "b40572",
        "max": "b40583"
      },
      "E3382": {
        "count": 12,
        "min": "b40584",
        "max": "b40595"
      },
      "E3383": {
        "count": 12,
        "min": "b40596",
        "max": "b40607"
      },
      "E3384": {
        "count": 12,
        "min": "b40608",
        "max": "b40619"
      },
      "E3385": {
        "count": 12,
        "min": "b40620",
        "max": "b40631"
      },
      "E3386": {
        "count": 12,
        "min": "b40632",
        "max": "b40643"
      },
      "E3387": {
        "count": 12,
        "min": "b40644",
        "max": "b40655"
      },
      "E3388": {
        "count": 12,
        "min": "b40656",
        "max": "b40667"
      },
      "E3389": {
        "count": 12,
        "min": "b40668",
        "max": "b40679"
      },
      "E3390": {
        "count": 12,
        "min": "b40680",
        "max": "b40691"
      },
      "E3391": {
        "count": 12,
        "min": "b40692",
        "max": "b40703"
      },
      "E3392": {
        "count": 12,
        "min": "b40704",
        "max": "b40715"
      },
      "E3393": {
        "count": 12,
        "min": "b40716",
        "max": "b40727"
      },
      "E3394": {
        "count": 12,
        "min": "b40728",
        "max": "b40739"
      },
      "E3395": {
        "count": 12,
        "min": "b40740",
        "max": "b40751"
      },
      "E3396": {
        "count": 12,
        "min": "b40752",
        "max": "b40763"
      },
      "E3397": {
        "count": 12,
        "min": "b40764",
        "max": "b40775"
      },
      "E3398": {
        "count": 12,
        "min": "b40776",
        "max": "b40787"
      },
      "E3399": {
        "count": 12,
        "min": "b40788",
        "max": "b40799"
      },
      "E3400": {
        "count": 12,
        "min": "b40800",
        "max": "b40811"
      },
      "E3401": {
        "count": 12,
        "min": "b40812",
        "max": "b40823"
      },
      "E3402": {
        "count": 12,
        "min": "b40824",
        "max": "b40835"
      },
      "E3403": {
        "count": 12,
        "min": "b40836",
        "max": "b40847"
      },
      "E3404": {
        "count": 12,
        "min": "b40848",
        "max": "b40859"
      },
      "E3405": {
        "count": 12,
        "min": "b40860",
        "max": "b40871"
      },
      "E3406": {
        "count": 12,
        "min": "b40872",
        "max": "b40883"
      },
      "E3407": {
        "count": 12,
        "min": "b40884",
        "max": "b40895"
      },
      "E3408": {
        "count": 12,
        "min": "b40896",
        "max": "b40907"
      },
      "E3409": {
        "count": 12,
        "min": "b40908",
        "max": "b40919"
      },
      "E3410": {
        "count": 12,
        "min": "b40920",
        "max": "b40931"
      },
      "E3411": {
        "count": 12,
        "min": "b40932",
        "max": "b40943"
      },
      "E3412": {
        "count": 12,
        "min": "b40944",
        "max": "b40955"
      },
      "E3413": {
        "count": 12,
        "min": "b40956",
        "max": "b40967"
      },
      "E3414": {
        "count": 12,
        "min": "b40968",
        "max": "b40979"
      },
      "E3415": {
        "count": 12,
        "min": "b40980",
        "max": "b40991"
      },
      "E3416": {
        "count": 12,
        "min": "b40992",
        "max": "b41003"
      },
      "E3417": {
        "count": 12,
        "min": "b41004",
        "max": "b41015"
      },
      "E3418": {
        "count": 12,
        "min": "b41016",
        "max": "b41027"
      },
      "E3419": {
        "count": 12,
        "min": "b41028",
        "max": "b41039"
      },
      "E3420": {
        "count": 12,
        "min": "b41040",
        "max": "b41051"
      },
      "E3421": {
        "count": 12,
        "min": "b41052",
        "max": "b41063"
      },
      "E3422": {
        "count": 12,
        "min": "b41064",
        "max": "b41075"
      },
      "E3423": {
        "count": 12,
        "min": "b41076",
        "max": "b41087"
      },
      "E3424": {
        "count": 12,
        "min": "b41088",
        "max": "b41099"
      },
      "E3425": {
        "count": 12,
        "min": "b41100",
        "max": "b41111"
      },
      "E3426": {
        "count": 12,
        "min": "b41112",
        "max": "b41123"
      },
      "E3427": {
        "count": 12,
        "min": "b41124",
        "max": "b41135"
      },
      "E3428": {
        "count": 12,
        "min": "b41136",
        "max": "b41147"
      },
      "E3429": {
        "count": 12,
        "min": "b41148",
        "max": "b41159"
      },
      "E3430": {
        "count": 12,
        "min": "b41160",
        "max": "b41171"
      },
      "E3431": {
        "count": 12,
        "min": "b41172",
        "max": "b41183"
      },
      "E3432": {
        "count": 12,
        "min": "b41184",
        "max": "b41195"
      },
      "E3433": {
        "count": 12,
        "min": "b41196",
        "max": "b41207"
      },
      "E3434": {
        "count": 12,
        "min": "b41208",
        "max": "b41219"
      },
      "E3435": {
        "count": 12,
        "min": "b41220",
        "max": "b41231"
      },
      "E3436": {
        "count": 12,
        "min": "b41232",
        "max": "b41243"
      },
      "E3437": {
        "count": 12,
        "min": "b41244",
        "max": "b41255"
      },
      "E3438": {
        "count": 12,
        "min": "b41256",
        "max": "b41267"
      },
      "E3439": {
        "count": 12,
        "min": "b41268",
        "max": "b41279"
      },
      "E3440": {
        "count": 12,
        "min": "b41280",
        "max": "b41291"
      },
      "E3441": {
        "count": 12,
        "min": "b41292",
        "max": "b41303"
      },
      "E3442": {
        "count": 12,
        "min": "b41304",
        "max": "b41315"
      },
      "E3443": {
        "count": 12,
        "min": "b41316",
        "max": "b41327"
      },
      "E3444": {
        "count": 12,
        "min": "b41328",
        "max": "b41339"
      },
      "E3445": {
        "count": 12,
        "min": "b41340",
        "max": "b41351"
      },
      "E3446": {
        "count": 12,
        "min": "b41352",
        "max": "b41363"
      },
      "E3447": {
        "count": 12,
        "min": "b41364",
        "max": "b41375"
      },
      "E3448": {
        "count": 12,
        "min": "b41376",
        "max": "b41387"
      },
      "E3449": {
        "count": 12,
        "min": "b41388",
        "max": "b41399"
      },
      "E3450": {
        "count": 12,
        "min": "b41400",
        "max": "b41411"
      },
      "E3451": {
        "count": 12,
        "min": "b41412",
        "max": "b41423"
      },
      "E3452": {
        "count": 12,
        "min": "b41424",
        "max": "b41435"
      },
      "E3453": {
        "count": 12,
        "min": "b41436",
        "max": "b41447"
      },
      "E3454": {
        "count": 12,
        "min": "b41448",
        "max": "b41459"
      },
      "E3455": {
        "count": 12,
        "min": "b41460",
        "max": "b41471"
      },
      "E3456": {
        "count": 12,
        "min": "b41472",
        "max": "b41483"
      },
      "E3457": {
        "count": 12,
        "min": "b41484",
        "max": "b41495"
      },
      "E3458": {
        "count": 12,
        "min": "b41496",
        "max": "b41507"
      },
      "E3459": {
        "count": 12,
        "min": "b41508",
        "max": "b41519"
      },
      "E3460": {
        "count": 12,
        "min": "b41520",
        "max": "b41531"
      },
      "E3461": {
        "count": 12,
        "min": "b41532",
        "max": "b41543"
      },
      "E3462": {
        "count": 12,
        "min": "b41544",
        "max": "b41555"
      },
      "E3463": {
        "count": 12,
        "min": "b41556",
        "max": "b41567"
      },
      "E3464": {
        "count": 12,
        "min": "b41568",
        "max": "b41579"
      },
      "E3465": {
        "count": 12,
        "min": "b41580",
        "max": "b41591"
      },
      "E3466": {
        "count": 12,
        "min": "b41592",
        "max": "b41603"
      },
      "E3467": {
        "count": 12,
        "min": "b41604",
        "max": "b41615"
      },
      "E3468": {
        "count": 12,
        "min": "b41616",
        "max": "b41627"
      },
      "E3469": {
        "count": 12,
        "min": "b41628",
        "max": "b41639"
      },
      "E3470": {
        "count": 12,
        "min": "b41640",
        "max": "b41651"
      },
      "E3471": {
        "count": 12,
        "min": "b41652",
        "max": "b41663"
      },
      "E3472": {
        "count": 12,
        "min": "b41664",
        "max": "b41675"
      },
      "E3473": {
        "count": 12,
        "min": "b41676",
        "max": "b41687"
      },
      "E3474": {
        "count": 12,
        "min": "b41688",
        "max": "b41699"
      },
      "E3475": {
        "count": 12,
        "min": "b41700",
        "max": "b41711"
      },
      "E3476": {
        "count": 12,
        "min": "b41712",
        "max": "b41723"
      },
      "E3477": {
        "count": 12,
        "min": "b41724",
        "max": "b41735"
      },
      "E3478": {
        "count": 12,
        "min": "b41736",
        "max": "b41747"
      },
      "E3479": {
        "count": 12,
        "min": "b41748",
        "max": "b41759"
      },
      "E3480": {
        "count": 12,
        "min": "b41760",
        "max": "b41771"
      },
      "E3481": {
        "count": 12,
        "min": "b41772",
        "max": "b41783"
      },
      "E3482": {
        "count": 12,
        "min": "b41784",
        "max": "b41795"
      },
      "E3483": {
        "count": 12,
        "min": "b41796",
        "max": "b41807"
      },
      "E3484": {
        "count": 12,
        "min": "b41808",
        "max": "b41819"
      },
      "E3485": {
        "count": 12,
        "min": "b41820",
        "max": "b41831"
      },
      "E3486": {
        "count": 12,
        "min": "b41832",
        "max": "b41843"
      },
      "E3487": {
        "count": 12,
        "min": "b41844",
        "max": "b41855"
      },
      "E3488": {
        "count": 12,
        "min": "b41856",
        "max": "b41867"
      },
      "E3489": {
        "count": 12,
        "min": "b41868",
        "max": "b41879"
      },
      "E3490": {
        "count": 12,
        "min": "b41880",
        "max": "b41891"
      },
      "E3491": {
        "count": 12,
        "min": "b41892",
        "max": "b41903"
      },
      "E3492": {
        "count": 12,
        "min": "b41904",
        "max": "b41915"
      },
      "E3493": {
        "count": 12,
        "min": "b41916",
        "max": "b41927"
      },
      "E3494": {
        "count": 12,
        "min": "b41928",
        "max": "b41939"
      },
      "E3495": {
        "count": 12,
        "min": "b41940",
        "max": "b41951"
      },
      "E3496": {
        "count": 12,
        "min": "b41952",
        "max": "b41963"
      },
      "E3497": {
        "count": 12,
        "min": "b41964",
        "max": "b41975"
      },
      "E3498": {
        "count": 12,
        "min": "b41976",
        "max": "b41987"
      },
      "E3499": {
        "count": 12,
        "min": "b41988",
        "max": "b41999"
      },
      "E3500": {
        "count": 12,
        "min": "b42000",
        "max": "b42011"
      },
      "E3501": {
        "count": 12,
        "min": "b42012",
        "max": "b42023"
      },
      "E3502": {
        "count": 12,
        "min": "b42024",
        "max": "b42035"
      },
      "E3503": {
        "count": 12,
        "min": "b42036",
        "max": "b42047"
      },
      "E3504": {
        "count": 12,
        "min": "b42048",
        "max": "b42059"
      },
      "E3505": {
        "count": 12,
        "min": "b42060",
        "max": "b42071"
      },
      "E3506": {
        "count": 12,
        "min": "b42072",
        "max": "b42083"
      },
      "E3507": {
        "count": 12,
        "min": "b42084",
        "max": "b42095"
      },
      "E3508": {
        "count": 12,
        "min": "b42096",
        "max": "b42107"
      },
      "E3509": {
        "count": 12,
        "min": "b42108",
        "max": "b42119"
      },
      "E3510": {
        "count": 12,
        "min": "b42120",
        "max": "b42131"
      },
      "E3511": {
        "count": 12,
        "min": "b42132",
        "max": "b42143"
      },
      "E3512": {
        "count": 12,
        "min": "b42144",
        "max": "b42155"
      },
      "E3513": {
        "count": 12,
        "min": "b42156",
        "max": "b42167"
      },
      "E3514": {
        "count": 12,
        "min": "b42168",
        "max": "b42179"
      },
      "E3515": {
        "count": 12,
        "min": "b42180",
        "max": "b42191"
      },
      "E3516": {
        "count": 12,
        "min": "b42192",
        "max": "b42203"
      },
      "E3517": {
        "count": 12,
        "min": "b42204",
        "max": "b42215"
      },
      "E3518": {
        "count": 12,
        "min": "b42216",
        "max": "b42227"
      },
      "E3519": {
        "count": 12,
        "min": "b42228",
        "max": "b42239"
      },
      "E3520": {
        "count": 12,
        "min": "b42240",
        "max": "b42251"
      },
      "E3521": {
        "count": 12,
        "min": "b42252",
        "max": "b42263"
      },
      "E3522": {
        "count": 12,
        "min": "b42264",
        "max": "b42275"
      },
      "E3523": {
        "count": 12,
        "min": "b42276",
        "max": "b42287"
      },
      "E3524": {
        "count": 12,
        "min": "b42288",
        "max": "b42299"
      },
      "E3525": {
        "count": 12,
        "min": "b42300",
        "max": "b42311"
      },
      "E3526": {
        "count": 12,
        "min": "b42312",
        "max": "b42323"
      },
      "E3527": {
        "count": 12,
        "min": "b42324",
        "max": "b42335"
      },
      "E3528": {
        "count": 12,
        "min": "b42336",
        "max": "b42347"
      },
      "E3529": {
        "count": 12,
        "min": "b42348",
        "max": "b42359"
      },
      "E3530": {
        "count": 12,
        "min": "b42360",
        "max": "b42371"
      },
      "E3531": {
        "count": 12,
        "min": "b42372",
        "max": "b42383"
      },
      "E3532": {
        "count": 12,
        "min": "b42384",
        "max": "b42395"
      },
      "E3533": {
        "count": 12,
        "min": "b42396",
        "max": "b42407"
      },
      "E3534": {
        "count": 12,
        "min": "b42408",
        "max": "b42419"
      },
      "E3535": {
        "count": 12,
        "min": "b42420",
        "max": "b42431"
      },
      "E3536": {
        "count": 12,
        "min": "b42432",
        "max": "b42443"
      },
      "E3537": {
        "count": 12,
        "min": "b42444",
        "max": "b42455"
      },
      "E3538": {
        "count": 12,
        "min": "b42456",
        "max": "b42467"
      },
      "E3539": {
        "count": 12,
        "min": "b42468",
        "max": "b42479"
      },
      "E3540": {
        "count": 12,
        "min": "b42480",
        "max": "b42491"
      },
      "E3541": {
        "count": 12,
        "min": "b42492",
        "max": "b42503"
      },
      "E3542": {
        "count": 12,
        "min": "b42504",
        "max": "b42515"
      },
      "E3543": {
        "count": 12,
        "min": "b42516",
        "max": "b42527"
      },
      "E3544": {
        "count": 12,
        "min": "b42528",
        "max": "b42539"
      },
      "E3545": {
        "count": 12,
        "min": "b42540",
        "max": "b42551"
      },
      "E3546": {
        "count": 12,
        "min": "b42552",
        "max": "b42563"
      },
      "E3547": {
        "count": 12,
        "min": "b42564",
        "max": "b42575"
      },
      "E3548": {
        "count": 12,
        "min": "b42576",
        "max": "b42587"
      },
      "E3549": {
        "count": 12,
        "min": "b42588",
        "max": "b42599"
      },
      "E3550": {
        "count": 12,
        "min": "b42600",
        "max": "b42611"
      },
      "E3551": {
        "count": 12,
        "min": "b42612",
        "max": "b42623"
      },
      "E3552": {
        "count": 12,
        "min": "b42624",
        "max": "b42635"
      },
      "E3553": {
        "count": 12,
        "min": "b42636",
        "max": "b42647"
      },
      "E3554": {
        "count": 12,
        "min": "b42648",
        "max": "b42659"
      },
      "E3555": {
        "count": 12,
        "min": "b42660",
        "max": "b42671"
      },
      "E3556": {
        "count": 12,
        "min": "b42672",
        "max": "b42683"
      },
      "E3557": {
        "count": 12,
        "min": "b42684",
        "max": "b42695"
      },
      "E3558": {
        "count": 12,
        "min": "b42696",
        "max": "b42707"
      },
      "E3559": {
        "count": 12,
        "min": "b42708",
        "max": "b42719"
      },
      "E3560": {
        "count": 12,
        "min": "b42720",
        "max": "b42731"
      },
      "E3561": {
        "count": 12,
        "min": "b42732",
        "max": "b42743"
      },
      "E3562": {
        "count": 12,
        "min": "b42744",
        "max": "b42755"
      },
      "E3563": {
        "count": 12,
        "min": "b42756",
        "max": "b42767"
      },
      "E3564": {
        "count": 12,
        "min": "b42768",
        "max": "b42779"
      },
      "E3565": {
        "count": 12,
        "min": "b42780",
        "max": "b42791"
      },
      "E3566": {
        "count": 12,
        "min": "b42792",
        "max": "b42803"
      },
      "E3567": {
        "count": 12,
        "min": "b42804",
        "max": "b42815"
      },
      "E3568": {
        "count": 12,
        "min": "b42816",
        "max": "b42827"
      },
      "E3569": {
        "count": 12,
        "min": "b42828",
        "max": "b42839"
      },
      "E3570": {
        "count": 12,
        "min": "b42840",
        "max": "b42851"
      },
      "E3571": {
        "count": 12,
        "min": "b42852",
        "max": "b42863"
      },
      "E3572": {
        "count": 12,
        "min": "b42864",
        "max": "b42875"
      },
      "E3573": {
        "count": 12,
        "min": "b42876",
        "max": "b42887"
      },
      "E3574": {
        "count": 12,
        "min": "b42888",
        "max": "b42899"
      },
      "E3575": {
        "count": 12,
        "min": "b42900",
        "max": "b42911"
      },
      "E3576": {
        "count": 12,
        "min": "b42912",
        "max": "b42923"
      },
      "E3577": {
        "count": 12,
        "min": "b42924",
        "max": "b42935"
      },
      "E3578": {
        "count": 12,
        "min": "b42936",
        "max": "b42947"
      },
      "E3579": {
        "count": 12,
        "min": "b42948",
        "max": "b42959"
      },
      "E3580": {
        "count": 12,
        "min": "b42960",
        "max": "b42971"
      },
      "E3581": {
        "count": 12,
        "min": "b42972",
        "max": "b42983"
      },
      "E3582": {
        "count": 12,
        "min": "b42984",
        "max": "b42995"
      },
      "E3583": {
        "count": 12,
        "min": "b42996",
        "max": "b43007"
      },
      "E3584": {
        "count": 12,
        "min": "b43008",
        "max": "b43019"
      },
      "E3585": {
        "count": 12,
        "min": "b43020",
        "max": "b43031"
      },
      "E3586": {
        "count": 12,
        "min": "b43032",
        "max": "b43043"
      },
      "E3587": {
        "count": 12,
        "min": "b43044",
        "max": "b43055"
      },
      "E3588": {
        "count": 12,
        "min": "b43056",
        "max": "b43067"
      },
      "E3589": {
        "count": 12,
        "min": "b43068",
        "max": "b43079"
      },
      "E3590": {
        "count": 12,
        "min": "b43080",
        "max": "b43091"
      },
      "E3591": {
        "count": 12,
        "min": "b43092",
        "max": "b43103"
      },
      "E3592": {
        "count": 12,
        "min": "b43104",
        "max": "b43115"
      },
      "E3593": {
        "count": 12,
        "min": "b43116",
        "max": "b43127"
      },
      "E3594": {
        "count": 12,
        "min": "b43128",
        "max": "b43139"
      },
      "E3595": {
        "count": 12,
        "min": "b43140",
        "max": "b43151"
      },
      "E3596": {
        "count": 12,
        "min": "b43152",
        "max": "b43163"
      },
      "E3597": {
        "count": 12,
        "min": "b43164",
        "max": "b43175"
      },
      "E3598": {
        "count": 12,
        "min": "b43176",
        "max": "b43187"
      },
      "E3599": {
        "count": 12,
        "min": "b43188",
        "max": "b43199"
      },
      "E3600": {
        "count": 12,
        "min": "b43200",
        "max": "b43211"
      },
      "E3601": {
        "count": 12,
        "min": "b43212",
        "max": "b43223"
      },
      "E3602": {
        "count": 12,
        "min": "b43224",
        "max": "b43235"
      },
      "E3603": {
        "count": 12,
        "min": "b43236",
        "max": "b43247"
      },
      "E3604": {
        "count": 12,
        "min": "b43248",
        "max": "b43259"
      },
      "E3605": {
        "count": 12,
        "min": "b43260",
        "max": "b43271"
      },
      "E3606": {
        "count": 12,
        "min": "b43272",
        "max": "b43283"
      },
      "E3607": {
        "count": 12,
        "min": "b43284",
        "max": "b43295"
      },
      "E3608": {
        "count": 12,
        "min": "b43296",
        "max": "b43307"
      },
      "E3609": {
        "count": 12,
        "min": "b43308",
        "max": "b43319"
      },
      "E3610": {
        "count": 12,
        "min": "b43320",
        "max": "b43331"
      },
      "E3611": {
        "count": 12,
        "min": "b43332",
        "max": "b43343"
      },
      "E3612": {
        "count": 12,
        "min": "b43344",
        "max": "b43355"
      },
      "E3613": {
        "count": 12,
        "min": "b43356",
        "max": "b43367"
      },
      "E3614": {
        "count": 12,
        "min": "b43368",
        "max": "b43379"
      },
      "E3615": {
        "count": 12,
        "min": "b43380",
        "max": "b43391"
      },
      "E3616": {
        "count": 12,
        "min": "b43392",
        "max": "b43403"
      },
      "E3617": {
        "count": 12,
        "min": "b43404",
        "max": "b43415"
      },
      "E3618": {
        "count": 12,
        "min": "b43416",
        "max": "b43427"
      },
      "E3619": {
        "count": 12,
        "min": "b43428",
        "max": "b43439"
      },
      "E3620": {
        "count": 12,
        "min": "b43440",
        "max": "b43451"
      },
      "E3621": {
        "count": 12,
        "min": "b43452",
        "max": "b43463"
      },
      "E3622": {
        "count": 12,
        "min": "b43464",
        "max": "b43475"
      },
      "E3623": {
        "count": 12,
        "min": "b43476",
        "max": "b43487"
      },
      "E3624": {
        "count": 12,
        "min": "b43488",
        "max": "b43499"
      },
      "E3625": {
        "count": 12,
        "min": "b43500",
        "max": "b43511"
      },
      "E3626": {
        "count": 12,
        "min": "b43512",
        "max": "b43523"
      },
      "E3627": {
        "count": 12,
        "min": "b43524",
        "max": "b43535"
      },
      "E3628": {
        "count": 12,
        "min": "b43536",
        "max": "b43547"
      },
      "E3629": {
        "count": 12,
        "min": "b43548",
        "max": "b43559"
      },
      "E3630": {
        "count": 12,
        "min": "b43560",
        "max": "b43571"
      },
      "E3631": {
        "count": 12,
        "min": "b43572",
        "max": "b43583"
      },
      "E3632": {
        "count": 12,
        "min": "b43584",
        "max": "b43595"
      },
      "E3633": {
        "count": 12,
        "min": "b43596",
        "max": "b43607"
      },
      "E3634": {
        "count": 12,
        "min": "b43608",
        "max": "b43619"
      },
      "E3635": {
        "count": 12,
        "min": "b43620",
        "max": "b43631"
      },
      "E3636": {
        "count": 12,
        "min": "b43632",
        "max": "b43643"
      },
      "E3637": {
        "count": 12,
        "min": "b43644",
        "max": "b43655"
      },
      "E3638": {
        "count": 12,
        "min": "b43656",
        "max": "b43667"
      },
      "E3639": {
        "count": 12,
        "min": "b43668",
        "max": "b43679"
      },
      "E3640": {
        "count": 12,
        "min": "b43680",
        "max": "b43691"
      },
      "E3641": {
        "count": 12,
        "min": "b43692",
        "max": "b43703"
      },
      "E3642": {
        "count": 12,
        "min": "b43704",
        "max": "b43715"
      },
      "E3643": {
        "count": 12,
        "min": "b43716",
        "max": "b43727"
      },
      "E3644": {
        "count": 12,
        "min": "b43728",
        "max": "b43739"
      },
      "E3645": {
        "count": 12,
        "min": "b43740",
        "max": "b43751"
      },
      "E3646": {
        "count": 12,
        "min": "b43752",
        "max": "b43763"
      },
      "E3647": {
        "count": 12,
        "min": "b43764",
        "max": "b43775"
      },
      "E3648": {
        "count": 12,
        "min": "b43776",
        "max": "b43787"
      },
      "E3649": {
        "count": 12,
        "min": "b43788",
        "max": "b43799"
      },
      "E3650": {
        "count": 12,
        "min": "b43800",
        "max": "b43811"
      },
      "E3651": {
        "count": 12,
        "min": "b43812",
        "max": "b43823"
      },
      "E3652": {
        "count": 12,
        "min": "b43824",
        "max": "b43835"
      },
      "E3653": {
        "count": 12,
        "min": "b43836",
        "max": "b43847"
      },
      "E3654": {
        "count": 12,
        "min": "b43848",
        "max": "b43859"
      },
      "E3655": {
        "count": 12,
        "min": "b43860",
        "max": "b43871"
      },
      "E3656": {
        "count": 12,
        "min": "b43872",
        "max": "b43883"
      },
      "E3657": {
        "count": 12,
        "min": "b43884",
        "max": "b43895"
      },
      "E3658": {
        "count": 12,
        "min": "b43896",
        "max": "b43907"
      },
      "E3659": {
        "count": 12,
        "min": "b43908",
        "max": "b43919"
      },
      "E3660": {
        "count": 12,
        "min": "b43920",
        "max": "b43931"
      },
      "E3661": {
        "count": 12,
        "min": "b43932",
        "max": "b43943"
      },
      "E3662": {
        "count": 12,
        "min": "b43944",
        "max": "b43955"
      },
      "E3663": {
        "count": 12,
        "min": "b43956",
        "max": "b43967"
      },
      "E3664": {
        "count": 12,
        "min": "b43968",
        "max": "b43979"
      },
      "E3665": {
        "count": 12,
        "min": "b43980",
        "max": "b43991"
      },
      "E3666": {
        "count": 12,
        "min": "b43992",
        "max": "b44003"
      },
      "E3667": {
        "count": 12,
        "min": "b44004",
        "max": "b44015"
      },
      "E3668": {
        "count": 12,
        "min": "b44016",
        "max": "b44027"
      },
      "E3669": {
        "count": 12,
        "min": "b44028",
        "max": "b44039"
      },
      "E3670": {
        "count": 12,
        "min": "b44040",
        "max": "b44051"
      },
      "E3671": {
        "count": 12,
        "min": "b44052",
        "max": "b44063"
      },
      "E3672": {
        "count": 12,
        "min": "b44064",
        "max": "b44075"
      },
      "E3673": {
        "count": 12,
        "min": "b44076",
        "max": "b44087"
      },
      "E3674": {
        "count": 12,
        "min": "b44088",
        "max": "b44099"
      },
      "E3675": {
        "count": 12,
        "min": "b44100",
        "max": "b44111"
      },
      "E3676": {
        "count": 12,
        "min": "b44112",
        "max": "b44123"
      },
      "E3677": {
        "count": 12,
        "min": "b44124",
        "max": "b44135"
      },
      "E3678": {
        "count": 12,
        "min": "b44136",
        "max": "b44147"
      },
      "E3679": {
        "count": 12,
        "min": "b44148",
        "max": "b44159"
      },
      "E3680": {
        "count": 12,
        "min": "b44160",
        "max": "b44171"
      },
      "E3681": {
        "count": 12,
        "min": "b44172",
        "max": "b44183"
      },
      "E3682": {
        "count": 12,
        "min": "b44184",
        "max": "b44195"
      },
      "E3683": {
        "count": 12,
        "min": "b44196",
        "max": "b44207"
      },
      "E3684": {
        "count": 12,
        "min": "b44208",
        "max": "b44219"
      },
      "E3685": {
        "count": 12,
        "min": "b44220",
        "max": "b44231"
      },
      "E3686": {
        "count": 12,
        "min": "b44232",
        "max": "b44243"
      },
      "E3687": {
        "count": 12,
        "min": "b44244",
        "max": "b44255"
      },
      "E3688": {
        "count": 12,
        "min": "b44256",
        "max": "b44267"
      },
      "E3689": {
        "count": 12,
        "min": "b44268",
        "max": "b44279"
      },
      "E3690": {
        "count": 12,
        "min": "b44280",
        "max": "b44291"
      },
      "E3691": {
        "count": 12,
        "min": "b44292",
        "max": "b44303"
      },
      "E3692": {
        "count": 12,
        "min": "b44304",
        "max": "b44315"
      },
      "E3693": {
        "count": 12,
        "min": "b44316",
        "max": "b44327"
      },
      "E3694": {
        "count": 12,
        "min": "b44328",
        "max": "b44339"
      },
      "E3695": {
        "count": 12,
        "min": "b44340",
        "max": "b44351"
      },
      "E3696": {
        "count": 12,
        "min": "b44352",
        "max": "b44363"
      },
      "E3697": {
        "count": 12,
        "min": "b44364",
        "max": "b44375"
      },
      "E3698": {
        "count": 12,
        "min": "b44376",
        "max": "b44387"
      },
      "E3699": {
        "count": 12,
        "min": "b44388",
        "max": "b44399"
      },
      "E3700": {
        "count": 12,
        "min": "b44400",
        "max": "b44411"
      },
      "E3701": {
        "count": 12,
        "min": "b44412",
        "max": "b44423"
      },
      "E3702": {
        "count": 12,
        "min": "b44424",
        "max": "b44435"
      },
      "E3703": {
        "count": 12,
        "min": "b44436",
        "max": "b44447"
      },
      "E3704": {
        "count": 12,
        "min": "b44448",
        "max": "b44459"
      },
      "E3705": {
        "count": 12,
        "min": "b44460",
        "max": "b44471"
      },
      "E3706": {
        "count": 12,
        "min": "b44472",
        "max": "b44483"
      },
      "E3707": {
        "count": 12,
        "min": "b44484",
        "max": "b44495"
      },
      "E3708": {
        "count": 12,
        "min": "b44496",
        "max": "b44507"
      },
      "E3709": {
        "count": 12,
        "min": "b44508",
        "max": "b44519"
      },
      "E3710": {
        "count": 12,
        "min": "b44520",
        "max": "b44531"
      },
      "E3711": {
        "count": 12,
        "min": "b44532",
        "max": "b44543"
      },
      "E3712": {
        "count": 12,
        "min": "b44544",
        "max": "b44555"
      },
      "E3713": {
        "count": 12,
        "min": "b44556",
        "max": "b44567"
      },
      "E3714": {
        "count": 12,
        "min": "b44568",
        "max": "b44579"
      },
      "E3715": {
        "count": 12,
        "min": "b44580",
        "max": "b44591"
      },
      "E3716": {
        "count": 12,
        "min": "b44592",
        "max": "b44603"
      },
      "E3717": {
        "count": 12,
        "min": "b44604",
        "max": "b44615"
      },
      "E3718": {
        "count": 12,
        "min": "b44616",
        "max": "b44627"
      },
      "E3719": {
        "count": 12,
        "min": "b44628",
        "max": "b44639"
      },
      "E3720": {
        "count": 12,
        "min": "b44640",
        "max": "b44651"
      },
      "E3721": {
        "count": 12,
        "min": "b44652",
        "max": "b44663"
      },
      "E3722": {
        "count": 12,
        "min": "b44664",
        "max": "b44675"
      },
      "E3723": {
        "count": 12,
        "min": "b44676",
        "max": "b44687"
      },
      "E3724": {
        "count": 12,
        "min": "b44688",
        "max": "b44699"
      },
      "E3725": {
        "count": 12,
        "min": "b44700",
        "max": "b44711"
      },
      "E3726": {
        "count": 12,
        "min": "b44712",
        "max": "b44723"
      },
      "E3727": {
        "count": 12,
        "min": "b44724",
        "max": "b44735"
      },
      "E3728": {
        "count": 12,
        "min": "b44736",
        "max": "b44747"
      },
      "E3729": {
        "count": 12,
        "min": "b44748",
        "max": "b44759"
      },
      "E3730": {
        "count": 12,
        "min": "b44760",
        "max": "b44771"
      },
      "E3731": {
        "count": 12,
        "min": "b44772",
        "max": "b44783"
      },
      "E3732": {
        "count": 12,
        "min": "b44784",
        "max": "b44795"
      },
      "E3733": {
        "count": 12,
        "min": "b44796",
        "max": "b44807"
      },
      "E3734": {
        "count": 12,
        "min": "b44808",
        "max": "b44819"
      },
      "E3735": {
        "count": 12,
        "min": "b44820",
        "max": "b44831"
      },
      "E3736": {
        "count": 12,
        "min": "b44832",
        "max": "b44843"
      },
      "E3737": {
        "count": 12,
        "min": "b44844",
        "max": "b44855"
      },
      "E3738": {
        "count": 12,
        "min": "b44856",
        "max": "b44867"
      },
      "E3739": {
        "count": 12,
        "min": "b44868",
        "max": "b44879"
      },
      "E3740": {
        "count": 12,
        "min": "b44880",
        "max": "b44891"
      },
      "E3741": {
        "count": 12,
        "min": "b44892",
        "max": "b44903"
      },
      "E3742": {
        "count": 12,
        "min": "b44904",
        "max": "b44915"
      },
      "E3743": {
        "count": 12,
        "min": "b44916",
        "max": "b44927"
      },
      "E3744": {
        "count": 12,
        "min": "b44928",
        "max": "b44939"
      },
      "E3745": {
        "count": 12,
        "min": "b44940",
        "max": "b44951"
      },
      "E3746": {
        "count": 12,
        "min": "b44952",
        "max": "b44963"
      },
      "E3747": {
        "count": 12,
        "min": "b44964",
        "max": "b44975"
      },
      "E3748": {
        "count": 12,
        "min": "b44976",
        "max": "b44987"
      },
      "E3749": {
        "count": 12,
        "min": "b44988",
        "max": "b44999"
      },
      "E3750": {
        "count": 12,
        "min": "b45000",
        "max": "b45011"
      },
      "E3751": {
        "count": 12,
        "min": "b45012",
        "max": "b45023"
      },
      "E3752": {
        "count": 12,
        "min": "b45024",
        "max": "b45035"
      },
      "E3753": {
        "count": 12,
        "min": "b45036",
        "max": "b45047"
      },
      "E3754": {
        "count": 12,
        "min": "b45048",
        "max": "b45059"
      },
      "E3755": {
        "count": 12,
        "min": "b45060",
        "max": "b45071"
      },
      "E3756": {
        "count": 12,
        "min": "b45072",
        "max": "b45083"
      },
      "E3757": {
        "count": 12,
        "min": "b45084",
        "max": "b45095"
      },
      "E3758": {
        "count": 12,
        "min": "b45096",
        "max": "b45107"
      },
      "E3759": {
        "count": 12,
        "min": "b45108",
        "max": "b45119"
      },
      "E3760": {
        "count": 12,
        "min": "b45120",
        "max": "b45131"
      },
      "E3761": {
        "count": 12,
        "min": "b45132",
        "max": "b45143"
      },
      "E3762": {
        "count": 12,
        "min": "b45144",
        "max": "b45155"
      },
      "E3763": {
        "count": 12,
        "min": "b45156",
        "max": "b45167"
      },
      "E3764": {
        "count": 12,
        "min": "b45168",
        "max": "b45179"
      },
      "E3765": {
        "count": 12,
        "min": "b45180",
        "max": "b45191"
      },
      "E3766": {
        "count": 12,
        "min": "b45192",
        "max": "b45203"
      },
      "E3767": {
        "count": 12,
        "min": "b45204",
        "max": "b45215"
      },
      "E3768": {
        "count": 12,
        "min": "b45216",
        "max": "b45227"
      },
      "E3769": {
        "count": 12,
        "min": "b45228",
        "max": "b45239"
      },
      "E3770": {
        "count": 12,
        "min": "b45240",
        "max": "b45251"
      },
      "E3771": {
        "count": 12,
        "min": "b45252",
        "max": "b45263"
      },
      "E3772": {
        "count": 12,
        "min": "b45264",
        "max": "b45275"
      },
      "E3773": {
        "count": 12,
        "min": "b45276",
        "max": "b45287"
      },
      "E3774": {
        "count": 12,
        "min": "b45288",
        "max": "b45299"
      },
      "E3775": {
        "count": 12,
        "min": "b45300",
        "max": "b45311"
      },
      "E3776": {
        "count": 12,
        "min": "b45312",
        "max": "b45323"
      },
      "E3777": {
        "count": 12,
        "min": "b45324",
        "max": "b45335"
      },
      "E3778": {
        "count": 12,
        "min": "b45336",
        "max": "b45347"
      },
      "E3779": {
        "count": 12,
        "min": "b45348",
        "max": "b45359"
      },
      "E3780": {
        "count": 12,
        "min": "b45360",
        "max": "b45371"
      },
      "E3781": {
        "count": 12,
        "min": "b45372",
        "max": "b45383"
      },
      "E3782": {
        "count": 12,
        "min": "b45384",
        "max": "b45395"
      },
      "E3783": {
        "count": 12,
        "min": "b45396",
        "max": "b45407"
      },
      "E3784": {
        "count": 12,
        "min": "b45408",
        "max": "b45419"
      },
      "E3785": {
        "count": 12,
        "min": "b45420",
        "max": "b45431"
      },
      "E3786": {
        "count": 12,
        "min": "b45432",
        "max": "b45443"
      },
      "E3787": {
        "count": 12,
        "min": "b45444",
        "max": "b45455"
      },
      "E3788": {
        "count": 12,
        "min": "b45456",
        "max": "b45467"
      },
      "E3789": {
        "count": 12,
        "min": "b45468",
        "max": "b45479"
      },
      "E3790": {
        "count": 12,
        "min": "b45480",
        "max": "b45491"
      },
      "E3791": {
        "count": 12,
        "min": "b45492",
        "max": "b45503"
      },
      "E3792": {
        "count": 12,
        "min": "b45504",
        "max": "b45515"
      },
      "E3793": {
        "count": 12,
        "min": "b45516",
        "max": "b45527"
      },
      "E3794": {
        "count": 12,
        "min": "b45528",
        "max": "b45539"
      },
      "E3795": {
        "count": 12,
        "min": "b45540",
        "max": "b45551"
      },
      "E3796": {
        "count": 12,
        "min": "b45552",
        "max": "b45563"
      },
      "E3797": {
        "count": 12,
        "min": "b45564",
        "max": "b45575"
      },
      "E3798": {
        "count": 12,
        "min": "b45576",
        "max": "b45587"
      },
      "E3799": {
        "count": 12,
        "min": "b45588",
        "max": "b45599"
      },
      "E3800": {
        "count": 12,
        "min": "b45600",
        "max": "b45611"
      },
      "E3801": {
        "count": 12,
        "min": "b45612",
        "max": "b45623"
      },
      "E3802": {
        "count": 12,
        "min": "b45624",
        "max": "b45635"
      },
      "E3803": {
        "count": 12,
        "min": "b45636",
        "max": "b45647"
      },
      "E3804": {
        "count": 12,
        "min": "b45648",
        "max": "b45659"
      },
      "E3805": {
        "count": 12,
        "min": "b45660",
        "max": "b45671"
      },
      "E3806": {
        "count": 12,
        "min": "b45672",
        "max": "b45683"
      },
      "E3807": {
        "count": 12,
        "min": "b45684",
        "max": "b45695"
      },
      "E3808": {
        "count": 12,
        "min": "b45696",
        "max": "b45707"
      },
      "E3809": {
        "count": 12,
        "min": "b45708",
        "max": "b45719"
      },
      "E3810": {
        "count": 12,
        "min": "b45720",
        "max": "b45731"
      },
      "E3811": {
        "count": 12,
        "min": "b45732",
        "max": "b45743"
      },
      "E3812": {
        "count": 12,
        "min": "b45744",
        "max": "b45755"
      },
      "E3813": {
        "count": 12,
        "min": "b45756",
        "max": "b45767"
      },
      "E3814": {
        "count": 12,
        "min": "b45768",
        "max": "b45779"
      },
      "E3815": {
        "count": 12,
        "min": "b45780",
        "max": "b45791"
      },
      "E3816": {
        "count": 12,
        "min": "b45792",
        "max": "b45803"
      },
      "E3817": {
        "count": 12,
        "min": "b45804",
        "max": "b45815"
      },
      "E3818": {
        "count": 12,
        "min": "b45816",
        "max": "b45827"
      },
      "E3819": {
        "count": 12,
        "min": "b45828",
        "max": "b45839"
      },
      "E3820": {
        "count": 12,
        "min": "b45840",
        "max": "b45851"
      },
      "E3821": {
        "count": 12,
        "min": "b45852",
        "max": "b45863"
      },
      "E3822": {
        "count": 12,
        "min": "b45864",
        "max": "b45875"
      },
      "E3823": {
        "count": 12,
        "min": "b45876",
        "max": "b45887"
      },
      "E3824": {
        "count": 12,
        "min": "b45888",
        "max": "b45899"
      },
      "E3825": {
        "count": 12,
        "min": "b45900",
        "max": "b45911"
      },
      "E3826": {
        "count": 12,
        "min": "b45912",
        "max": "b45923"
      },
      "E3827": {
        "count": 12,
        "min": "b45924",
        "max": "b45935"
      },
      "E3828": {
        "count": 12,
        "min": "b45936",
        "max": "b45947"
      },
      "E3829": {
        "count": 12,
        "min": "b45948",
        "max": "b45959"
      },
      "E3830": {
        "count": 12,
        "min": "b45960",
        "max": "b45971"
      },
      "E3831": {
        "count": 12,
        "min": "b45972",
        "max": "b45983"
      },
      "E3832": {
        "count": 12,
        "min": "b45984",
        "max": "b45995"
      },
      "E3833": {
        "count": 12,
        "min": "b45996",
        "max": "b46007"
      },
      "E3834": {
        "count": 12,
        "min": "b46008",
        "max": "b46019"
      },
      "E3835": {
        "count": 12,
        "min": "b46020",
        "max": "b46031"
      },
      "E3836": {
        "count": 12,
        "min": "b46032",
        "max": "b46043"
      },
      "E3837": {
        "count": 12,
        "min": "b46044",
        "max": "b46055"
      },
      "E3838": {
        "count": 12,
        "min": "b46056",
        "max": "b46067"
      },
      "E3839": {
        "count": 12,
        "min": "b46068",
        "max": "b46079"
      },
      "E3840": {
        "count": 12,
        "min": "b46080",
        "max": "b46091"
      },
      "E3841": {
        "count": 12,
        "min": "b46092",
        "max": "b46103"
      },
      "E3842": {
        "count": 12,
        "min": "b46104",
        "max": "b46115"
      },
      "E3843": {
        "count": 12,
        "min": "b46116",
        "max": "b46127"
      },
      "E3844": {
        "count": 12,
        "min": "b46128",
        "max": "b46139"
      },
      "E3845": {
        "count": 12,
        "min": "b46140",
        "max": "b46151"
      },
      "E3846": {
        "count": 12,
        "min": "b46152",
        "max": "b46163"
      },
      "E3847": {
        "count": 12,
        "min": "b46164",
        "max": "b46175"
      },
      "E3848": {
        "count": 12,
        "min": "b46176",
        "max": "b46187"
      },
      "E3849": {
        "count": 12,
        "min": "b46188",
        "max": "b46199"
      },
      "E3850": {
        "count": 12,
        "min": "b46200",
        "max": "b46211"
      },
      "E3851": {
        "count": 12,
        "min": "b46212",
        "max": "b46223"
      },
      "E3852": {
        "count": 12,
        "min": "b46224",
        "max": "b46235"
      },
      "E3853": {
        "count": 12,
        "min": "b46236",
        "max": "b46247"
      },
      "E3854": {
        "count": 12,
        "min": "b46248",
        "max": "b46259"
      },
      "E3855": {
        "count": 12,
        "min": "b46260",
        "max": "b46271"
      },
      "E3856": {
        "count": 12,
        "min": "b46272",
        "max": "b46283"
      },
      "E3857": {
        "count": 12,
        "min": "b46284",
        "max": "b46295"
      },
      "E3858": {
        "count": 12,
        "min": "b46296",
        "max": "b46307"
      },
      "E3859": {
        "count": 12,
        "min": "b46308",
        "max": "b46319"
      },
      "E3860": {
        "count": 12,
        "min": "b46320",
        "max": "b46331"
      },
      "E3861": {
        "count": 12,
        "min": "b46332",
        "max": "b46343"
      },
      "E3862": {
        "count": 12,
        "min": "b46344",
        "max": "b46355"
      },
      "E3863": {
        "count": 12,
        "min": "b46356",
        "max": "b46367"
      },
      "E3864": {
        "count": 12,
        "min": "b46368",
        "max": "b46379"
      },
      "E3865": {
        "count": 12,
        "min": "b46380",
        "max": "b46391"
      },
      "E3866": {
        "count": 12,
        "min": "b46392",
        "max": "b46403"
      },
      "E3867": {
        "count": 12,
        "min": "b46404",
        "max": "b46415"
      },
      "E3868": {
        "count": 12,
        "min": "b46416",
        "max": "b46427"
      },
      "E3869": {
        "count": 12,
        "min": "b46428",
        "max": "b46439"
      },
      "E3870": {
        "count": 12,
        "min": "b46440",
        "max": "b46451"
      },
      "E3871": {
        "count": 12,
        "min": "b46452",
        "max": "b46463"
      },
      "E3872": {
        "count": 12,
        "min": "b46464",
        "max": "b46475"
      },
      "E3873": {
        "count": 12,
        "min": "b46476",
        "max": "b46487"
      },
      "E3874": {
        "count": 12,
        "min": "b46488",
        "max": "b46499"
      },
      "E3875": {
        "count": 12,
        "min": "b46500",
        "max": "b46511"
      },
      "E3876": {
        "count": 12,
        "min": "b46512",
        "max": "b46523"
      },
      "E3877": {
        "count": 12,
        "min": "b46524",
        "max": "b46535"
      },
      "E3878": {
        "count": 12,
        "min": "b46536",
        "max": "b46547"
      },
      "E3879": {
        "count": 12,
        "min": "b46548",
        "max": "b46559"
      },
      "E3880": {
        "count": 12,
        "min": "b46560",
        "max": "b46571"
      },
      "E3881": {
        "count": 12,
        "min": "b46572",
        "max": "b46583"
      },
      "E3882": {
        "count": 12,
        "min": "b46584",
        "max": "b46595"
      },
      "E3883": {
        "count": 12,
        "min": "b46596",
        "max": "b46607"
      },
      "E3884": {
        "count": 12,
        "min": "b46608",
        "max": "b46619"
      },
      "E3885": {
        "count": 12,
        "min": "b46620",
        "max": "b46631"
      },
      "E3886": {
        "count": 12,
        "min": "b46632",
        "max": "b46643"
      },
      "E3887": {
        "count": 12,
        "min": "b46644",
        "max": "b46655"
      },
      "E3888": {
        "count": 12,
        "min": "b46656",
        "max": "b46667"
      },
      "E3889": {
        "count": 12,
        "min": "b46668",
        "max": "b46679"
      },
      "E3890": {
        "count": 12,
        "min": "b46680",
        "max": "b46691"
      },
      "E3891": {
        "count": 12,
        "min": "b46692",
        "max": "b46703"
      },
      "E3892": {
        "count": 12,
        "min": "b46704",
        "max": "b46715"
      },
      "E3893": {
        "count": 12,
        "min": "b46716",
        "max": "b46727"
      },
      "E3894": {
        "count": 12,
        "min": "b46728",
        "max": "b46739"
      },
      "E3895": {
        "count": 12,
        "min": "b46740",
        "max": "b46751"
      },
      "E3896": {
        "count": 12,
        "min": "b46752",
        "max": "b46763"
      },
      "E3897": {
        "count": 12,
        "min": "b46764",
        "max": "b46775"
      },
      "E3898": {
        "count": 12,
        "min": "b46776",
        "max": "b46787"
      },
      "E3899": {
        "count": 12,
        "min": "b46788",
        "max": "b46799"
      },
      "E3900": {
        "count": 12,
        "min": "b46800",
        "max": "b46811"
      },
      "E3901": {
        "count": 12,
        "min": "b46812",
        "max": "b46823"
      },
      "E3902": {
        "count": 12,
        "min": "b46824",
        "max": "b46835"
      },
      "E3903": {
        "count": 12,
        "min": "b46836",
        "max": "b46847"
      },
      "E3904": {
        "count": 12,
        "min": "b46848",
        "max": "b46859"
      },
      "E3905": {
        "count": 12,
        "min": "b46860",
        "max": "b46871"
      },
      "E3906": {
        "count": 12,
        "min": "b46872",
        "max": "b46883"
      },
      "E3907": {
        "count": 12,
        "min": "b46884",
        "max": "b46895"
      },
      "E3908": {
        "count": 12,
        "min": "b46896",
        "max": "b46907"
      },
      "E3909": {
        "count": 12,
        "min": "b46908",
        "max": "b46919"
      },
      "E3910": {
        "count": 12,
        "min": "b46920",
        "max": "b46931"
      },
      "E3911": {
        "count": 12,
        "min": "b46932",
        "max": "b46943"
      },
      "E3912": {
        "count": 12,
        "min": "b46944",
        "max": "b46955"
      },
      "E3913": {
        "count": 12,
        "min": "b46956",
        "max": "b46967"
      },
      "E3914": {
        "count": 12,
        "min": "b46968",
        "max": "b46979"
      },
      "E3915": {
        "count": 12,
        "min": "b46980",
        "max": "b46991"
      },
      "E3916": {
        "count": 12,
        "min": "b46992",
        "max": "b47003"
      },
      "E3917": {
        "count": 12,
        "min": "b47004",
        "max": "b47015"
      },
      "E3918": {
        "count": 12,
        "min": "b47016",
        "max": "b47027"
      },
      "E3919": {
        "count": 12,
        "min": "b47028",
        "max": "b47039"
      },
      "E3920": {
        "count": 12,
        "min": "b47040",
        "max": "b47051"
      },
      "E3921": {
        "count": 12,
        "min": "b47052",
        "max": "b47063"
      },
      "E3922": {
        "count": 12,
        "min": "b47064",
        "max": "b47075"
      },
      "E3923": {
        "count": 12,
        "min": "b47076",
        "max": "b47087"
      },
      "E3924": {
        "count": 12,
        "min": "b47088",
        "max": "b47099"
      },
      "E3925": {
        "count": 12,
        "min": "b47100",
        "max": "b47111"
      },
      "E3926": {
        "count": 12,
        "min": "b47112",
        "max": "b47123"
      },
      "E3927": {
        "count": 12,
        "min": "b47124",
        "max": "b47135"
      },
      "E3928": {
        "count": 12,
        "min": "b47136",
        "max": "b47147"
      },
      "E3929": {
        "count": 12,
        "min": "b47148",
        "max": "b47159"
      },
      "E3930": {
        "count": 12,
        "min": "b47160",
        "max": "b47171"
      },
      "E3931": {
        "count": 12,
        "min": "b47172",
        "max": "b47183"
      },
      "E3932": {
        "count": 12,
        "min": "b47184",
        "max": "b47195"
      },
      "E3933": {
        "count": 12,
        "min": "b47196",
        "max": "b47207"
      },
      "E3934": {
        "count": 12,
        "min": "b47208",
        "max": "b47219"
      },
      "E3935": {
        "count": 12,
        "min": "b47220",
        "max": "b47231"
      },
      "E3936": {
        "count": 12,
        "min": "b47232",
        "max": "b47243"
      },
      "E3937": {
        "count": 12,
        "min": "b47244",
        "max": "b47255"
      },
      "E3938": {
        "count": 12,
        "min": "b47256",
        "max": "b47267"
      },
      "E3939": {
        "count": 12,
        "min": "b47268",
        "max": "b47279"
      },
      "E3940": {
        "count": 12,
        "min": "b47280",
        "max": "b47291"
      },
      "E3941": {
        "count": 12,
        "min": "b47292",
        "max": "b47303"
      },
      "E3942": {
        "count": 12,
        "min": "b47304",
        "max": "b47315"
      },
      "E3943": {
        "count": 12,
        "min": "b47316",
        "max": "b47327"
      },
      "E3944": {
        "count": 12,
        "min": "b47328",
        "max": "b47339"
      },
      "E3945": {
        "count": 12,
        "min": "b47340",
        "max": "b47351"
      },
      "E3946": {
        "count": 12,
        "min": "b47352",
        "max": "b47363"
      },
      "E3947": {
        "count": 12,
        "min": "b47364",
        "max": "b47375"
      },
      "E3948": {
        "count": 12,
        "min": "b47376",
        "max": "b47387"
      },
      "E3949": {
        "count": 12,
        "min": "b47388",
        "max": "b47399"
      },
      "E3950": {
        "count": 12,
        "min": "b47400",
        "max": "b47411"
      },
      "E3951": {
        "count": 12,
        "min": "b47412",
        "max": "b47423"
      },
      "E3952": {
        "count": 12,
        "min": "b47424",
        "max": "b47435"
      },
      "E3953": {
        "count": 12,
        "min": "b47436",
        "max": "b47447"
      },
      "E3954": {
        "count": 12,
        "min": "b47448",
        "max": "b47459"
      },
      "E3955": {
        "count": 12,
        "min": "b47460",
        "max": "b47471"
      },
      "E3956": {
        "count": 12,
        "min": "b47472",
        "max": "b47483"
      },
      "E3957": {
        "count": 12,
        "min": "b47484",
        "max": "b47495"
      },
      "E3958": {
        "count": 12,
        "min": "b47496",
        "max": "b47507"
      },
      "E3959": {
        "count": 12,
        "min": "b47508",
        "max": "b47519"
      },
      "E3960": {
        "count": 12,
        "min": "b47520",
        "max": "b47531"
      },
      "E3961": {
        "count": 12,
        "min": "b47532",
        "max": "b47543"
      },
      "E3962": {
        "count": 12,
        "min": "b47544",
        "max": "b47555"
      },
      "E3963": {
        "count": 12,
        "min": "b47556",
        "max": "b47567"
      },
      "E3964": {
        "count": 12,
        "min": "b47568",
        "max": "b47579"
      },
      "E3965": {
        "count": 12,
        "min": "b47580",
        "max": "b47591"
      },
      "E3966": {
        "count": 12,
        "min": "b47592",
        "max": "b47603"
      },
      "E3967": {
        "count": 12,
        "min": "b47604",
        "max": "b47615"
      },
      "E3968": {
        "count": 12,
        "min": "b47616",
        "max": "b47627"
      },
      "E3969": {
        "count": 12,
        "min": "b47628",
        "max": "b47639"
      },
      "E3970": {
        "count": 12,
        "min": "b47640",
        "max": "b47651"
      },
      "E3971": {
        "count": 12,
        "min": "b47652",
        "max": "b47663"
      },
      "E3972": {
        "count": 12,
        "min": "b47664",
        "max": "b47675"
      },
      "E3973": {
        "count": 12,
        "min": "b47676",
        "max": "b47687"
      },
      "E3974": {
        "count": 12,
        "min": "b47688",
        "max": "b47699"
      },
      "E3975": {
        "count": 12,
        "min": "b47700",
        "max": "b47711"
      },
      "E3976": {
        "count": 12,
        "min": "b47712",
        "max": "b47723"
      },
      "E3977": {
        "count": 12,
        "min": "b47724",
        "max": "b47735"
      },
      "E3978": {
        "count": 12,
        "min": "b47736",
        "max": "b47747"
      },
      "E3979": {
        "count": 12,
        "min": "b47748",
        "max": "b47759"
      },
      "E3980": {
        "count": 12,
        "min": "b47760",
        "max": "b47771"
      },
      "E3981": {
        "count": 12,
        "min": "b47772",
        "max": "b47783"
      },
      "E3982": {
        "count": 12,
        "min": "b47784",
        "max": "b47795"
      },
      "E3983": {
        "count": 12,
        "min": "b47796",
        "max": "b47807"
      },
      "E3984": {
        "count": 12,
        "min": "b47808",
        "max": "b47819"
      },
      "E3985": {
        "count": 12,
        "min": "b47820",
        "max": "b47831"
      },
      "E3986": {
        "count": 12,
        "min": "b47832",
        "max": "b47843"
      },
      "E3987": {
        "count": 12,
        "min": "b47844",
        "max": "b47855"
      },
      "E3988": {
        "count": 12,
        "min": "b47856",
        "max": "b47867"
      },
      "E3989": {
        "count": 12,
        "min": "b47868",
        "max": "b47879"
      },
      "E3990": {
        "count": 12,
        "min": "b47880",
        "max": "b47891"
      },
      "E3991": {
        "count": 12,
        "min": "b47892",
        "max": "b47903"
      },
      "E3992": {
        "count": 12,
        "min": "b47904",
        "max": "b47915"
      },
      "E3993": {
        "count": 12,
        "min": "b47916",
        "max": "b47927"
      },
      "E3994": {
        "count": 12,
        "min": "b47928",
        "max": "b47939"
      },
      "E3995": {
        "count": 12,
        "min": "b47940",
        "max": "b47951"
      },
      "E3996": {
        "count": 12,
        "min": "b47952",
        "max": "b47963"
      },
      "E3997": {
        "count": 12,
        "min": "b47964",
        "max": "b47975"
      },
      "E3998": {
        "count": 12,
        "min": "b47976",
        "max": "b47987"
      },
      "E3999": {
        "count": 12,
        "min": "b47988",
        "max": "b47999"
      },
      "E4000": {
        "count": 12,
        "min": "b48000",
        "max": "b48011"
      },
      "E4001": {
        "count": 12,
        "min": "b48012",
        "max": "b48023"
      },
      "E4002": {
        "count": 12,
        "min": "b48024",
        "max": "b48035"
      },
      "E4003": {
        "count": 12,
        "min": "b48036",
        "max": "b48047"
      },
      "E4004": {
        "count": 12,
        "min": "b48048",
        "max": "b48059"
      },
      "E4005": {
        "count": 12,
        "min": "b48060",
        "max": "b48071"
      },
      "E4006": {
        "count": 12,
        "min": "b48072",
        "max": "b48083"
      },
      "E4007": {
        "count": 12,
        "min": "b48084",
        "max": "b48095"
      },
      "E4008": {
        "count": 12,
        "min": "b48096",
        "max": "b48107"
      },
      "E4009": {
        "count": 12,
        "min": "b48108",
        "max": "b48119"
      },
      "E4010": {
        "count": 12,
        "min": "b48120",
        "max": "b48131"
      },
      "E4011": {
        "count": 12,
        "min": "b48132",
        "max": "b48143"
      },
      "E4012": {
        "count": 12,
        "min": "b48144",
        "max": "b48155"
      },
      "E4013": {
        "count": 12,
        "min": "b48156",
        "max": "b48167"
      },
      "E4014": {
        "count": 12,
        "min": "b48168",
        "max": "b48179"
      },
      "E4015": {
        "count": 12,
        "min": "b48180",
        "max": "b48191"
      },
      "E4016": {
        "count": 12,
        "min": "b48192",
        "max": "b48203"
      },
      "E4017": {
        "count": 12,
        "min": "b48204",
        "max": "b48215"
      },
      "E4018": {
        "count": 12,
        "min": "b48216",
        "max": "b48227"
      },
      "E4019": {
        "count": 12,
        "min": "b48228",
        "max": "b48239"
      },
      "E4020": {
        "count": 12,
        "min": "b48240",
        "max": "b48251"
      },
      "E4021": {
        "count": 12,
        "min": "b48252",
        "max": "b48263"
      },
      "E4022": {
        "count": 12,
        "min": "b48264",
        "max": "b48275"
      },
      "E4023": {
        "count": 12,
        "min": "b48276",
        "max": "b48287"
      },
      "E4024": {
        "count": 12,
        "min": "b48288",
        "max": "b48299"
      },
      "E4025": {
        "count": 12,
        "min": "b48300",
        "max": "b48311"
      },
      "E4026": {
        "count": 12,
        "min": "b48312",
        "max": "b48323"
      },
      "E4027": {
        "count": 12,
        "min": "b48324",
        "max": "b48335"
      },
      "E4028": {
        "count": 12,
        "min": "b48336",
        "max": "b48347"
      },
      "E4029": {
        "count": 12,
        "min": "b48348",
        "max": "b48359"
      },
      "E4030": {
        "count": 12,
        "min": "b48360",
        "max": "b48371"
      },
      "E4031": {
        "count": 12,
        "min": "b48372",
        "max": "b48383"
      },
      "E4032": {
        "count": 12,
        "min": "b48384",
        "max": "b48395"
      },
      "E4033": {
        "count": 12,
        "min": "b48396",
        "max": "b48407"
      },
      "E4034": {
        "count": 12,
        "min": "b48408",
        "max": "b48419"
      },
      "E4035": {
        "count": 12,
        "min": "b48420",
        "max": "b48431"
      },
      "E4036": {
        "count": 12,
        "min": "b48432",
        "max": "b48443"
      },
      "E4037": {
        "count": 12,
        "min": "b48444",
        "max": "b48455"
      },
      "E4038": {
        "count": 12,
        "min": "b48456",
        "max": "b48467"
      },
      "E4039": {
        "count": 12,
        "min": "b48468",
        "max": "b48479"
      },
      "E4040": {
        "count": 12,
        "min": "b48480",
        "max": "b48491"
      },
      "E4041": {
        "count": 12,
        "min": "b48492",
        "max": "b48503"
      },
      "E4042": {
        "count": 12,
        "min": "b48504",
        "max": "b48515"
      },
      "E4043": {
        "count": 12,
        "min": "b48516",
        "max": "b48527"
      },
      "E4044": {
        "count": 12,
        "min": "b48528",
        "max": "b48539"
      },
      "E4045": {
        "count": 12,
        "min": "b48540",
        "max": "b48551"
      },
      "E4046": {
        "count": 12,
        "min": "b48552",
        "max": "b48563"
      },
      "E4047": {
        "count": 12,
        "min": "b48564",
        "max": "b48575"
      },
      "E4048": {
        "count": 12,
        "min": "b48576",
        "max": "b48587"
      },
      "E4049": {
        "count": 12,
        "min": "b48588",
        "max": "b48599"
      },
      "E4050": {
        "count": 12,
        "min": "b48600",
        "max": "b48611"
      },
      "E4051": {
        "count": 12,
        "min": "b48612",
        "max": "b48623"
      },
      "E4052": {
        "count": 12,
        "min": "b48624",
        "max": "b48635"
      },
      "E4053": {
        "count": 12,
        "min": "b48636",
        "max": "b48647"
      },
      "E4054": {
        "count": 12,
        "min": "b48648",
        "max": "b48659"
      },
      "E4055": {
        "count": 12,
        "min": "b48660",
        "max": "b48671"
      },
      "E4056": {
        "count": 12,
        "min": "b48672",
        "max": "b48683"
      },
      "E4057": {
        "count": 12,
        "min": "b48684",
        "max": "b48695"
      },
      "E4058": {
        "count": 12,
        "min": "b48696",
        "max": "b48707"
      },
      "E4059": {
        "count": 12,
        "min": "b48708",
        "max": "b48719"
      },
      "E4060": {
        "count": 12,
        "min": "b48720",
        "max": "b48731"
      },
      "E4061": {
        "count": 12,
        "min": "b48732",
        "max": "b48743"
      },
      "E4062": {
        "count": 12,
        "min": "b48744",
        "max": "b48755"
      },
      "E4063": {
        "count": 12,
        "min": "b48756",
        "max": "b48767"
      },
      "E4064": {
        "count": 12,
        "min": "b48768",
        "max": "b48779"
      },
      "E4065": {
        "count": 12,
        "min": "b48780",
        "max": "b48791"
      },
      "E4066": {
        "count": 12,
        "min": "b48792",
        "max": "b48803"
      },
      "E4067": {
        "count": 12,
        "min": "b48804",
        "max": "b48815"
      },
      "E4068": {
        "count": 12,
        "min": "b48816",
        "max": "b48827"
      },
      "E4069": {
        "count": 12,
        "min": "b48828",
        "max": "b48839"
      },
      "E4070": {
        "count": 12,
        "min": "b48840",
        "max": "b48851"
      },
      "E4071": {
        "count": 12,
        "min": "b48852",
        "max": "b48863"
      },
      "E4072": {
        "count": 12,
        "min": "b48864",
        "max": "b48875"
      },
      "E4073": {
        "count": 12,
        "min": "b48876",
        "max": "b48887"
      },
      "E4074": {
        "count": 12,
        "min": "b48888",
        "max": "b48899"
      },
      "E4075": {
        "count": 12,
        "min": "b48900",
        "max": "b48911"
      },
      "E4076": {
        "count": 12,
        "min": "b48912",
        "max": "b48923"
      },
      "E4077": {
        "count": 12,
        "min": "b48924",
        "max": "b48935"
      },
      "E4078": {
        "count": 12,
        "min": "b48936",
        "max": "b48947"
      },
      "E4079": {
        "count": 12,
        "min": "b48948",
        "max": "b48959"
      },
      "E4080": {
        "count": 12,
        "min": "b48960",
        "max": "b48971"
      },
      "E4081": {
        "count": 12,
        "min": "b48972",
        "max": "b48983"
      },
      "E4082": {
        "count": 12,
        "min": "b48984",
        "max": "b48995"
      },
      "E4083": {
        "count": 12,
        "min": "b48996",
        "max": "b49007"
      },
      "E4084": {
        "count": 12,
        "min": "b49008",
        "max": "b49019"
      },
      "E4085": {
        "count": 12,
        "min": "b49020",
        "max": "b49031"
      },
      "E4086": {
        "count": 12,
        "min": "b49032",
        "max": "b49043"
      },
      "E4087": {
        "count": 12,
        "min": "b49044",
        "max": "b49055"
      },
      "E4088": {
        "count": 12,
        "min": "b49056",
        "max": "b49067"
      },
      "E4089": {
        "count": 12,
        "min": "b49068",
        "max": "b49079"
      },
      "E4090": {
        "count": 12,
        "min": "b49080",
        "max": "b49091"
      },
      "E4091": {
        "count": 12,
        "min": "b49092",
        "max": "b49103"
      },
      "E4092": {
        "count": 12,
        "min": "b49104",
        "max": "b49115"
      },
      "E4093": {
        "count": 12,
        "min": "b49116",
        "max": "b49127"
      },
      "E4094": {
        "count": 12,
        "min": "b49128",
        "max": "b49139"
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
    "op_counts": {},
    "total_ops": 0,
    "bucket_ccx_deciles": [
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
    "z_pow_unique_angles": 0,
    "z_pow_top_angles": {},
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
        }
      },
      {
        "name": "angle_k_1.kmb",
        "size_bytes": 406293,
        "num_qubits": 128,
        "num_bits": 1,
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
        }
      },
      {
        "name": "angle_k_3.kmb",
        "size_bytes": 330913,
        "num_qubits": 128,
        "num_bits": 1,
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
    "source": "manifest:kozykappa/vqcc-33-62521-sota-apex-tightness-audit",
    "sha256": "4ecfaead6ccf"
  },
  {
    "dir": "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/downloads/top10/02_dennis6886__quantum-circuits-21-37712-fused-dqi-reproduction/output/_unpacked/submission/dfthcsos",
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
        "min": -0.30630093903973715,
        "max": 0.27717508749913267,
        "l1": 437.6098537880964,
        "l2": 4.732339929104921,
        "exact_zeros": 0,
        "near_zeros_1e_6": 11138
      },
      "H2_I": {
        "shape": [
          9,
          45
        ],
        "dtype": "float64",
        "min": -1.8320122384323512,
        "max": 1.0210726618171404,
        "l1": 190.24718345373904,
        "l2": 10.186838627373104,
        "exact_zeros": 0,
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
        }
      },
      {
        "name": "angle_k_1.kmb",
        "size_bytes": 406293,
        "num_qubits": 128,
        "num_bits": 1,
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
        }
      },
      {
        "name": "angle_k_3.kmb",
        "size_bytes": 330913,
        "num_qubits": 128,
        "num_bits": 1,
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
    "source": "downloads/top10:dfthcsos",
    "sha256": "42a7366599dc"
  },
  {
    "dir": "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/downloads/top10/08_ghazarosbarseghyan91__vqcc-eda-errors-ablation-explainability-etc/output/_unpacked/submission/dfthcsos",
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
        "min": -0.306300939040081,
        "max": 0.27717508749929576,
        "l1": 437.60985378772796,
        "l2": 4.7323399291087975,
        "exact_zeros": 0,
        "near_zeros_1e_6": 11138
      },
      "H2_I": {
        "shape": [
          9,
          45
        ],
        "dtype": "float64",
        "min": -1.8320122384325521,
        "max": 1.0210726618173074,
        "l1": 190.24718345376343,
        "l2": 10.18683862737429,
        "exact_zeros": 0,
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
        }
      },
      {
        "name": "angle_k_1.kmb",
        "size_bytes": 406293,
        "num_qubits": 128,
        "num_bits": 1,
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
        }
      },
      {
        "name": "angle_k_3.kmb",
        "size_bytes": 330913,
        "num_qubits": 128,
        "num_bits": 1,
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
    "source": "downloads/top10:dfthcsos",
    "sha256": "a89548b98d7e"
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
