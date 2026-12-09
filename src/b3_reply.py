"""B3: second prompt step. Takes each routed eval-40 complaint (desk from the C3 router) and asks for a JSON
holding reply with fields desk, reply, needs_human. 40 calls. Reports the valid-output count."""
import json, re, pandas as pd
from common import C, load, mlflow_setup
from llm import llm_call, calls_used, DRY
from routing import prompt, render

ev = load(C.EVAL40_CSV).set_index("complaint_id")
routed = pd.read_csv(f"{C.RESULTS}/c3_llm_answers.csv")
sys_t, usr_t = prompt("reply")


def validate(raw, routed_desk):
    """Strict: the raw output must parse as JSON with no fences or extra text, have exactly the three
    fields, desk must equal the routed desk, reply a non-empty string, needs_human a JSON boolean."""
    res = {"json_strict": False, "json_after_fence_strip": False, "fields_exact": False,
           "desk_ok": False, "reply_ok": False, "needs_human_bool": False}
    obj = None
    try:
        obj = json.loads(raw); res["json_strict"] = True; res["json_after_fence_strip"] = True
    except Exception:
        m = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw or "")
        try:
            obj = json.loads(m); res["json_after_fence_strip"] = True
        except Exception:
            pass
    if isinstance(obj, dict):
        res["fields_exact"] = set(obj) == {"desk", "reply", "needs_human"}
        res["desk_ok"] = obj.get("desk") == routed_desk
        res["reply_ok"] = isinstance(obj.get("reply"), str) and len(obj["reply"].strip()) > 0
        res["needs_human_bool"] = isinstance(obj.get("needs_human"), bool)
    res["valid"] = res["json_strict"] and res["fields_exact"] and res["reply_ok"] and res["needs_human_bool"]
    res["valid_and_desk_matches"] = res["valid"] and res["desk_ok"]
    return res, obj


before = calls_used()
rows = []
for _, r in routed.iterrows():
    desk = r.mapped_desk if r.mapped_desk != "UNPARSEABLE" else str(r.raw_answer).strip()
    out = llm_call(sys_t, render(usr_t, desk=desk, complaint=ev.loc[r.complaint_id, "narrative"]),
                   task="B3_reply", max_tokens=300)
    v, obj = validate(out["text"], desk)
    rows.append({"complaint_id": r.complaint_id, "routed_desk": desk, "raw": out["text"], **v,
                 "needs_human": obj.get("needs_human") if isinstance(obj, dict) else None})
df = pd.DataFrame(rows)
df.to_csv(f"{C.RESULTS}/b3_replies.csv", index=False)
summary = {"n": len(df), "valid_json_with_right_fields": int(df["valid"].sum()),
           "valid_and_desk_matches_input": int(df["valid_and_desk_matches"].sum()),
           "parseable_only_after_stripping_code_fences": int((df.json_after_fence_strip & ~df.json_strict).sum()),
           "not_json_at_all": int((~df.json_after_fence_strip).sum()),
           "needs_human_true": int((df["needs_human"] == True).sum()),
           "calls_this_step": calls_used() - before, "calls_total": calls_used(), "dry_run": DRY}
json.dump(summary, open(f"{C.RESULTS}/b3_summary.json", "w"), indent=1)
mlflow = mlflow_setup()
with mlflow.start_run(run_name="b3_reply_step" + ("_DRYRUN" if DRY else "")):
    mlflow.set_tags({"router": "llm", "task": "B3", "dry_run": str(DRY)})
    mlflow.log_params({"provider": C.ROUTER_PROVIDER, "model": C.ROUTER_MODEL, "prompt": "reply"})
    mlflow.log_metrics({k: v for k, v in summary.items() if not isinstance(v, bool)})
    mlflow.log_artifact("prompts/reply_system.txt"); mlflow.log_artifact(f"{C.RESULTS}/b3_replies.csv")
print(json.dumps(summary, indent=1))
