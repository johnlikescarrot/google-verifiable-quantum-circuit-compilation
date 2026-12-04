# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Apply the frozen literal transform to an authenticated raw parent."""
from pathlib import Path
import sys
import build64_conditional_early_q
import precision_sensitivity as ps
ps.ra.load_everything()
import temporal_q35_q9_native_v1
if __name__ == "__main__":
    assert len(sys.argv)==2
    temporal_q35_q9_native_v1.apply(Path(sys.argv[1]))
