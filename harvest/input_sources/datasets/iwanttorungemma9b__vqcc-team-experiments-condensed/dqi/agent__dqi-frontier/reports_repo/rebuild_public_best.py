#!/usr/bin/env python3
"""Rebuild the staged public decoder alias for a source lineage check."""
import argparse
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

import kickmix as km

SOURCE = Path('/workspaces/vqcc/bundle/dqi_frontier/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source')
parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, required=True)
a = parser.parse_args()
a.out.parent.mkdir(parents=True, exist_ok=True)
started = time.monotonic()
sys.modules['circ'] = km
spec = importlib.util.spec_from_file_location('public_decoder_under_test', SOURCE / 'decode_best.py')
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
b = km.CircuitBuilder()
S = [b.alloc_qubits(12) for _ in range(70)]
E = [b.alloc_bits(12) for _ in range(4095)]
module.decode(b, S, E)
metadata = []
for i in range(70):
    metadata.append(f'REGISTER r{i} "S{i}"')
    metadata.extend(f'APPEND_TO_REGISTER q{12 * i + k} r{i}' for k in range(12))
for j in range(4095):
    metadata.append(f'REGISTER r{70 + j} "E{j}"')
    metadata.extend(f'APPEND_TO_REGISTER b{12 * j + k} r{70 + j}' for k in range(12))
c = km.Circuit('\n'.join(metadata)) + b.finish_circuit()
c.to_file(str(a.out), format='kmb')
with a.out.open('rb') as f:
    digest = hashlib.file_digest(f, 'sha256').hexdigest()
record = {
    'sha256': digest, 'Q': c.num_qubits,
    'T_static': int(c.operation_statistics().num_toffoli_like),
    'num_ops': len(c), 'num_bits': c.num_bits,
    'seconds': round(time.monotonic() - started, 1),
    'lineage_check_only': True,
}
a.out.with_suffix('.build.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record), flush=True)
