# Model card: Halden complaint router (classical, v1)

**Model.** TF-IDF (word 1-2 grams, min_df 2, sublinear tf, up to 200k features) + multinomial logistic
regression (C = 4, balanced class weights), scikit-learn 1.9.1. Chosen in B1 by macro-F1. MLflow runs
`b1_balanced_weights` (held-out) and `a3_drift_window` (production candidate, retrained on all 20,000).

**Intended use.** Suggest one of eight desks for a free-text consumer complaint so a coordinator does not
have to read every complaint from scratch. Output is a desk plus a confidence score. In the deployment I
recommend, complaints under 0.7 confidence (31% of held-out traffic) go to the LLM router instead, behind the
input screen and the exact-desk output check.

**Data.** 20,000 CFPB complaints with published narratives, September 2023 to March 2024, mapped from 11 CFPB
products to 8 desks. Imbalanced: Credit reporting 60.4%, Other lending 1.5%. 85% contain the mask token XXXX;
25.9% share their opening with another complaint (mostly templated credit-report dispute letters). Only
consumers who agreed to publish a narrative are included, so the data describes them, not all complainants.
Labels are the product the consumer chose on the form, so some labels are wrong.

**Metrics** (stratified 80/20 split, seed 42, 4,000 held-out complaints).

| | Accuracy | Macro-F1 | Misroutes / 1,000 |
|---|---|---|---|
| Always predict Credit reporting | 0.604 | 0.094 | 396 |
| This model, held-out | 0.855 | 0.761 | 146 |
| This model, grouped re-split | 0.853 | 0.760 | 147 |
| This model, my eval-40 (5 per desk) | 0.775 | 0.773 | 225 |
| This model, drift window (Nov-Dec 2025) | 0.856 | 0.759 | 144 |

Per-desk F1 (held-out): Credit reporting 0.91, Bank and transfers 0.87, Student loan 0.86, Mortgage 0.83,
Cards 0.75, Debt collection 0.72, Vehicle loan 0.67, Other lending 0.49.

**Known failure modes.**
* Credit reporting vs Debt collection is 35% of all misroutes; Credit reporting vs Cards another 16%;
  Cards vs Bank and transfers 10%. Many of these are complaints that genuinely span two desks.
* Other lending (payday, title, personal loans, credit repair) is the weakest desk: about half its
  complaints go elsewhere. These are often the most financially stretched customers.
* Accuracy on organic, non-templated complaints is 82%, not 85.5%. The headline is lifted by easy templates.
* It cannot read intent. A complaint about a card that appears on a credit report is routed by word counts.
* It is not vulnerable to prompt injection in the LLM sense (it follows no instructions), but planted
  desk-specific words can still push it.

**Never use it for.** Deciding whether a complaint is valid, its priority, or any outcome for the customer.
Routing anything that is not a consumer complaint in English. Replacing the human review of complaints that
mention legal action, regulators, fraud or hardship. Any product not in the eight-desk mapping (new CFPB
products must be mapped before the model sees them). Scoring or profiling customers.

## Drift check (A3)

Model retrained on all 20,000 and run on `drift_window.csv` (2,000 complaints, November to December 2025).

| | Sample (2023-24) | Drift window (2025) |
|---|---|---|
| Credit reporting share | 60.4% | 53.6% |
| Bank and transfers share | 9.9% | 14.4% |
| Debt collection share | 10.9% | 13.5% |
| Student loan share | 3.1% | 1.4% |
| Median narrative length | 790 chars | 965 chars |
| Share with a repeated opening | 25.9% | 12.1% |
| Accuracy / macro-F1 | 0.855 / 0.761 (held-out) | 0.856 / 0.759 |
| Organic (non-templated) accuracy | 0.821 | 0.841 |
| F1 Other lending / Student loan | 0.49 / 0.86 | 0.31 / 0.76 |

**Finding.** The inputs shifted on every measure I checked, and the overall scores did not move. Templated
letters halved, which on its own should cost accuracy, but the organic complaints scored better (longer,
more Bank and transfers, which is an easy desk), and the two effects roughly cancelled. That is luck in the
mix, not robustness I can rely on. Two small desks fell: Other lending F1 0.49 to 0.31 and Student loan 0.86
to 0.76, on only 48 and 27 drift complaints, so I cannot tell a real drop from noise yet. Caveat: held-out
used the 16,000-row training split, the drift run used all 20,000.

**What I would monitor weekly in production.** Predicted desk mix against the last 8 weeks (a desk moving
by more than 3 points), share of complaints under the 0.6 confidence threshold, coordinator re-route rate per
desk from the queue logs (the real misroute signal, since there are no labels at routing time), per-desk
F1 on a weekly hand-labelled sample of 100 with Other lending and Vehicle loan over-sampled, median length
and templated share, and any complaint the input screen flags.
