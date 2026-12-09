| Run | Change vs baseline | Accuracy | Macro-F1 | Misroutes / 1,000 | F1 Other lending | F1 Vehicle loan |
|---|---|---|---|---|---|---|
| c2_baseline | baseline | 0.870 | 0.738 | 130 | 0.351 | 0.577 |
| b1_balanced_weights | {"class_weight": "balanced"} | 0.855 | 0.761 | 146 | 0.485 | 0.667 |
| b1_unigrams_only | {"ngram_max": 1} | 0.866 | 0.743 | 134 | 0.350 | 0.623 |
| b1_C_0.5_stronger_reg | {"C": 0.5} | 0.838 | 0.607 | 162 | 0.000 | 0.233 |
| b1_C_20_weaker_reg | {"C": 20.0} | 0.873 | 0.755 | 127 | 0.425 | 0.627 |
| b1_min_df_5 | {"min_df": 5} | 0.870 | 0.742 | 130 | 0.385 | 0.571 |

Winner by macro-F1: **b1_balanced_weights**
