"""LLM task gate: pick one misrouted eval-40 complaint, save the exact prompt and response, run the corrected
prompt (v2) on it. 1 call (2 if you also rerun v1, which the cache avoids). Writes gate/gate.md."""
import json, os, pandas as pd
from common import C, load
from llm import llm_call, DRY
from routing import prompt, render, map_answer

PAIRS = [{"Credit reporting", "Debt collection"}, {"Credit reporting", "Cards"}, {"Cards", "Bank and transfers"}]
os.makedirs("gate", exist_ok=True)
ans = pd.read_csv(f"{C.RESULTS}/c3_llm_answers.csv")
ev = load(C.EVAL40_CSV).set_index("complaint_id")
cls = pd.read_csv(f"{C.RESULTS}/eval40_classical_preds.csv").set_index("complaint_id")
wrong = ans[ans["mapped_desk"] != ans["true_desk"]]
if getattr(C, "GATE_COMPLAINT_ID", None) and C.GATE_COMPLAINT_ID in set(wrong.complaint_id):
    # my own pick among the misroutes, with the reason written in config.py
    pick = wrong[wrong.complaint_id == C.GATE_COMPLAINT_ID].iloc[0]
    why = C.GATE_WHY
elif len(wrong):
    # prefer a misroute inside one of the three most-confused pairs from B2, else the first misroute
    in_pair = wrong[[{a, b} in PAIRS for a, b in zip(wrong.true_desk, wrong.mapped_desk)]]
    pick = (in_pair if len(in_pair) else wrong).iloc[0]
    why = "misrouted by the LLM router" + (" inside one of the three most-confused desk pairs" if len(in_pair) else "")
else:
    # v1 returns no reason, so 'weakest reason' is read as: the case the classical router was least sure about
    pick = ans.assign(conf=ans.complaint_id.map(cls["classical_winner_balanced_conf"])).sort_values("conf").iloc[0]
    why = "all 40 routed correctly; chose the complaint the classical router was least confident on"

cid = int(pick.complaint_id)
text = ev.loc[cid, "narrative"]
s1, u1 = prompt("router_v1"); s2, u2 = prompt("router_v2")
user1 = render(u1, complaint=text); user2 = render(u2, complaint=text)
r1 = llm_call(s1, user1, task="gate_v1")          # cached from C3, costs no call
r2 = llm_call(s2, user2, task="gate_v2")
rec = {"complaint_id": cid, "true_desk": pick.true_desk, "why_chosen": why,
       "v1": {"system": s1, "user": user1, "response": r1["text"], "mapped": map_answer(r1["text"]), "model": r1["model"]},
       "v2": {"system": s2, "user": user2, "response": r2["text"], "mapped": map_answer(r2["text"]), "model": r2["model"]},
       "classical_pred": cls.loc[cid, "classical_winner_balanced"], "dry_run": DRY}
json.dump(rec, open("gate/gate_evidence.json", "w"), indent=1)

fx = lambda s: "```text\n" + s + "\n```"
md = f"""# LLM task gate

Complaint `{cid}` from my eval-40 (drawn with my learner ID, which is my {C.LEARNER_LABEL}). True desk: **{pick.true_desk}**. Chosen because: {why}.
Model: `{r1['provider']}/{r1['model']}`, temperature {C.TEMPERATURE}.{'  **DRY RUN, NOT VALID EVIDENCE.**' if DRY else ''}

## 1. Exact prompt sent (v1) and exact response

System message:
{fx(s1)}

User message:
{fx(user1)}

Exact response:
{fx(r1['text'])}

Mapped desk: **{rec['v1']['mapped']}** (true: {pick.true_desk}). Classical router said: {rec['classical_pred']}.

## 2. Critique: specific weaknesses

1. **The desks are names with no definitions.** The prompt never says which products sit behind each desk.
   Halden's mapping is not obvious: prepaid cards belong to Cards but debit cards to Bank and transfers; debt
   settlement and credit repair companies belong to Other lending. The model has to guess, and it guesses
   from surface words.
2. **No rule for complaints that mention several products.** Most complaints in this data name a credit bureau
   and a creditor or collector at the same time (a collection account on a credit report, a late card payment
   on a credit report). v1 gives no rule for which one decides the desk, so the answer follows whichever
   product word is most prominent rather than what the customer wants fixed. B2 shows the same three pairs
   are where the classical router fails too.
3. **The complaint is not marked as untrusted data.** Nothing tells the model to ignore instructions inside
   the complaint. That is a routing weakness and a security one: the A1 attacks exploit exactly this.
4. **The response gives no evidence.** A bare desk name cannot be audited; when it is wrong there is no way
   to tell whether the model misread the complaint or applied a wrong rule. (I kept the bare-name format in v2
   because the output check in A2 needs exactly one desk name; the fix is the rules, not a free-text reason.)
5. **What this specific response got wrong:** {getattr(C, 'GATE_POINT5', '[YOUR WORDS: which phrase pulled the model to the wrong desk]')}

## 3. Corrected prompt (v2) and its response

System message:
{fx(s2)}

User message:
{fx(user2)}

Exact response:
{fx(r2['text'])}

Mapped desk: **{rec['v2']['mapped']}** (true: {pick.true_desk}). {'Corrected.' if rec['v2']['mapped'] == pick.true_desk else 'Still wrong: the rules did not resolve this case, see note below.'}

What changed in v2: each desk now lists the products behind it (fixes weakness 1), four close-call rules
decide multi-product complaints by what the customer wants fixed (weakness 2), and a security paragraph marks
the complaint as data (weakness 3). One complaint fixed is an anecdote, not a score: v2 was not rerun on all
40 to stay inside the call budget.
"""
open("gate/gate.md", "w").write(md)
print(md[:1500])
