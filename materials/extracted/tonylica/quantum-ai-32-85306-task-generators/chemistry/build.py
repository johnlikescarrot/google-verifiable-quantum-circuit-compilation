"""Assemble the 15 angle loaders and write the FeMoCo factorization archive."""

import argparse
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile, ZipInfo

import kickmix
import numpy as np


SOURCE = Path(__file__).resolve().parent
PARAMETERS = SOURCE / "parameters"
SDK_SHA256 = "c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"
ARRAYS = {
    "H1_I": ("<f4", ()),
    "H2_I": ("<f8", (9, 46)),
    "Hsym_lower": ("<f4", (2926,)),
    "U": ("<f8", (9, 127, 76)),
    "W": ("<f8", (9, 127, 46)),
    "angle_words": ("<i8", (1219, 75)),
    "tree_edges": ("<i8", (75, 2)),
}


def apply_word_edits(words):
    with (PARAMETERS / "angle_word_edits.tsv").open() as stream:
        for line_number, line in enumerate(stream, 1):
            fields = line.partition("#")[0].split()
            if fields:
                row, column, value = map(int, fields)
                if not (0 <= row < words.shape[0] and 0 <= column < words.shape[1] and 0 <= value < 128):
                    raise ValueError(f"Invalid angle word edit on line {line_number}")
                words[row, column] = value


def write_parameters(path):
    with ZipFile(path, "w") as archive:
        for name in sorted(ARRAYS):
            dtype, shape = ARRAYS[name]
            table = np.loadtxt(PARAMETERS / f"{name}.tsv", dtype=dtype, ndmin=2)
            width = shape[-1] if len(shape) >= 2 else 1
            if table.shape[1] != width:
                raise ValueError(f"{name}.tsv requires {width} columns")
            array = table.reshape(shape)
            if name == "angle_words":
                apply_word_edits(array)
            member = io.BytesIO()
            np.lib.format.write_array(member, array, version=(1, 0), allow_pickle=False)
            # Match the original notebook's stored ZIP entries and Unix metadata.
            info = ZipInfo(f"{name}.npy", date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.compress_type = ZIP_STORED
            info.external_attr = 0o600 << 16
            archive.writestr(info, member.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    output = parser.parse_args().output_dir.resolve()
    if hashlib.sha256(Path(kickmix.__file__).read_bytes()).hexdigest() != SDK_SHA256:
        parser.error("Set PYTHONPATH to the directory containing the pinned competition kickmix.so.")

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as scratch:
        stage = Path(scratch)
        for k in range(15):
            source = SOURCE / "loaders_kmx" / f"angle_k_{k}.kmx"
            circuit = kickmix.Circuit.from_file(source, format="kmx")
            circuit.to_file(stage / f"angle_k_{k}.kmb", format="kmb")
        write_parameters(stage / "submission.npz")
        for member in stage.iterdir():
            member.replace(output / member.name)


if __name__ == "__main__":
    main()
