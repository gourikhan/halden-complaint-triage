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
| classical only      |                     0 |      0.775 |     0.7729 |                nan     |                       nan     |                          nan |                            nan      |
| LLM when conf < 0.5 |                    10 |      0.8   |     0.7989 |                  0.6   |                         0.5   |                          140 |                              0.5391 |
| LLM when conf < 0.6 |                    16 |      0.8   |     0.7958 |                  0.688 |                         0.625 |                          220 |                              0.5973 |
| LLM when conf < 0.7 |                    22 |      0.825 |     0.8221 |                  0.727 |                         0.636 |                          312 |                              0.6469 |
| LLM when conf < 0.8 |                    24 |      0.825 |     0.8221 |                  0.75  |                         0.667 |                          428 |                              0.7077 |
| LLM when conf < 0.9 |                    29 |      0.825 |     0.8221 |                  0.759 |                         0.69  |                          606 |                              0.7761 |
| LLM only            |                    40 |      0.825 |     0.8221 |                  0.825 |                         0.775 |                          nan |                            nan      |


**Finding.** Sending only complaints under 0.7 confidence to the LLM matches LLM-only routing on my eval-40 (0.825 accuracy against 0.825 for LLM-only and 0.775 for the classifier alone). The held-out profile says that threshold sends 312 of every 1,000 complaints to the LLM, 69% fewer calls than LLM-only. On the 22 complaints the LLM saw it got 16 right where the classifier got 14. That changes Halden's decision: an LLM router is only affordable under a daily request limit if it reads only the uncertain 31%, and on these numbers that is where all its gain sits.

Caveat: the whole gain rests on 2 complaints out of 22 (16 right vs 14), so this is a reason to run a
paid test on a few hundred low-confidence complaints before committing, not proof. The call saving does not
depend on the eval-40: it comes from the 4,000 held-out complaints.
