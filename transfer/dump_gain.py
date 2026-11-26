import json, os, sys
import xgboost as xgb
M = f"{os.environ.get('NEURALFR_BDT', '/data6/Users/snuintern2/BDT')}/fakeflavor/data/models"
def gain(stem):   # == flavor_v3/deck_figs.py::gain_rank
    meta = json.load(open(f"{M}/{stem}.meta.json"))
    m = xgb.XGBClassifier(); m.load_model(f"{M}/{stem}.json")
    b = m.get_booster(); b.feature_names = list(meta["features"])
    g = b.get_score(importance_type="gain")
    return {f: float(g.get(f, 0.0)) for f in meta["features"]}
SUF = sys.argv[2] if len(sys.argv) > 2 else "r3wp"
KS = sys.argv[3] if len(sys.argv) > 3 else "ks78"   # ks76 for 2024
out = {"qcd": gain(f"flavor_{KS}_qcd_{SUF}"), "ttlj": gain(f"flavor_{KS}_ttlj_{SUF}")}
json.dump(out, open(sys.argv[1], "w"), indent=1)
for k, v in out.items():
    print(k, len(v), "top5:", [(f, round(g, 1)) for f, g in sorted(v.items(), key=lambda kv: -kv[1])[:5]], "zero:", [f for f, g in v.items() if g == 0])
