#!/usr/bin/env python3
"""Local scorer mirroring the Kaggle metric for competition 161954.

Uses the official competition data (kickmix + verifiers + sample_submission).
Score = geomean_b( baseline_cost_b / cost_b ), baseline = sample_submission run
under the same salt/shot settings.

Usage:
  python score_local.py --comp-data DIR --submission submission.zip [--shot-divisor N] [--salt S] [--baseline-only]

DIR must contain kickmix/, verifiers/, sample_submission/ (the competition data mount).
"""
import argparse
import json
import math
import pathlib
import sys
import tempfile
import zipfile
import time


def setup_paths(comp_data: pathlib.Path):
    sys.path.insert(0, str(comp_data / "kickmix"))
    sys.path.insert(0, str(comp_data / "verifiers"))
    import kickmix as km  # noqa
    return km


def read_circuit(km, path, max_registers):
    c = km.Circuit.from_file(str(path), format=path.suffix.removeprefix('.'))
    return c


def unpack(zip_path, dest):
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dest)
    return pathlib.Path(dest)


def find_one(root, name, is_dir=False):
    paths = [p for p in root.rglob(name) if p.is_dir() == is_dir and '__MACOSX' not in p.parts]
    if len(paths) != 1:
        raise ValueError(f"expected exactly one {name}, found {len(paths)}")
    return paths[0]


def score_submission(comp_data, sub_dir, km, shot_divisor=1, salt="local-eval-salt-0123456789abcdef0123456789abcdef"):
    from invsqrt import verify_submission_invsqrt as iv
    from dqi import verify_submission_dqi as dq
    from dfthcsos import verify as dfv

    root = pathlib.Path(sub_dir)
    inv_path = find_one(root, 'invsqrt.km[xb]')
    dqi_path = find_one(root, 'dqi.km[xb]')
    df_dir = find_one(root, 'dfthcsos', is_dir=True)

    inv_c = read_circuit(km, inv_path, 1)
    # dqi R(eps+) depends on the Clopper-Pearson bound ~ 1/num_shots; use FULL shots for a true cost.
    dqi_spec = dq.ProblemSpecDQI.benchmark_instance(num_shots=dq.DEFAULT_NUM_SHOTS)
    dqi_c = read_circuit(km, dqi_path, dqi_spec.n + dqi_spec.m)

    out = {}
    t0 = time.time()
    inv_spec = iv.ProblemSpecInvSqrt.for_n_p(10, shots_per_x=max(1, iv.DEFAULT_SHOTS_PER_X // shot_divisor))
    # num_shots must be a multiple of batch_size; pick the largest power-of-2 divisor <= 256.
    inv_batch = math.gcd(inv_spec.num_shots, iv.DEFAULT_BATCH_SIZE)
    r = iv.verify(inv_c, inv_spec, salt=salt, batch_size=inv_batch)
    out['invsqrt'] = {'cost': float(r['score']), 'seconds': time.time() - t0, 'detail': {k: r[k] for k in r if k not in ('score',)}}
    print(f"invsqrt cost={out['invsqrt']['cost']:.6g} ({out['invsqrt']['seconds']:.1f}s)", flush=True)

    t0 = time.time()
    r = dq.verify(dqi_c, dqi_spec, salt=salt)
    out['dqi'] = {'cost': float(r['score']), 'seconds': time.time() - t0}
    print(f"dqi cost={out['dqi']['cost']:.6g} ({out['dqi']['seconds']:.1f}s)", flush=True)

    t0 = time.time()
    r = dfv.verify(str(df_dir), salt=salt, shots_per_address=max(1, dfv.SHOTS_PER_ADDRESS // shot_divisor))
    out['dfthcsos'] = {'cost': float(r['score']), 'seconds': time.time() - t0,
                       'lambda_eff': r.get('lambda_eff'), 'toffoli': r.get('toffoli_count'), 'qubits': r.get('num_qubits')}
    print(f"dfthcsos cost={out['dfthcsos']['cost']:.6g} ({out['dfthcsos']['seconds']:.1f}s)", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--comp-data', required=True)
    ap.add_argument('--submission', required=True, help='submission.zip or unpacked dir')
    ap.add_argument('--shot-divisor', type=int, default=1)
    ap.add_argument('--salt', default="local-eval-salt-0123456789abcdef0123456789abcdef")
    ap.add_argument('--baseline-only', action='store_true')
    ap.add_argument('--out', default='score_result.json')
    args = ap.parse_args()

    comp_data = pathlib.Path(args.comp_data)
    km = setup_paths(comp_data)
    print("kickmix imported OK", flush=True)

    # Baseline costs from sample_submission
    sample = comp_data / "sample_submission"
    # dqi.kmb.xz -> decompress if needed
    dqi_xz = sample / "dqi.kmb.xz"
    if dqi_xz.exists() and not (sample / "dqi.kmb").exists():
        import lzma
        (sample / "dqi.kmb").write_bytes(lzma.decompress(dqi_xz.read_bytes()))
    base = score_submission(comp_data, sample, km, args.shot_divisor, args.salt)
    print("BASELINE:", json.dumps({k: v['cost'] for k, v in base.items()}), flush=True)
    if args.baseline_only:
        pathlib.Path(args.out).write_text(json.dumps({'baseline': base}, indent=2))
        return

    sub = pathlib.Path(args.submission)
    if sub.suffix == '.zip':
        tmp = tempfile.mkdtemp(prefix='sub_')
        sub = unpack(sub, tmp)
    mine = score_submission(comp_data, sub, km, args.shot_divisor, args.salt)

    ratios = {b: base[b]['cost'] / mine[b]['cost'] for b in base}
    score = math.prod(ratios.values()) ** (1 / len(ratios))
    result = {'score': score, 'ratios': ratios,
              'baseline': {k: v['cost'] for k, v in base.items()},
              'submission': {k: v['cost'] for k, v in mine.items()},
              'detail': mine, 'shot_divisor': args.shot_divisor}
    pathlib.Path(args.out).write_text(json.dumps(result, indent=2))
    print(f"\n=== SCORE = {score:.5f} ===", flush=True)
    print(json.dumps(ratios, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(tb, flush=True)
        try:
            pathlib.Path("score_result.json").write_text(json.dumps({"error": str(e), "traceback": tb}, indent=2))
        except Exception:
            pass
        sys.exit(1)
