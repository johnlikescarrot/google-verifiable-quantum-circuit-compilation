#!/usr/bin/env python3
"""Score rebuilt portfolios, pick best-of-breed per benchmark, assemble submission.zip."""
import argparse
import json
import math
import pathlib
import shutil
import sys
import traceback
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import score_local as sl

BENCHES = ["invsqrt", "dqi", "dfthcsos"]


def has_portfolio(d: pathlib.Path):
    return (d / "invsqrt.kmb").exists() and (d / "dqi.kmb").exists() and (d / "dfthcsos").is_dir()


def safe_score(comp_data, d, km, div, salt):
    try:
        return sl.score_submission(comp_data, d, km, div, salt)
    except Exception as e:
        print(f"score failed for {d}: {e}", flush=True)
        traceback.print_exc()
        return {"error": str(e)}


def make_zip(src_dir: pathlib.Path, zip_path: pathlib.Path):
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src_dir.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(src_dir).as_posix())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--comp-data", required=True)
    ap.add_argument("--built", required=True)
    ap.add_argument("--shot-divisor", type=int, default=16)
    ap.add_argument("--salt", default="local-eval-salt-0123456789abcdef0123456789abcdef")
    ap.add_argument("--out", default="reports/build_score.json")
    args = ap.parse_args()

    comp_data = pathlib.Path(args.comp_data)
    built = pathlib.Path(args.built)
    km = sl.setup_paths(comp_data)
    print("kickmix OK", flush=True)

    sample = comp_data / "sample_submission"
    xz = sample / "dqi.kmb.xz"
    if xz.exists() and not (sample / "dqi.kmb").exists():
        import lzma
        (sample / "dqi.kmb").write_bytes(lzma.decompress(xz.read_bytes()))
    base = safe_score(comp_data, sample, km, args.shot_divisor, args.salt)
    base_costs = {b: base[b]["cost"] for b in BENCHES if b in base}
    print("BASELINE:", json.dumps(base_costs), flush=True)

    portfolios = {}
    for name in ["syed", "tonylica"]:
        d = built / name
        if has_portfolio(d):
            print(f"== scoring {name} ==", flush=True)
            portfolios[name] = safe_score(comp_data, d, km, args.shot_divisor, args.salt)
        else:
            print(f"skip {name}: incomplete ({list(d.glob('*')) if d.exists() else 'missing'})", flush=True)

    # best-of per benchmark
    best = {}
    for b in BENCHES:
        cands = [(n, portfolios[n][b]["cost"]) for n in portfolios if b in portfolios[n] and "cost" in portfolios[n].get(b, {})]
        if cands:
            best[b] = min(cands, key=lambda x: x[1])
    print("BEST:", json.dumps(best), flush=True)

    combined = built / "combined"
    if combined.exists():
        shutil.rmtree(combined)
    (combined / "dfthcsos").mkdir(parents=True)
    src_for = {}
    for b in BENCHES:
        if b not in best:
            continue
        name = best[b][0]
        src_for[b] = name
        src = built / name
        if b == "dfthcsos":
            for p in (src / "dfthcsos").iterdir():
                shutil.copy(p, combined / "dfthcsos" / p.name)
        else:
            shutil.copy(src / f"{b}.kmb", combined / f"{b}.kmb")
    comb_score = None
    if len(src_for) == 3:
        make_zip(combined, built / "submission.zip")
        comb_score = safe_score(comp_data, combined, km, args.shot_divisor, args.salt)

    def score_of(costs):
        if all(b in costs for b in BENCHES) and all(b in base_costs for b in BENCHES):
            ratios = {b: base_costs[b] / costs[b] for b in BENCHES}
            return math.prod(ratios.values()) ** (1 / 3), ratios
        return None, None

    report = {"shot_divisor": args.shot_divisor, "baseline": base_costs, "portfolios": {}, "best": best, "src_for": src_for}
    for n, p in portfolios.items():
        costs = {b: p[b]["cost"] for b in BENCHES if b in p and "cost" in p.get(b, {})}
        s, r = score_of(costs)
        report["portfolios"][n] = {"costs": costs, "score": s, "ratios": r}
    if comb_score:
        costs = {b: comb_score[b]["cost"] for b in BENCHES if b in comb_score and "cost" in comb_score.get(b, {})}
        s, r = score_of(costs)
        report["combined"] = {"costs": costs, "score": s, "ratios": r}
        print(f"\n=== COMBINED SCORE = {s} ===", flush=True)
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(args.out).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
