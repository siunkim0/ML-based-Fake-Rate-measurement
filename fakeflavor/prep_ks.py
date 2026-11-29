"""ntuples_nff3 -> ntuples_nff3_ks: flavor 0-3, MET<25 & MT<25, + mu_ip3derr / mu_invip3derr.

Run from /data6/Users/snuintern2/BDT with .venv-fakeflavor/bin/python.
Optional args: SRC DST (default ntuples_nff3 -> ntuples_nff3_ks). The SIP3D<5
run uses the MatchWP production: ntuples_nff3wp -> ntuples_nff3wp_ks.
MEASREG=0 keeps the rows above MET 25 / MT 25.
"""
import os
import sys
from pathlib import Path

import awkward as ak
import numpy as np
import pyarrow.parquet as pq

from fakeflavor.features import FEATURES_KS78

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "fakeflavor/data/ntuples_nff3")
DST = Path(sys.argv[2] if len(sys.argv) > 2 else "fakeflavor/data/ntuples_nff3_ks")
DST.mkdir(parents=True, exist_ok=True)
MEASREG = os.environ.get('MEASREG', '1') not in ('0', '', 'false', 'False')

for s in ["QCD_MuEnriched", "TTLJ"]:
    # Read, mask and write entirely through awkward: train.py reads with
    # ak.from_parquet, which needs the awkward schema metadata to describe
    # every column, appended ones included (a pyarrow append_column does not).
    arr = ak.from_parquet(SRC / f"{s}.parquet")
    fl = ak.to_numpy(arr["flavor"])
    keep = (fl >= 0) & (fl <= 3)
    if MEASREG:
        keep &= (ak.to_numpy(arr["ev_met"]) < 25) & (ak.to_numpy(arr["ev_mt"]) < 25)
    arr = arr[keep]
    ip = np.abs(ak.to_numpy(arr["mu_ip3d"]).astype(np.float64))
    sip = np.abs(ak.to_numpy(arr["mu_sip3d"]).astype(np.float64))
    with np.errstate(divide="ignore", invalid="ignore"):
        err = np.where(sip != 0, ip / sip, np.nan).astype(np.float32)
        inv = np.where(ip != 0, sip / ip, np.nan).astype(np.float32)
    arr = ak.with_field(arr, err, "mu_ip3derr")
    arr = ak.with_field(arr, inv, "mu_invip3derr")
    ak.to_parquet(arr, DST / f"{s}.parquet")
    t = pq.read_table(DST / f"{s}.parquet")

    df = t.select(["era", "flavor"]).to_pandas()
    print(f"== {s}: {t.num_rows} rows")
    print(df.groupby(["era", "flavor"]).size().unstack(fill_value=0))
    for f in FEATURES_KS78:
        if f not in t.column_names:   # 2024 (NanoAODv15): mu_mvaTTH and jet_qgl do not exist -> feature set ks76
            print(f"   {f:22s} not in this production")
            continue
        a = t[f].to_numpy(zero_copy_only=False).astype(np.float64)
        fin = a[np.isfinite(a)]
        nan = 1 - len(fin) / len(a)
        if len(fin) == 0 or fin.min() == fin.max() or nan > 0.5:
            print(f"   {f:22s} NaN {nan:6.1%}  unique-finite "
                  f"{len(np.unique(fin)) if len(fin) else 0}"
                  f"{'  range ' + str((fin.min(), fin.max())) if len(fin) else ''}")
