"""Build and officially score an exact C-column split initialization."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "/workspaces/Quantum1/data/verifiers")
import dfthcsos.verify as DV
from dfthcsos.scoreinfra.dfthc_math import lambda_h2


source, output = Path(sys.argv[1]), Path(sys.argv[2])
base = DV.load_inputs(source)
with np.load(source, allow_pickle=False) as z:
    fields = {k: np.array(z[k]) for k in z.files}
w, Woff = np.asarray(base.w), np.asarray(base.W)
v = Woff + w.sum(axis=1)
per_c = 0.25 * np.sum((np.abs(w).sum(axis=1) + np.abs(v)) ** 2, axis=0)
cstar = int(np.argmax(per_c))
scale = 1.0 / np.sqrt(2.0)
wleft = w[:, :, :cstar + 1].copy()
Wleft = Woff[:, :cstar + 1].copy()
wleft[:, :, cstar:cstar + 1] *= scale
Wleft[:, cstar:cstar + 1] *= scale
wcol = w[:, :, cstar:cstar + 1] * scale
Wcol = Woff[:, cstar:cstar + 1] * scale
w45 = np.concatenate([wleft, wcol, w[:, :, cstar + 1:]], axis=2)
W45 = np.concatenate([Wleft, Wcol, Woff[:, cstar + 1:]], axis=1)
fields["W"] = w45
fields["H2_I"] = W45 + w45.sum(axis=1)
fields["offset_W"] = W45
output.parent.mkdir(parents=True, exist_ok=True)
np.savez(output, **fields)
new_inputs = DV.load_inputs(output)
metrics = DV.evaluate_words(new_inputs, fields["angle_words"], fields["tree_edges"], int(fields["brot"]))
cost44 = DV.heuristic_costs(76, 8, 143, 44, int(fields["brot"]))
cost45 = DV.heuristic_costs(76, 8, 143, 45, int(fields["brot"]))
metrics = {k: (bool(v) if isinstance(v, (bool, np.bool_)) else float(v)) for k, v in metrics.items()}
result = {
    "source": str(source),
    "output": str(output),
    "split_c": cstar,
    "column_lambda2_costs": per_c.tolist(),
    "split_scale": scale,
    "lambda2_before": lambda_h2(w, Woff),
    "lambda2_after": lambda_h2(w45, W45),
    "official_metrics": metrics,
    "official_passes_accuracy": DV.passes_accuracy(metrics),
    "heuristic_toffoli_C44": cost44["toffoli"],
    "heuristic_toffoli_C45": cost45["toffoli"],
    "heuristic_qubits_C44": cost44["qubits"],
    "heuristic_qubits_C45": cost45["qubits"],
}
output.with_suffix(".json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
