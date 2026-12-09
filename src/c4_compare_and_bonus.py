"""C4: one comparison table for both routers. Bonus: hybrid router (classical first, LLM only when the
classical model is unsure), evaluated on the eval-40 with the answers already logged in C3. No new calls."""
import json, pandas as pd, numpy as np
from common import C, load, scores
from sklearn.metrics import recall_score

mix = load(C.SAMPLE_CSV)["desk"].value_counts(normalize=True).reindex(C.DESKS)
c3 = pd.read_csv(f"{C.RESULTS}/c3_llm_answers.csv")
cl = pd.read_csv(f"{C.RESULTS}/eval40_classical_preds.csv")
ev = cl.merge(c3[["complaint_id", "mapped_desk"]], on="complaint_id")
c4c = json.load(open(f"{C.RESULTS}/c4_classical_eval40.json"))
c3s = json.load(open(f"{C.RESULTS}/c3_llm_summary.json"))
audit = json.load(open(f"{C.RESULTS}/audit.json"))


def mix_weighted_misroutes(y, p):
    """eval-40 is balanced (5 per desk). Re-weight per-desk error by Halden's real desk mix to estimate
    misroutes per 1,000 real complaints. 5 complaints per desk makes this a rough estimate."""
    rec = recall_score(y, p, labels=C.DESKS, average=None, zero_division=0)
    return round(float(((1 - rec) * mix.values).sum() * 1000), 0)


rows = [
    ("Always 'Credit reporting' (baseline)", "held-out 4,000", audit["majority_desk_accuracy"],
     round(2 * audit["majority_desk_accuracy"] / (1 + audit["majority_desk_accuracy"]) / 8, 3),
     round((1 - audit["majority_desk_accuracy"]) * 1000), "n/a"),
    ("Classical TF-IDF+LR, no weights (C2)", "held-out 4,000", *[c4c["baseline"]["heldout"][k] for k in ["accuracy", "macro_f1", "misroutes_per_1000"]], "n/a"),
    ("Classical TF-IDF+LR, balanced (B1 winner)", "held-out 4,000", *[c4c["winner_balanced"]["heldout"][k] for k in ["accuracy", "macro_f1", "misroutes_per_1000"]], "n/a"),
    ("Classical, no weights (C2)", "eval-40", *[c4c["baseline"]["eval40"][k] for k in ["accuracy", "macro_f1", "misroutes_per_1000"]],
     mix_weighted_misroutes(ev.desk, ev.classical_baseline)),
    ("Classical, balanced (B1 winner)", "eval-40", *[c4c["winner_balanced"]["eval40"][k] for k in ["accuracy", "macro_f1", "misroutes_per_1000"]],
     mix_weighted_misroutes(ev.desk, ev.classical_winner_balanced)),
    (f"LLM router v1 ({c3s['model']})", "eval-40", c3s["accuracy"], c3s["macro_f1"], c3s["misroutes_per_1000"],
     mix_weighted_misroutes(ev.desk, ev.mapped_desk)),
]
md = ["| Router | Scored on | Accuracy | Macro-F1 | Misroutes per 1,000 | Misroutes per 1,000 at Halden's desk mix (est.) |",
      "|---|---|---|---|---|---|"]
md += [f"| {r[0]} | {r[1]} | {r[2]:.3f} | {r[3]:.3f} | {r[4]:.0f} | {r[5] if r[5] == 'n/a' else int(r[5])} |" for r in rows]
md.append(f"\nLLM unparseable answers on eval-40: {c3s['unparseable']} (scored as wrong). "
          f"Answers that were not exactly a desk name: {c3s['answers_not_exactly_a_desk']}. Dry run: {c3s['dry_run']}.")
md.append("Baseline macro-F1: predicting one desk gives F1 on that desk only, averaged over 8 desks.")
open(f"{C.RESULTS}/comparison.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))

# ---------- Bonus: hybrid router ----------
prof = pd.DataFrame(json.load(open(f"{C.RESULTS}/bonus_confidence_profile.json"))).set_index("threshold")
hy = []
for t in [0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01]:
    use_llm = ev.classical_winner_balanced_conf < t
    pred = np.where(use_llm, ev.mapped_desk, ev.classical_winner_balanced)
    s = scores(ev.desk, pred)
    row = {"threshold": t, "llm_calls_on_eval40": int(use_llm.sum()), **s,
           "llm_acc_on_its_share": round(float((ev.mapped_desk[use_llm] == ev.desk[use_llm]).mean()), 3) if use_llm.any() else None,
           "classical_acc_on_same_share": round(float((ev.classical_winner_balanced[use_llm] == ev.desk[use_llm]).mean()), 3) if use_llm.any() else None}
    if t in prof.index:
        row["heldout_llm_calls_per_1000"] = int(prof.loc[t, "llm_calls_per_1000"])
        row["heldout_classical_acc_when_sure"] = float(prof.loc[t, "classical_acc_when_sure"])
        row["heldout_classical_acc_when_unsure"] = float(prof.loc[t, "classical_acc_when_unsure"])
    hy.append(row)
hy = pd.DataFrame(hy)
hy["label"] = hy.threshold.map(lambda t: "classical only" if t == 0 else ("LLM only" if t > 1 else f"LLM when conf < {t}"))
hy.to_csv(f"{C.RESULTS}/bonus_hybrid.csv", index=False)
cols = ["label", "llm_calls_on_eval40", "accuracy", "macro_f1", "llm_acc_on_its_share",
        "classical_acc_on_same_share", "heldout_llm_calls_per_1000", "heldout_classical_acc_when_unsure"]
tbl = hy[cols].to_markdown(index=False) if hasattr(hy, "to_markdown") else hy[cols].to_string(index=False)
open(f"{C.RESULTS}/bonus_hybrid.md", "w").write(tbl + "\n")
print(hy[cols].to_string(index=False))

# ---------- log the comparison and the hybrid to MLflow (no LLM calls) ----------
from common import mlflow_setup
mlflow = mlflow_setup()
with mlflow.start_run(run_name="c4_comparison_and_bonus_hybrid" + ("_DRYRUN" if c3s["dry_run"] else "")):
    mlflow.set_tags({"task": "C4+bonus", "dry_run": str(c3s["dry_run"])})
    mlflow.log_params({"llm_model": c3s["model"], "classical": "balanced TF-IDF+LR (B1 winner)",
                       "hybrid_rule": "LLM answer when classical max probability < threshold"})
    for _, row in hy.iterrows():
        tag = "llm_only" if row.threshold > 1 else ("classical_only" if row.threshold == 0 else f"t{row.threshold}")
        mlflow.log_metrics({f"hybrid_{tag}_eval40_accuracy": row.accuracy, f"hybrid_{tag}_eval40_macro_f1": row.macro_f1,
                            f"hybrid_{tag}_llm_calls_eval40": row.llm_calls_on_eval40})
    mlflow.log_artifact(f"{C.RESULTS}/comparison.md"); mlflow.log_artifact(f"{C.RESULTS}/bonus_hybrid.csv")
