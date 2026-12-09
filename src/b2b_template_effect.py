"""B2 follow-up: why did the grouped re-split barely move the scores? Accuracy on templated vs organic rows."""
import json
from common import C, load, opening, stratified_split, grouped_split, build_pipeline, BASE_PARAMS, scores

WINNER = {**BASE_PARAMS, "class_weight": "balanced"}
df = load()
op = opening(df["narrative"])
templ = op.map(op.value_counts()) > 1          # opening shared with at least one other narrative
out = {"templated_rows": int(templ.sum()), "templated_share": round(float(templ.mean()), 4),
       "templated_desk_mix": df[templ]["desk"].value_counts(normalize=True).round(3).to_dict()}
for name, (tr, te) in {"stratified": stratified_split(df), "grouped": grouped_split(df)}.items():
    pred = build_pipeline(WINNER).fit(tr["narrative"], tr["desk"]).predict(te["narrative"])
    t = templ.loc[te.index].values
    out[name] = {"templated_test_rows": int(t.sum()),
                 "templated": scores(te["desk"][t], pred[t]), "organic": scores(te["desk"][~t], pred[~t])}
# same split of templated vs organic on the drift window, full-sample model (as in A3)
import joblib, os
dr = load(C.DRIFT_CSV); dop = opening(dr["narrative"]); dt = (dop.map(dop.value_counts()) > 1).values
full = joblib.load("models/classical_winner_full.joblib") if os.path.exists("models/classical_winner_full.joblib") \
    else build_pipeline(WINNER).fit(df["narrative"], df["desk"])
dp = full.predict(dr["narrative"])
out["drift"] = {"templated_rows": int(dt.sum()), "templated": scores(dr["desk"][dt], dp[dt]),
                "organic": scores(dr["desk"][~dt], dp[~dt])}
json.dump(out, open(f"{C.RESULTS}/b2_template_effect.json", "w"), indent=1)
print(json.dumps(out, indent=1))
