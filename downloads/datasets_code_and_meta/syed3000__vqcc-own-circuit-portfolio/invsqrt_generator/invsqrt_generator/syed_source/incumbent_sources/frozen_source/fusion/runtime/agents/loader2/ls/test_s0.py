# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0
# Credits: Opus and Astra.
"""Agent loader2: exact step-0 minimum for the book of a certificate's output 0."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import s0exact
from s0exact import cb
sys.path.insert(0, '/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/loader/ls')
from bank_frontier import checked_model
d = json.loads(Path(sys.argv[1]).read_text())
model = checked_model()
alloutputs = cb.word_functions(model['A'], 13) + cb.word_functions(model['stored_slope'], 3)
outputs = [alloutputs[i] for i in list(range(12)) + [13, 14, 15]]
s = d['output_summaries'][0]
functions = [int(x, 16) for x in s['inputs']]
t0 = time.time()
res = s0exact.exact_plans(functions, outputs, keep=int(sys.argv[2]) if len(sys.argv) > 2 else 16)
print(json.dumps({k: v for k, v in res.items() if k != 'plans'}), 'n', len(functions), 'cert step0', s['actual_Toffolis'], 'seconds', round(time.time() - t0, 1))
