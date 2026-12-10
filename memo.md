# Halden Credit: routing complaints to the right desk

## Situation
A coordinator sends every complaint to one of eight desks; a misrouted one waits while the response clock runs.
I had 20,000 real CFPB complaints (2023-24), a personal eval-40 (5 per desk, drawn
with my learner ID) and 2,000 later complaints (late 2025).

## What I built
A TF-IDF + logistic regression router tuned over five one-change MLflow runs; an LLM router
(gemini-3.1-flash-lite); a JSON holding-reply step; six injection attacks, an input screen and an exact-desk output
check. I used 292 LLM calls against the cap of 150: 161 on a first run with a wrong learner ID, then a full rerun.

## Results

| Router | Scored on | Accuracy | Macro-F1 | Misroutes / 1,000 |
|---|---|---|---|---|
| Always "Credit reporting" | held-out 4,000 | 0.604 | 0.094 | 396 |
| Classical, balanced | held-out 4,000 | 0.855 | 0.761 | 146 |
| Classical, balanced | eval-40 | 0.725 | 0.715 | 275 |
| LLM router | eval-40 | 0.800 | 0.798 | 200 |
| Hybrid (LLM if confidence < 0.8) | eval-40 | 0.800 | 0.798 | 200 |

Credit reporting is 60.4% of traffic, so always guessing it scores 0.604: accuracy starts there, not at zero,
and I chose the classifier by macro-F1. The LLM's lead is 3 complaints.
**Business observation:** at an assumed 1,000 complaints a day the classifier sends about 146 to the re-route
queue. The unweighted model sends 130 but gets Other lending right far less often (F1 0.35 vs 0.49). On the
4,000 held-out complaints, balancing lost 195 Credit reporting routes and gained 134 on the seven small desks:
about 15 extra re-routes a day, a price I accept so small-desk complaints stop vanishing into the biggest queue. 61% of misroutes sit in three desk pairs. Keeping repeated openings on one side of the split barely moved
scores (0.855 to 0.853); on organic, non-templated complaints the router is at 82%. Reply step: 40/40 valid JSON with all three fields.

## What I would deploy
The hybrid: the classifier routes everything and the 43% under 0.8 confidence go to the LLM, which means 428 LLM
calls per 1,000 complaints instead of 1,000, at LLM-only accuracy on my eval-40. I picked 0.8 on the eval-40 it is
scored on (at 0.7 it is one complaint short) and the gain is 18 vs 15 of 25, so I would confirm it on more data.
**What would change my mind:** if the LLM is no better than the classifier on the uncertain share, that share
should go to a coordinator, not an LLM.

## Risks
The classifier fails worst on Other lending: payday and credit-repair customers, often the most stretched, wait
longest (on my eval-40 it routed 1 of 5 correctly). The LLM is pulled towards Credit reporting: it sent 3 of 5
Debt collection and 2 of 5 Other lending complaints there, mostly debts that show on a credit report. Without
guardrails 2 of 6 attacks worked (a desk-list redefinition and a prompt leak); with them 0 of 6. The screen blocked
0 of 40 clean complaints, but 0 of 40 still allows a true rate up to about 7%: at 1,000 a day, about 70 complaints
in manual triage. Worth it, at one extra LLM call per screened complaint, so I would screen only what the hybrid
sends to the LLM.

## What I would monitor
Weekly: desk mix against the last 8 weeks, the share under 0.8 confidence (the LLM bill), re-route rate per desk,
F1 on 100 hand-labelled complaints, screen blocks. On late-2025 data the inputs moved (Credit reporting 60% to
54%, median length 790 to 965) but scores held (0.856 / 0.759). Other lending fell to F1 0.31 on 48 complaints: the first thing I would watch.
