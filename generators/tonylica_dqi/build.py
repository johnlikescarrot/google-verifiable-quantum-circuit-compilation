from __future__ import annotations

import argparse
import hashlib
import json
import lzma
from pathlib import Path
import shutil
import tempfile

from arithmetic import emit_product_section
from selector import emit_lambda_phase, emit_selector, gauges


ROOT = Path(__file__).resolve().parent
STAGES = ROOT / "stages.json"
D16 = ROOT / "d16"
DECODER = ROOT / "decoder"

EXPECTED_SHA256 = {
    "release": "4b5721411adc239f61fc11c773a2358b75dfe7cb15586efae4f0459c77d77e52",
    "pa001": "3e07963167749b42bcffe51a6e6a441bdcc0cf1009e1a7439ef189e9a981e730",
}


def copy_xz_stage(out, rel_path: str) -> None:
    with lzma.open(ROOT / rel_path, "rt", encoding="utf-8") as src:
        shutil.copyfileobj(src, out, length=1024 * 1024)


def emit_d16_field(out, steps: list[dict[str, str]]) -> None:
    for step in steps:
        if "kmx" in step:
            copy_xz_stage(out, step["kmx"])
        else:
            emit_product_section(out, ROOT / step["product"])


def write_kmx(kmx_path: Path, variant: str = "release") -> None:
    stages = json.loads(STAGES.read_text(encoding="utf-8"))
    with kmx_path.open("w", encoding="utf-8", newline="\n") as out:
        for stage in stages:
            if "kmx" in stage:
                copy_xz_stage(out, stage["kmx"])
            elif stage.get("generate") == "lambda_selector":
                emit_selector(out)
            elif stage.get("generate") == "lambda_phase":
                emit_lambda_phase(out)
            elif stage.get("generate") == "restore_gauges":
                gauges(out)
            elif "field" in stage:
                if variant == "pa001":
                    copy_xz_stage(out, stage["pa001"])
                else:
                    emit_d16_field(out, stage["d16"])
            else:
                raise ValueError(f"Unknown stage {stage!r}")
