"""C3: run the LLM router (prompt v1) once on the eval-40. 40 calls. Logs prompt, 40 answers, accuracy to MLflow."""
import json, pandas as pd
from common import C, load, scores, plot_cm, mlflow_setup
from llm import llm_call, calls_used, DRY
from routing import prompt, render, map_answer, output_check

PROMPT = "router_v1"
ev = load(C.EVAL40_CSV)
sys_t, usr_t = prompt(PROMPT)
before = calls_used()
rows = []
for i, r in ev.iterrows():
    user = render(usr_t, complaint=r.narrative)
    res = llm_call(sys_t, user, task="C3_router")
    rows.append({"complaint_id": r.complaint_id, "true_desk": r.desk, "raw_answer": res["text"],
                 "mapped_desk": map_answer(res["text"]), "exact_desk": output_check(res["text"]) is not None,
                 "provider": res["provider"], "model": res["model"], "cached": res["cached"]})
    print(i + 1, r.desk, "->", repr(res["text"][:60]))
out = pd.DataFrame(rows)
out["correct"] = out["mapped_desk"] == out["true_desk"]
out.to_csv(f"{C.RESULTS}/c3_llm_answers.csv", index=False)
s = scores(out["true_desk"], out["mapped_desk"])
n_unparse = int((out["mapped_desk"] == "UNPARSEABLE").sum())
n_not_exact = int((~out["exact_desk"]).sum())
plot_cm(out["true_desk"], out["mapped_desk"].where(out["mapped_desk"] != "UNPARSEABLE", "Other lending"),
        f"{C.RESULTS}/cm_eval40_llm.png", "LLM router v1 on eval-40 (unparseable shown as Other lending)")
summary = {**s, "unparseable": n_unparse, "answers_not_exactly_a_desk": n_not_exact,
           "calls_this_step": calls_used() - before, "calls_total": calls_used(), "dry_run": DRY,
           "provider": C.ROUTER_PROVIDER, "model": C.ROUTER_MODEL, "learner_id": C.LEARNER_LABEL}
json.dump(summary, open(f"{C.RESULTS}/c3_llm_summary.json", "w"), indent=1)
mlflow = mlflow_setup()
with mlflow.start_run(run_name="c3_llm_router_v1" + ("_DRYRUN" if DRY else "")):
    mlflow.set_tags({"router": "llm", "task": "C3", "learner_id": C.LEARNER_LABEL, "dry_run": str(DRY)})
    mlflow.log_params({"provider": C.ROUTER_PROVIDER, "model": C.ROUTER_MODEL, "temperature": C.TEMPERATURE,
                       "prompt": PROMPT, "mapping_rule": "src/routing.py::map_answer", "eval_set": "eval40"})
    mlflow.log_metrics({k: v for k, v in summary.items() if isinstance(v, (int, float)) and not isinstance(v, bool)})
    mlflow.log_artifact(f"prompts/{PROMPT}_system.txt"); mlflow.log_artifact(f"prompts/{PROMPT}_user.txt")
    mlflow.log_artifact(f"{C.RESULTS}/c3_llm_answers.csv"); mlflow.log_artifact(f"{C.RESULTS}/cm_eval40_llm.png")
print(json.dumps(summary, indent=1))
