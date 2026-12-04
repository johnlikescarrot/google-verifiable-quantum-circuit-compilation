# Local development helpers.
#
# The sandbox cannot reach Kaggle, so the competition data is fetched from the pinned
# GitHub mirror.  The competition's own `kickmix.so` needs GLIBCXX_3.4.32, which this image
# lacks; `make local-offline` therefore installs the *numerically identical* kickmix 1.0.0
# wheel from PyPI under a private venv, for fast iteration only.  Every result that goes into
# a submission is re-verified on Actions with the competition's binary.

PY ?= python3
VENV ?= .venv
WORK ?= /tmp/work
MIRROR ?= https://codeload.github.com/maxoubvd/google-quantum-ai/tar.gz/8b8630ceebbac8320b0df98533b4af6aa700782d

.PHONY: help local-offline data chem-sens invsqrt-sweep workflow-report

help:
	@sed -n '1,12p' Makefile

$(VENV)/bin/python:
	$(PY) -m venv $(VENV)
	$(VENV)/bin/pip install -q --upgrade pip
	$(VENV)/bin/pip install -q numpy scipy pyyaml
	$(VENV)/bin/pip install -q kickmix

# Fetch the pinned competition data (verifiers + sample submission) into $(WORK).
local-offline: $(VENV)/bin/python
	mkdir -p $(WORK)/downloads $(WORK)/verifiers $(WORK)/engine
	test -s $(WORK)/downloads/mirror.tar.gz || curl -sSL -o $(WORK)/downloads/mirror.tar.gz $(MIRROR)
	$(VENV)/bin/python - <<'EOF'
	import shutil, tarfile, pathlib
	work = pathlib.Path("$(WORK)")
	src = "google-verifiable-quantum-circuit-compilation"
	with tarfile.open(work / "downloads/mirror.tar.gz") as tf:
	    root = tf.getmembers()[0].name.split("/")[0]
	    dest = work / "upstream"
	    for member in tf.getmembers():
	        if not member.isfile() or "/.git" in member.name:
	            continue
	        rel = member.name[len(root) + 1:]
	        if not (rel.startswith(f"{src}/verifiers/") or rel.startswith(f"{src}/kickmix/")
	                or rel.startswith("third_party/tonylica") or rel.startswith("third_party/syed3000")
	                or rel.startswith("generators/")):
	            continue
	        out = dest / rel
	        out.parent.mkdir(parents=True, exist_ok=True)
	        with tf.extractfile(member) as fh, open(out, "wb") as f:
	            shutil.copyfileobj(fh, f)
	print("extracted", dest)
	EOF
	mkdir -p $(WORK)/verifiers $(WORK)/engine
	cp -a $(WORK)/upstream/google-verifiable-quantum-circuit-compilation/verifiers/. $(WORK)/verifiers/
	cp $(VENV)/lib/python3*/site-packages/kickmix*.so $(WORK)/engine/kickmix.cpython-311-x86_64-linux-gnu.so
	$(VENV)/bin/python - <<'EOF'
	import lzma, shutil, pathlib
	p = pathlib.Path("$(WORK)/verifiers/dfthcsos")
	xz, out = p / "FeMoCo76o113e.fcidump.xz", p / "FeMoCo76o113e.fcidump"
	if xz.exists() and not out.exists():
	    with lzma.open(xz, "rb") as s, open(out, "wb") as d:
	        shutil.copyfileobj(s, d, 1 << 22)
	print("fcidump", out.exists(), out.stat().st_size if out.exists() else 0)
	EOF

# Chemistry: lambda_eff / word-quantisation sensitivity of the shipped factor.
chem-sens: local-offline
	$(VENV)/bin/python scripts/chem_sensitivity.py --work $(WORK) \
	    --factor $(WORK)/upstream/google-verifiable-quantum-circuit-compilation/sample_submission/dfthcsos/submission.npz \
	    --out reports/chem_sensitivity.json

# invsqrt: exact score of the shipped generator plus phase-grid candidates.
invsqrt-sweep: local-offline
	cp -r $(WORK)/upstream/third_party/tonylica-32-85306-task-generators/invsqrt $(WORK)/gen_inv
	PYTHONPATH=$(WORK)/engine:$(WORK)/gen_inv $(VENV)/bin/python scripts/invsqrt_angle_sweep.py \
	    --work $(WORK) --gen $(WORK)/gen_inv --report reports/invsqrt_sweep.json

workflow-report:
	gh run list --workflow vqcc.yml --branch $$(git rev-parse --abbrev-ref HEAD) --limit 5
