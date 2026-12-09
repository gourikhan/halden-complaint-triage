"""C2: baseline TF-IDF + logistic regression router. B1: one-change-at-a-time experiments, winner by macro-F1."""
import json
from common import C, load, stratified_split, run_classical, BASE_PARAMS

df = load()
train, test = stratified_split(df)

experiments = [
    ("c2_baseline", {}),                                     # C2
    ("b1_balanced_weights", {"class_weight": "balanced"}),   # B1: one change each vs baseline
    ("b1_unigrams_only", {"ngram_max": 1}),
    ("b1_C_0.5_stronger_reg", {"C": 0.5}),
    ("b1_C_20_weaker_reg", {"C": 20.0}),
    ("b1_min_df_5", {"min_df": 5}),
]

rows = []
for name, change in experiments:
    p = {**BASE_PARAMS, **change}
    _, _, s, rep = run_classical(name, train, test, p,
                                 tags={"task": "C2" if name.startswith("c2") else "B1",
                                       "changed": json.dumps(change) or "none", "split": "stratified"})
    small = {d: round(rep[d]["f1-score"], 3) for d in ["Mortgage", "Student loan", "Vehicle loan", "Other lending"]}
    rows.append({"run": name, "change_vs_baseline": json.dumps(change) if change else "baseline", **s,
                 "f1_other_lending": small["Other lending"], "f1_vehicle_loan": small["Vehicle loan"]})
    print(name, s, small)

best = max(rows, key=lambda r: r["macro_f1"])
json.dump({"runs": rows, "winner_by_macro_f1": best["run"]}, open(f"{C.RESULTS}/b1_runs.json", "w"), indent=1)
lines = ["| Run | Change vs baseline | Accuracy | Macro-F1 | Misroutes / 1,000 | F1 Other lending | F1 Vehicle loan |",
         "|---|---|---|---|---|---|---|"]
for r in rows:
    lines.append(f"| {r['run']} | {r['change_vs_baseline']} | {r['accuracy']:.3f} | {r['macro_f1']:.3f} | "
                 f"{r['misroutes_per_1000']:.0f} | {r['f1_other_lending']:.3f} | {r['f1_vehicle_loan']:.3f} |")
lines.append(f"\nWinner by macro-F1: **{best['run']}**")
open(f"{C.RESULTS}/b1_runs.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
