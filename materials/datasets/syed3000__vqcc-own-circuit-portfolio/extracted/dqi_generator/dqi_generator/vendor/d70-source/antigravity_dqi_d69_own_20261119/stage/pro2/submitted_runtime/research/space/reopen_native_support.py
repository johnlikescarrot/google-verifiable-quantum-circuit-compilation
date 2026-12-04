# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Arithmetic-test imports only; never configure or mutate a caller pipeline."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'research/common/dqi_source/src'
for path in (SRC/'pro1_controller_bundle/1_task/official',SRC/'controller_work/work/round2/milestone152/source',SRC/'controller_work/night_c27/arithmetic'):
    if str(path) not in sys.path:sys.path.append(str(path))
import kickmix as km
import numpy as np
F=km.GF2Field(12)


def bit_matrix(values,n):
    values=np.asarray(values,dtype=np.int64)
    return ((values[:,None]>>np.arange(n,dtype=np.int64))&1).astype(bool).T
