# Bonus: hybrid router (classical first, LLM only when the classical model is unsure)

**Question for Halden.** An LLM-only router needs one request per complaint. At an assumed 1,000 complaints a
day that is far above any free daily limit and a real per-call cost on a paid tier. Can Halden get the
LLM's benefit on the hard cases while paying for only a fraction of the calls?

**Method.** The classical winner gives a probability for its chosen desk. Below a threshold, the complaint
goes to the LLM instead. No new calls: the LLM answers come from the C3 run on the eval-40, and the
held-out split (4,000 complaints) tells me how much traffic falls below each threshold.

**What the classical side already shows** (held-out, `results/bonus_confidence_profile.json`):

| Threshold | Share of traffic sent to LLM | LLM calls per 1,000 complaints | Classical accuracy when sure | Classical accuracy when unsure |
|---|---|---|---|---|
| 0.5 | 14.1% | 140 | 0.906 | 0.539 |
| 0.6 | 22.0% | 220 | 0.927 | 0.597 |
| 0.7 | 31.2% | 312 | 0.949 | 0.647 |
| 0.8 | 42.9% | 428 | 0.965 | 0.708 |

The classical model's confidence is informative: above 0.6 it is right 93% of the time, below 0.6 only 60%.
So all the room for improvement sits in about a fifth of traffic. At threshold 0.6 the LLM is called 220
times per 1,000 complaints instead of 1,000, a 78% cut in calls.

**LLM side** (eval-40, `results/bonus_hybrid.md`, filled by `run_llm.sh`):


| label               |   llm_calls_on_eval40 |   accuracy |   macro_f1 |   llm_acc_on_its_share |   classical_acc_on_same_share |   heldout_llm_calls_per_1000 |   heldout_classical_acc_when_unsure |
|:--------------------|----------------------:|-----------:|-----------:|-----------------------:|------------------------------:|-----------------------------:|------------------------------------:|
| classical only      |                     0 |      0.725 |     0.7151 |                nan     |                       nan     |                          nan |                            nan      |
| LLM when conf < 0.5 |                    10 |      0.775 |     0.7589 |                  0.6   |                         0.4   |                          140 |                              0.5391 |
| LLM when conf < 0.6 |                    12 |      0.75  |     0.7339 |                  0.583 |                         0.5   |                          220 |                              0.5973 |
| LLM when conf < 0.7 |                    21 |      0.775 |     0.7589 |                  0.667 |                         0.571 |                          312 |                              0.6469 |
| LLM when conf < 0.8 |                    25 |      0.8   |     0.7982 |                  0.72  |                         0.6   |                          428 |                              0.7077 |
| LLM when conf < 0.9 |                    29 |      0.825 |     0.817  |                  0.759 |                         0.621 |                          606 |                              0.7761 |
| LLM only            |                    40 |      0.8   |     0.7982 |                  0.8   |                         0.725 |                          nan |                            nan      |


**Finding.** Sending only complaints under 0.8 confidence to the LLM matches LLM-only routing on my eval-40
(0.800 accuracy, against 0.800 for LLM-only and 0.725 for the classifier alone). The held-out profile says that
threshold sends 428 of every 1,000 complaints to the LLM, 57% fewer calls than LLM-only. At 0.7 (312 calls per
1,000) the hybrid is one complaint short (0.775). On the 25 complaints the LLM saw at 0.8 it got 18 right where
the classifier got 15. For Halden this means an LLM router is affordable under a daily request limit only if it
reads the uncertain share, and on these numbers that share holds all of its gain.

Caveat: I picked the threshold on the same eval-40 it is scored on, and the gain rests on 3 complaints out of 25,
so this is a reason to run a test on a few hundred low-confidence complaints before committing, not proof. The
call saving does not depend on the eval-40: it comes from the 4,000 held-out complaints.
