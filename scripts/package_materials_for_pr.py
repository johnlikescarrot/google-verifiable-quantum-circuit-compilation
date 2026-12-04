#!/usr/bin/env python3
"""Inventory kaggle_downloads/, unzip competition_data, and copy lightweight
notebooks, scripts, logs, metadata, verifiers, and SOTA invsqrt/chem circuits
into materials/ for PR sync.
"""
import shutil
import zipfile
from pathlib import Path

SRC = Path("kaggle_downloads")
DST = Path("materials")
MAX_FILE_BYTES = 5 * 1024 * 1024   # 5 MB per file
MAX_TOTAL_BYTES = 45 * 1024 * 1024 # 45 MB total cap

TEXT_EXTS = {
    ".ipynb", ".py", ".md", ".txt", ".log", ".json", ".csv", ".tsv",
    ".sh", ".yaml", ".yml", ".toml", ".kmx", ".c", ".cc", ".h",
}


def unzip_competition_data():
    comp_dir = SRC / "competition_data"
    if not comp_dir.exists():
        return
    for zpath in comp_dir.glob("*.zip"):
        extract_dir = comp_dir / "extracted"
        if not extract_dir.exists():
            print(f"Extracting {zpath} -> {extract_dir}", flush=True)
            extract_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(extract_dir)


def build_inventory():
    lines = []
    total_size = 0
    count = 0
    for p in sorted(SRC.rglob("*")):
        if p.is_file():
            sz = p.stat().st_size
            total_size += sz
            count += 1
            lines.append(f"{sz:>12}  {p.relative_to(SRC)}")
    header = f"Total files: {count}, Total bytes: {total_size} ({total_size / (1024**2):.2f} MB)\n"
    return header + "\n".join(lines) + "\n"


def copy_safe(src_file: Path, dst_file: Path, running_total: list[int]):
    sz = src_file.stat().st_size
    if sz > MAX_FILE_BYTES:
        return False
    if running_total[0] + sz > MAX_TOTAL_BYTES:
        return False
    dst_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_file, dst_file)
    running_total[0] += sz
    return True


def main():
    if DST.exists():
        shutil.rmtree(DST)
    DST.mkdir(parents=True, exist_ok=True)

    unzip_competition_data()
    inv_text = build_inventory()
    (DST / "INVENTORY.txt").write_text(inv_text)

    running_total = [0]

    for fname in ["top10_refs.json", "referenced_sources.json", "kaggle_auth_status.json"]:
        p = SRC / fname
        if p.exists():
            copy_safe(p, DST / fname, running_total)

    probe = SRC / "competition_data" / "probe_data_list.txt"
    if probe.exists():
        copy_safe(probe, DST / "competition" / "probe_data_list.txt", running_total)

    # Copy top 10 kernel notebooks, metadata, logs, and text outputs
    k_root = SRC / "kernels"
    if k_root.exists():
        for kdir in sorted(k_root.iterdir()):
            if not kdir.is_dir():
                continue
            out_kdir = DST / "kernels" / kdir.name
            for p in sorted(kdir.rglob("*")):
                if not p.is_file():
                    continue
                rel = p.relative_to(kdir)
                if rel.name in {"kernel_page.html", "pull_response.json"}:
                    continue
                if p.suffix.lower() in TEXT_EXTS or rel.name == "kernel-metadata.json":
                    copy_safe(p, out_kdir / rel, running_total)

    # Copy 05_ozertuu's SOTA invsqrt.kmb + dfthcsos/ (~7.5 MB total)
    sota_sub = SRC / "kernels" / "05_ozertuu__google-quantum-ai-vqcc-33-62344-sota-apex" / "output" / "submission"
    if sota_sub.exists():
        for p in sorted(sota_sub.rglob("*")):
            if p.is_file() and p.name != "dqi.kmb":
                copy_safe(p, DST / "sota_33_62344" / p.relative_to(sota_sub), running_total)

    # Copy referenced kernels (code/metadata/logs)
    rk_root = SRC / "referenced_kernels"
    if rk_root.exists():
        for kdir in sorted(rk_root.iterdir()):
            if not kdir.is_dir():
                continue
            out_kdir = DST / "referenced_kernels" / kdir.name
            for p in sorted(kdir.rglob("*")):
                if not p.is_file():
                    continue
                rel = p.relative_to(kdir)
                if p.suffix.lower() in TEXT_EXTS or rel.name == "kernel-metadata.json":
                    copy_safe(p, out_kdir / rel, running_total)

    # Copy verifiers/ from competition_data/extracted if present
    comp_ext = SRC / "competition_data" / "extracted"
    if comp_ext.exists():
        pdf = comp_ext / "verifiable_circuit_compilation.pdf"
        if pdf.exists():
            copy_safe(pdf, DST / "competition" / "verifiable_circuit_compilation.pdf", running_total)
        vdir = comp_ext / "verifiers"
        if vdir.exists():
            for p in sorted(vdir.rglob("*")):
                if p.is_file() and p.suffix.lower() in TEXT_EXTS | {".npz", ".json"}:
                    copy_safe(p, DST / "competition" / "verifiers" / p.relative_to(vdir), running_total)

    # Copy datasets text/code/npz files under 5 MB
    ds_root = SRC / "datasets"
    if ds_root.exists():
        for ddir in sorted(ds_root.iterdir()):
            if not ddir.is_dir():
                continue
            for p in sorted(ddir.rglob("*")):
                if p.is_file() and p.suffix.lower() in TEXT_EXTS | {".npz"}:
                    copy_safe(p, DST / "datasets" / ddir.name / p.relative_to(ddir), running_total)

    print(f"Packaged materials/ total bytes: {running_total[0]} ({running_total[0] / (1024**2):.2f} MB)")


if __name__ == "__main__":
    main()
