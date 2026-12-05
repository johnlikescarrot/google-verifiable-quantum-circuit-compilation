#!/usr/bin/env python3
"""Build a table-affine coefficient candidate from a full-domain fit record.

The candidate transformation is injected around the exact target KMX stages,
then the 41 fitted angles are applied and Kickmix rebuilds the KMB.
"""
from pathlib import Path
from fractions import Fraction
import argparse, hashlib, importlib.util, json, shutil, sys

WORK = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
BUILDER = WORK / "bundle/sol_decomp/builder"
sys.path.insert(0, str(BUILDER))
import kickmix as km
from build import build
from parameterized import infer_intercept, infer_derivative, YQS
from arithmetic import linear_word_map

BASE_DATA = BUILDER / "model_data.json"
BASE_KMX = WORK / "out/inv_13b5bf7a.kmx"


def build_candidate(record, output_dir: Path, label: str):
    base = json.loads(BASE_DATA.read_text())
    rows = [dict(r) for r in base["rows"]]
    for item in record.get("transformed_rows", []):
        row = int(item["row"])
        if "curvature" in item:
            rows[row]["curvature"] = int(item["curvature"])
        if "intercept_low" in item:
            rows[row]["intercept_low"] = int(item["intercept_low"])
        if "derivative_base" in item:
            rows[row]["derivative_base"] = int(item["derivative_base"])
    new_y = [int(r["intercept_low"]) for r in rows]
    old_y = [int(r["intercept_low"]) for r in base["rows"]]
    KQS = [16, 27, 14, 41, 51, 50, 21, 25]
    k_forward, k_inverse, k_info = [], [], "unchanged"
    if "curvature_cnot_target" in record:
        if "curvature_matrix" in record:
            matrix = [int(v) for v in record["curvature_matrix"]]
        else:
            matrix = [1 << j for j in range(8)]
            if record["curvature_cnot_target"] is not None:
                matrix[int(record["curvature_cnot_target"])] ^= 1 << int(record["curvature_cnot_source"])
        k_forward, k_inverse = linear_word_map(KQS, matrix, int(record["offset"]))
        for row, coeff in enumerate(rows):
            old_k = int(base["rows"][row]["curvature"])
            mapped_k = (sum(((old_k & mask).bit_count() & 1) << j
                            for j, mask in enumerate(matrix)) ^ int(record["offset"]))
            if int(coeff["curvature"]) != mapped_k:
                raise ValueError(f"curvature transform mismatch at row {row}")
        k_info = {"curvature_cnot_target": record["curvature_cnot_target"],
                  "curvature_cnot_source": record["curvature_cnot_source"],
                  "curvature_matrix": matrix,
                  "offset": int(record["offset"])}
    new_r = [int(r["derivative_base"]) for r in rows]
    old_r = [int(r["derivative_base"]) for r in base["rows"]]
    raw = [int(r["initial_derivative_low10"]) for r in base["rows"]]
    if "intercept_matrix" in record:
        matrix = [int(v) for v in record["intercept_matrix"]]
        offset = int(record.get("intercept_offset", record.get("offset", 0)))
        f0, i0 = linear_word_map(YQS, matrix, offset)
        mapped_y = [sum(((int(old_y[a]) & mask).bit_count() & 1) << j
                        for j, mask in enumerate(matrix)) ^ offset
                    for a in range(256)]
        if mapped_y != new_y:
            raise ValueError("intercept_matrix does not reproduce transformed_rows")
        y_info = {"intercept_matrix": matrix, "offset": offset}
    elif "cnot_target" in record:
        matrix = [1 << j for j in range(20)]
        if record["cnot_target"] is not None:
            matrix[int(record["cnot_target"])] ^= 1 << int(record["cnot_source"])
        f0, i0 = linear_word_map(YQS, matrix, int(record["offset"]))
        y_info = {"full20_cnot_target": record["cnot_target"],
                  "full20_cnot_source": record["cnot_source"],
                  "offset": int(record["offset"])}
    else:
        f0, i0, y_info = infer_intercept(old_y, new_y)
    f1, i1, _, r_info = infer_derivative(old_r, new_r, raw)

    lines = BASE_KMX.read_text().splitlines()
    mods = {20599: f1 + k_forward, 23421: f0, 31987: i0, 36313: i1 + k_inverse}
    angles = [Fraction(v) for v in record["angles"]]
    rotation = 0
    out_lines = []
    for index, line in enumerate(lines):
        out_lines.extend(mods.get(index, []))
        p = line.split()
        if p and p[0] == "Z_POW" and Fraction(p[2]) % Fraction(1, 4):
            if rotation >= len(angles):
                raise ValueError("more target arbitrary rotations than fitted angles")
            p[2] = str(angles[rotation])
            line = " ".join(p)
            rotation += 1
        out_lines.append(line)
    for index, gates in mods.items():
        if index >= len(lines):
            raise ValueError(f"stage insertion {index} exceeds target KMX length")
    if rotation != 41 or len(angles) != 41:
        raise ValueError(f"expected 41 refitted angles, replaced {rotation}")

    output_dir.mkdir(parents=True, exist_ok=True)
    candidate_kmx = output_dir / "invsqrt.kmx"
    candidate_kmb = output_dir / "invsqrt.kmb"
    candidate_kmx.write_text("\n".join(out_lines) + "\n")
    circuit = build(data={"stages": [{"name": "target_affine_candidate",
                                      "instructions": out_lines[23:]}]})
    circuit.to_file(str(candidate_kmb), format="kmb")
    candidate_data = dict(base)
    candidate_data["rows"] = rows
    candidate_data["arbitrary_rotation_half_turns"] = [str(v) for v in angles]
    (output_dir / "model_data.json").write_text(json.dumps(candidate_data, indent=2) + "\n")
    (output_dir / "fit_record.json").write_text(json.dumps({"results": [record]}, indent=2) + "\n")
    generator_text = Path(__file__).read_text().replace("parents[3]", "parents[3]")
    (output_dir / "generator.py").write_text(generator_text)
    cert_text = (HERE / "certify_candidate_exact.py").read_text().replace("parents[3]", "parents[3]")
    cert_text = cert_text.replace("default='out/analysis/inv_v11/invsqrt.kmx'", f"default='out/candidates/{label}/invsqrt.kmx'")
    cert_text = cert_text.replace("default='95621d7ee3e13d91d27b2ee8627cd96d861a2ce696a0fa3afee2e1e01465316d'", f"default='{hashlib.sha256(candidate_kmb.read_bytes()).hexdigest()}'")
    cert_text = cert_text.replace("default='out/analysis/inv_v11/exact_cert_full.json'", f"default='out/candidates/{label}/exact_cert_full.json'")
    cert_text = cert_text.replace("default='out/analysis/inv_v11/liveness_full.json'", f"default='out/candidates/{label}/liveness_full.json'")
    cert_text = cert_text.replace("default='bundle/sol_decomp/builder/model_data.json'", f"default='out/candidates/{label}/model_data.json'")
    (output_dir / "certify_candidate_exact.py").write_text(cert_text)
    metadata = {
        "evidence": "partial-check: build from target KMX and supported affine transform; requires exact certificate and official verifier",
        "name": label,
        "source_kmb_sha256": hashlib.sha256((WORK / "bundle/inv_13b5bf7a/invsqrt.kmb").read_bytes()).hexdigest(),
        "candidate_kmb_sha256": hashlib.sha256(candidate_kmb.read_bytes()).hexdigest(),
        "candidate_kmx_sha256": hashlib.sha256(candidate_kmx.read_bytes()).hexdigest(),
        "qubits": circuit.num_qubits,
        "instructions": len(circuit),
        "transform": record,
        "intercept_transform": y_info,
        "derivative_transform": r_info,
        "curvature_transform": k_info,
        "clifford_gate_counts_added": {"CX": sum(x.startswith("CX ") for x in f0 + i0 + f1 + i1 + k_forward + k_inverse),
                                        "X": sum(x.startswith("X ") for x in f0 + i0 + f1 + i1 + k_forward + k_inverse),
                                        "SWAP": sum(x.startswith("SWAP ") for x in f0 + i0 + f1 + i1 + k_forward + k_inverse)},
        "certified": False,
        "official_verifier_runs": []
    }
    (output_dir / "BUILD_PROVENANCE.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps({k: v for k, v in metadata.items()
                      if k not in ("transform", "intercept_transform", "derivative_transform", "curvature_transform")}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fit_json", type=Path)
    parser.add_argument("--result-index", type=int, default=0)
    parser.add_argument("--label", default="affine_candidate")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    fit = json.loads(args.fit_json.read_text())
    record = fit["results"][args.result_index]
    if not record.get("full_check_ok") or "angles" not in record:
        raise ValueError("selected result is not a full-domain-valid fit")
    out = args.output_dir or (WORK / "out/candidates" / args.label)
    build_candidate(record, out, args.label)


if __name__ == "__main__":
    main()
