"""C4 (classical side): score routers on the eval-40. A3: drift check on drift_window.csv.
Bonus (classical side): confidence profile for a hybrid router. Saves the winner model for the LLM steps."""
import json, os
import numpy as np, pandas as pd, joblib
from common import C, load, stratified_split, build_pipeline, scores, plot_cm, mlflow_setup, BASE_PARAMS, opening

WINNER = {**BASE_PARAMS, "class_weight": "balanced"}
df = load()
train, test = stratified_split(df)
ev = load(C.EVAL40_CSV)
mlflow = mlflow_setup()
os.makedirs("models", exist_ok=True)

# ---------- C4: classical routers on eval-40 (trained on the training split only) ----------
out = {}
for label, params in [("baseline", BASE_PARAMS), ("winner_balanced", WINNER)]:
    pipe = build_pipeline(params).fit(train["narrative"], train["desk"])
    p_ev = pipe.predict(ev["narrative"])
    proba = pipe.predict_proba(ev["narrative"])
    s_ev = scores(ev["desk"], p_ev)
    s_ho = scores(test["desk"], pipe.predict(test["narrative"]))
    out[label] = {"eval40": s_ev, "heldout": s_ho}
    ev[f"classical_{label}"] = p_ev
    ev[f"classical_{label}_conf"] = proba.max(1).round(3)
    plot_cm(ev["desk"], p_ev, f"{C.RESULTS}/cm_eval40_classical_{label}.png", f"Classical {label} on eval-40")
    with mlflow.start_run(run_name=f"c4_eval40_classical_{label}"):
        mlflow.set_tags({"router": "classical", "task": "C4", "learner_id": C.LEARNER_LABEL})
        mlflow.log_params({**params, "seed": C.SEED, "eval_set": "eval40"})
        mlflow.log_metrics({f"eval40_{k}": v for k, v in s_ev.items()} | {f"heldout_{k}": v for k, v in s_ho.items()})
        mlflow.log_artifact(f"{C.RESULTS}/cm_eval40_classical_{label}.png")
    if label == "winner_balanced":
        joblib.dump(pipe, "models/classical_winner_trainsplit.joblib")
        test_proba = pipe.predict_proba(test["narrative"])
        test_pred = pipe.classes_[test_proba.argmax(1)]
        test_conf = test_proba.max(1)
ev[["complaint_id", "desk", "classical_baseline", "classical_baseline_conf",
    "classical_winner_balanced", "classical_winner_balanced_conf"]].to_csv(f"{C.RESULTS}/eval40_classical_preds.csv", index=False)
json.dump(out, open(f"{C.RESULTS}/c4_classical_eval40.json", "w"), indent=1)
print(json.dumps(out, indent=1))

# ---------- Bonus (classical side): how confident is the winner, and how accurate when unsure? ----------
hy = []
y = test["desk"].values
for t in [0.5, 0.6, 0.7, 0.8, 0.9]:
    unsure = test_conf < t
    hy.append({"threshold": t, "share_sent_to_llm": round(float(unsure.mean()), 4),
               "classical_acc_when_sure": round(float((test_pred[~unsure] == y[~unsure]).mean()), 4),
               "classical_acc_when_unsure": round(float((test_pred[unsure] == y[unsure]).mean()), 4),
               "llm_calls_per_1000": int(round(unsure.mean() * 1000))})
json.dump(hy, open(f"{C.RESULTS}/bonus_confidence_profile.json", "w"), indent=1)
print(pd.DataFrame(hy).to_string(index=False))

# ---------- A3: drift check ----------
dr = load(C.DRIFT_CSV)
full = build_pipeline(WINNER).fit(df["narrative"], df["desk"])          # chosen router retrained on all 20,000
joblib.dump(full, "models/classical_winner_full.joblib")
p_dr = full.predict(dr["narrative"])
s_dr = scores(dr["desk"], p_dr)
s_ho_w = out["winner_balanced"]["heldout"]
from sklearn.metrics import f1_score
per_desk_ho = f1_score(test["desk"], test_pred, labels=C.DESKS, average=None)
per_desk_dr = f1_score(dr["desk"], p_dr, labels=C.DESKS, average=None)
plot_cm(dr["desk"], p_dr, f"{C.RESULTS}/cm_drift.png", "Winner (trained on full sample) on drift window")
mix_s = df["desk"].value_counts(normalize=True).reindex(C.DESKS)
mix_d = dr["desk"].value_counts(normalize=True).reindex(C.DESKS)
pred_mix_d = pd.Series(p_dr).value_counts(normalize=True).reindex(C.DESKS).fillna(0)
drift = {
    "rows": len(dr), "date_range": [dr["date_received"].min(), dr["date_received"].max()],
    "sample_date_range": [df["date_received"].min(), df["date_received"].max()],
    "desk_mix": {d: {"sample": round(mix_s[d], 4), "drift": round(mix_d[d], 4),
                     "change_pts": round((mix_d[d] - mix_s[d]) * 100, 1),
                     "predicted_share_drift": round(pred_mix_d[d], 4)} for d in C.DESKS},
    "median_len": {"sample": int(df["narrative"].str.len().median()), "drift": int(dr["narrative"].str.len().median())},
    "p99_len": {"sample": int(df["narrative"].str.len().quantile(.99)), "drift": int(dr["narrative"].str.len().quantile(.99))},
    "share_XXXX": {"sample": round(df["narrative"].str.contains("XXXX").mean(), 4),
                   "drift": round(dr["narrative"].str.contains("XXXX").mean(), 4)},
    "share_sharing_first60": {"sample": round(float((opening(df.narrative).map(opening(df.narrative).value_counts()) > 1).mean()), 4),
                              "drift": round(float((opening(dr.narrative).map(opening(dr.narrative).value_counts()) > 1).mean()), 4)},
    "majority_desk_accuracy_drift": round(float(mix_d.max()), 4),
    "scores_heldout_trainsplit_model": s_ho_w, "scores_drift_full_model": s_dr,
    "per_desk_f1": {d: {"heldout": round(a, 3), "drift": round(b, 3)} for d, a, b in zip(C.DESKS, per_desk_ho, per_desk_dr)},
    "mean_confidence": {"heldout": round(float(test_conf.mean()), 3),
                        "drift": round(float(full.predict_proba(dr["narrative"]).max(1).mean()), 3)},
}
json.dump(drift, open(f"{C.RESULTS}/a3_drift.json", "w"), indent=1)
with mlflow.start_run(run_name="a3_drift_window"):
    mlflow.set_tags({"router": "classical", "task": "A3"})
    mlflow.log_params({**WINNER, "trained_on": "full halden_sample (20,000)", "scored_on": "drift_window.csv"})
    mlflow.log_metrics({f"drift_{k}": v for k, v in s_dr.items()} |
                       {"drift_median_len": drift["median_len"]["drift"],
                        "drift_share_credit_reporting": drift["desk_mix"]["Credit reporting"]["drift"]})
    mlflow.log_artifact(f"{C.RESULTS}/a3_drift.json"); mlflow.log_artifact(f"{C.RESULTS}/cm_drift.png")
print(json.dumps(drift, indent=1))
