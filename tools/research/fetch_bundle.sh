#!/usr/bin/env bash
# Download the newest competition bundle artifact straight from the REST API.
#
# `gh run download` resolves the artifact by name within one run and fails ("no valid artifacts found")
# when the run id is wrong or the artifact has been garbage-collected.  Querying the artifact list
# directly is more robust: we pick the newest non-expired `competition-bundle` and stream its zip.
set -euo pipefail

DEST="${1:-downloads/competition}"
mkdir -p "${DEST}" reports

TOKEN="${GH_TOKEN:-$(gh auth token)}"
REPO="${GITHUB_REPOSITORY:-johnlikescarrot/google-verifiable-quantum-circuit-compilation}"
ARTIFACT_ID="$(curl -sf -H "Authorization: token ${TOKEN}" \
  "https://api.github.com/repos/${REPO}/actions/artifacts?per_page=100" \
  | tee /tmp/artifacts.json | python3 -c '
import json, sys
data = json.load(sys.stdin)
for art in data.get("artifacts", []):
    if art["name"] == "competition-bundle" and not art["expired"]:
        print(art["id"])
        break
')"

if [ -z "${ARTIFACT_ID}" ]; then
  echo "no competition-bundle artifact available"
  exit 1
fi

echo "resolving download URL for artifact ${ARTIFACT_ID}"
URL="$(curl -s -D /tmp/bundle.headers -o /tmp/bundle.page -H "Authorization: token ${TOKEN}" \
  "https://api.github.com/repos/${REPO}/actions/artifacts/${ARTIFACT_ID}/zip" \
  | true; grep -i '^location:' /tmp/bundle.headers | tr -d '\r' | cut -d' ' -f2-)"
if [ -z "${URL}" ]; then
  echo "artifact ${ARTIFACT_ID} has no download URL"
  exit 1
fi

echo "downloading competition bundle artifact ${ARTIFACT_ID}"
python3 - <<'PYEOF'
import json
try:
    data = json.load(open("/tmp/artifacts.json"))
except Exception as exc:  # noqa: BLE001
    print("cannot parse artifacts listing:", exc)
else:
    print("artifacts visible:", len(data.get("artifacts", [])))
    for art in data.get("artifacts", [])[:5]:
        print(" ", art["name"], art["id"], art["expired"])
PYEOF
curl -fL "${URL}" -o /tmp/competition-bundle.zip || { echo "bundle download failed"; exit 1; }
python3 - "${DEST}" <<'PY'
import sys, zipfile
dest = sys.argv[1]
with zipfile.ZipFile("/tmp/competition-bundle.zip") as zf:
    zf.extractall(dest)
print(f"extracted {len(zf.namelist()) if False else 'bundle'} into {dest}")
PY
ls -l "${DEST}/verifiers/dfthcsos/FeMoCo76o113e.fcidump"
