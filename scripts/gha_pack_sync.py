#!/usr/bin/env python3
import hashlib
import json
import zipfile
from pathlib import Path

sync_best = Path("gha_sync/best_public_33_62344")
sync_best.mkdir(parents=True, exist_ok=True)

zips = sorted(Path("kaggle_bundle/top10_submissions").rglob("submission.zip"))
print("Found output submission.zips:", [(str(z), z.stat().st_size) for z in zips], flush=True)
manifest = {}
for z in zips:
    try:
        with zipfile.ZipFile(z) as zf:
            names = sorted(zf.namelist())
            deets = {n: [zf.getinfo(n).file_size, zf.getinfo(n).CRC] for n in names}
        manifest[str(z)] = {"zip_size": z.stat().st_size, "members": deets}
    except Exception as e:
        manifest[str(z)] = {"error": str(e)}
(sync_best / "top10_output_zips_audit.json").write_text(json.dumps(manifest, indent=2))

artifacts_dir = Path("kaggle_bundle/unique_top10_members")
artifacts_dir.mkdir(parents=True, exist_ok=True)
seen_hashes = {}

# 1) Canonical 18 members from first valid 18-member submission.zip
for z in zips:
    try:
        with zipfile.ZipFile(z) as zf:
            names = [n for n in zf.namelist() if not n.endswith("/")]
            if len(names) == 18:
                for name in names:
                    data = zf.read(name)
                    h = hashlib.sha256(data).hexdigest()
                    key = f"{Path(name).name}__{h[:8]}"
                    if key not in seen_hashes:
                        seen_hashes[key] = {"member": name, "sha256": h, "size": len(data), "from": str(z)}
                        (artifacts_dir / key).write_bytes(data)
                break
    except Exception as e:
        print("Skip zip:", z, e, flush=True)

# 2) Any other unique small/medium members (<150MB) across all other zips
for z in zips:
    try:
        with zipfile.ZipFile(z) as zf:
            for name in zf.namelist():
                if name.endswith("/"):
                    continue
                info = zf.getinfo(name)
                if info.file_size > 150_000_000:
                    continue
                data = zf.read(name)
                h = hashlib.sha256(data).hexdigest()
                key = f"{Path(name).name}__{h[:8]}"
                if key not in seen_hashes:
                    seen_hashes[key] = {"member": name, "sha256": h, "size": len(data), "from": str(z)}
                    (artifacts_dir / key).write_bytes(data)
    except Exception as e:
        print("Skip zip:", z, e, flush=True)

# 3) Also check standalone .kmb/.kmx/.npz in referenced_inputs (<150MB, plus dqi if none found yet)
has_dqi = any("dqi" in k for k in seen_hashes)
for ext in ("*.kmb", "*.kmx", "*.npz"):
    for p in sorted(Path("kaggle_bundle/referenced_inputs").rglob(ext)) if Path("kaggle_bundle/referenced_inputs").exists() else []:
        if not p.is_file():
            continue
        sz = p.stat().st_size
        if sz > 150_000_000 and not ("dqi" in p.name and not has_dqi):
            continue
        data = p.read_bytes()
        h = hashlib.sha256(data).hexdigest()
        key = f"{p.name}__{h[:8]}"
        if key not in seen_hashes:
            seen_hashes[key] = {"member": p.name, "sha256": h, "size": len(data), "from": str(p)}
            (artifacts_dir / key).write_bytes(data)
            if "dqi" in p.name:
                has_dqi = True

(sync_best / "unique_members_index.json").write_text(json.dumps(seen_hashes, indent=2))
print("Unique members extracted:", len(seen_hashes), flush=True)
