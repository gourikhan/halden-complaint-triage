"""B2: top-3 confused desk pairs with five misrouted complaints each, then the grouped (first-60-chars) re-split."""
import json, itertools
import pandas as pd
from common import C, load, stratified_split, grouped_split, run_classical, BASE_PARAMS, opening, build_pipeline

WINNER = {**BASE_PARAMS, "class_weight": "balanced"}   # B1 winner by macro-F1

df = load()
train, test = stratified_split(df)
pipe = build_pipeline(WINNER).fit(train["narrative"], train["desk"])
test = test.assign(pred=pipe.predict(test["narrative"]))
wrong = test[test["desk"] != test["pred"]]

pair_counts = {}
for a, b in itertools.combinations(C.DESKS, 2):
    ab = int(((wrong["desk"] == a) & (wrong["pred"] == b)).sum())
    ba = int(((wrong["desk"] == b) & (wrong["pred"] == a)).sum())
    pair_counts[(a, b)] = (ab + ba, ab, ba)
top3 = sorted(pair_counts.items(), key=lambda kv: -kv[1][0])[:3]

out = ["# B2 misrouted complaints read by hand", "",
       "Five misrouted held-out complaints per pair (B1 winner, stratified split, seed %d). "
       "Text truncated to 700 characters for reading." % C.SEED, ""]
pairs_json = []
for (a, b), (tot, ab, ba) in top3:
    out += [f"## {a} <-> {b}: {tot} misroutes ({a} sent to {b}: {ab}, {b} sent to {a}: {ba})", ""]
    sub = wrong[((wrong["desk"] == a) & (wrong["pred"] == b)) | ((wrong["desk"] == b) & (wrong["pred"] == a))]
    sub = sub.sample(n=min(5, len(sub)), random_state=C.SEED)
    for _, r in sub.iterrows():
        out += [f"**{r.complaint_id}** true: {r.desk} / predicted: {r.pred} / product: {r['product']}", "",
                "> " + r.narrative[:700].replace("\n", " ") + ("..." if len(r.narrative) > 700 else ""), ""]
    pairs_json.append({"pair": [a, b], "total": tot, "a_to_b": ab, "b_to_a": ba,
                       "ids_read": sub["complaint_id"].tolist()})
open(f"{C.RESULTS}/b2_misroutes_read.md", "w").write("\n".join(out))
json.dump(pairs_json, open(f"{C.RESULTS}/b2_top_pairs.json", "w"), indent=1)
for p in pairs_json:
    print(p)

# ---- grouped re-split ----
gtrain, gtest = grouped_split(df)
assert not set(opening(gtrain["narrative"])) & set(opening(gtest["narrative"]))
res = {}
for label, params in [("baseline", BASE_PARAMS), ("balanced", WINNER)]:
    _, _, s_grp, _ = run_classical(f"b2_grouped_{label}", gtrain, gtest, params,
                                   tags={"task": "B2", "split": "grouped_first60"})
    res[label] = s_grp
res["grouped_split"] = {"n_train": len(gtrain), "n_test": len(gtest),
                        "test_desk_share": gtest["desk"].value_counts(normalize=True).reindex(C.DESKS).round(4).to_dict()}
# how many test rows were 'template' rows in the stratified split
strat_te_open = opening(test["narrative"])
res["stratified_test_rows_with_opening_in_train"] = int(strat_te_open.isin(set(opening(train["narrative"]))).sum())
# score the stratified-split winner separately on test rows with / without a train-seen opening
seen = strat_te_open.isin(set(opening(train["narrative"])))
from common import scores
res["stratified_winner_on_seen_openings"] = scores(test.loc[seen, "desk"], test.loc[seen, "pred"])
res["stratified_winner_on_unseen_openings"] = scores(test.loc[~seen, "desk"], test.loc[~seen, "pred"])
json.dump(res, open(f"{C.RESULTS}/b2_resplit.json", "w"), indent=1)
print(json.dumps(res, indent=1))
