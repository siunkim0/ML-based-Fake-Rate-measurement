#!/usr/bin/env bash
# Create the venv for the whole chain. Run from the repository root:
#
#     bash bootstrap.sh && . .venv/bin/activate
#
# This venv cannot import ROOT — PyROOT comes from the LCG view instead, and the
# two never share a process. See docs/00_setup.md §1.
#
# If the GPU box already has a suitable conda/venv environment, skip this and
# `pip install -r requirements.txt` into that one instead.
set -euo pipefail

cd "$(dirname "$0")"
VENV=.venv

if [ ! -d "$VENV" ]; then
    python3 -m venv "$VENV"
fi
# shellcheck disable=SC1090
. "$VENV/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python - <<'PY'
import awkward, numpy, sklearn, torch, uproot, xgboost
print("torch   ", torch.__version__)
print("xgboost ", xgboost.__version__)
print("uproot  ", uproot.__version__)
print("awkward ", awkward.__version__)
print("CUDA visible to torch:", torch.cuda.is_available())
import sys
sys.path.insert(0, ".")
from src.utils import detect_gpu
print("CUDA visible to xgboost:", detect_gpu())
PY
PY_OK=$?
echo "bootstrap done (exit $PY_OK)"
