| Router | Scored on | Accuracy | Macro-F1 | Misroutes per 1,000 | Misroutes per 1,000 at Halden's desk mix (est.) |
|---|---|---|---|---|---|
| Always 'Credit reporting' (baseline) | held-out 4,000 | 0.604 | 0.094 | 396 | n/a |
| Classical TF-IDF+LR, no weights (C2) | held-out 4,000 | 0.870 | 0.738 | 130 | n/a |
| Classical TF-IDF+LR, balanced (B1 winner) | held-out 4,000 | 0.855 | 0.761 | 146 | n/a |
| Classical, no weights (C2) | eval-40 | 0.675 | 0.616 | 325 | 111 |
| Classical, balanced (B1 winner) | eval-40 | 0.725 | 0.715 | 275 | 339 |
| LLM router v1 (gemini-3.1-flash-lite) | eval-40 | 0.800 | 0.798 | 200 | 112 |

LLM unparseable answers on eval-40: 0 (scored as wrong). Answers that were not exactly a desk name: 0. Dry run: False.
Baseline macro-F1: predicting one desk gives F1 on that desk only, averaged over 8 desks.
