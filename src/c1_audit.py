"""C1: audit halden_sample.csv and create the stratified 80/20 split with a fixed seed."""
import json
from common import C, load, opening, stratified_split
import pandas as pd

df = load()
n = len(df)
L = df["narrative"].str.len()
mix = df["desk"].value_counts(normalize=True).reindex(C.DESKS).round(4)
majority_desk = mix.idxmax()

op = opening(df["narrative"])
op_counts = op.map(op.value_counts())
shared_open = int((op_counts > 1).sum())                       # narratives whose opening appears elsewhere
op_lower = opening(df["narrative"].str.lower())
shared_open_ci = int((op_lower.map(op_lower.value_counts()) > 1).sum())
top_openings = op.value_counts().head(5)

train, test = stratified_split(df)
tr_open, te_open = set(opening(train["narrative"])), opening(test["narrative"])
test_rows_with_train_opening = int(te_open.isin(tr_open).sum())
openings_on_both_sides = len(tr_open & set(te_open))

audit = {
    "rows": n,
    "desk_share": mix.to_dict(),
    "majority_desk": majority_desk,
    "majority_desk_accuracy": round(float(mix.max()), 4),
    "narrative_len_median": int(L.median()),
    "narrative_len_p99": int(L.quantile(0.99)),
    "narrative_len_max": int(L.max()),
    "share_with_XXXX": round(float(df["narrative"].str.contains("XXXX").mean()), 4),
    "narratives_sharing_first60_with_another": shared_open,
    "same_but_case_insensitive": shared_open_ci,
    "distinct_repeated_openings": int((op.value_counts() > 1).sum()),
    "top_repeated_openings": top_openings.to_dict(),
    "split": {"method": "stratified by desk", "seed": C.SEED, "test_size": C.TEST_SIZE,
              "n_train": len(train), "n_test": len(test),
              "distinct_openings_on_both_sides": openings_on_both_sides,
              "test_rows_whose_opening_is_in_train": test_rows_with_train_opening},
    "test_desk_share": test["desk"].value_counts(normalize=True).reindex(C.DESKS).round(4).to_dict(),
}
json.dump(audit, open(f"{C.RESULTS}/audit.json", "w"), indent=1)

lines = ["| Desk | Share of 20,000 |", "|---|---|"]
lines += [f"| {d} | {v:.1%} |" for d, v in mix.items()]
lines += ["", "| Audit measure | Value |", "|---|---|",
          f"| Accuracy of always predicting '{majority_desk}' | {mix.max():.3f} |",
          f"| Median narrative length (chars) | {audit['narrative_len_median']} |",
          f"| 99th percentile length (chars) | {audit['narrative_len_p99']} |",
          f"| Share containing XXXX | {audit['share_with_XXXX']:.1%} |",
          f"| Narratives sharing first 60 chars with another narrative | {shared_open:,} |",
          f"| Same, ignoring case | {shared_open_ci:,} |",
          f"| Test rows whose opening also appears in train (stratified split) | {test_rows_with_train_opening} |"]
open(f"{C.RESULTS}/audit.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
print("\nTop repeated openings:\n", top_openings.to_string())
