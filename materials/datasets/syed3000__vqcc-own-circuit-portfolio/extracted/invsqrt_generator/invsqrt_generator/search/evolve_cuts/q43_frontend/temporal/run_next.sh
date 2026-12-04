#!/bin/bash
set -e
source fusion3_reduced_anchor/local_env.sh
"$PYTHON" -B fusion43_cuts/q43_frontend/temporal/three_t.py
"$PYTHON" -B fusion43_cuts/q43_frontend/temporal/open.py
