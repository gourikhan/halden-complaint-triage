# B2: error analysis and leakage re-split

Router: B1 winner (TF-IDF word 1-2 grams + logistic regression, balanced class weights), stratified 80/20
split, seed 42, 4,000 held-out complaints, 582 misroutes. Full text of the 15 complaints I read:
[`results/b2_misroutes_read.md`](../results/b2_misroutes_read.md). Confusion matrix: `results/cm_b1_balanced_weights.png`.

## The three most-confused desk pairs

| Pair | Misroutes (both directions) | Direction split | Share of all 582 misroutes |
|---|---|---|---|
| Credit reporting <-> Debt collection | 205 | 141 CR sent to DC, 64 DC sent to CR | 35% |
| Credit reporting <-> Cards | 95 | 78 CR sent to Cards, 17 Cards sent to CR | 16% |
| Cards <-> Bank and transfers | 58 | 34 Cards sent to Bank, 24 Bank sent to Cards | 10% |

These three pairs are 61% of every misroute.

## Likely cause per pair (from reading five misroutes each)

**Credit reporting <-> Debt collection.** The label is the product the consumer ticked on the CFPB form, not
what the text is about, and the same story (a debt I do not owe is on my credit report) gets filed under
either product. Two of the five "Debt collection" complaints I read (8018821, 7491596) are disputes with
the credit bureaus about entries on a report; 8018821 names TransUnion and the FCRA and never mentions a
collector. The model was arguably right and the label is the noise. The other direction (7923097, 8184458)
is credit-report complaints written about balances "that are not mine", which is debt-collection vocabulary.

**Credit reporting <-> Cards.** These are credit-report complaints whose disputed entry is a credit card
account. 8639230 disputes late-payment marks and cites the Fair Credit Billing Act, which is card law;
7909685 is about a returned card payment that later showed up on the report. The card words are strong,
specific features for the Cards desk, so they outweigh the generic "credit report" words even when the
customer's ask is to fix the report.

**Cards <-> Bank and transfers.** Halden puts prepaid cards in Cards, but a prepaid card complaint reads like
a bank account complaint: "my card was lost, money was stolen out of my account, they denied my dispute"
(8041453, 8440158, both prepaid). Three of the five Cards misroutes are prepaid cards. The reverse case
(7576105) is a debit card fraud claim on a checking account that the model sent to Cards because of
"card" and "charge". The desk boundary is drawn by product, the text is written about the transaction.

What this means for Halden: two of the three pairs are partly label noise from the CFPB form, so some
"misroutes" are really two desks that both could handle the complaint. A routing rule that says what the
customer wants fixed decides the desk would help both routers (I added exactly this to prompt v2 in the gate).

## Grouped re-split (first 60 characters kept on one side)

`StratifiedGroupKFold` (5 folds, one fold as test, seed 42) so complaints with the same opening never sit on
both sides, and the desk mix stays the same as the stratified split. Runs `b2_grouped_baseline` and
`b2_grouped_balanced` in MLflow.

| Model | Split | Accuracy | Macro-F1 |
|---|---|---|---|
| No class weights | stratified | 0.870 | 0.738 |
| No class weights | grouped | 0.869 | 0.739 |
| Balanced (winner) | stratified | 0.855 | 0.761 |
| Balanced (winner) | grouped | 0.853 | 0.760 |

The scores barely move. In the stratified split 940 of the 4,000 test complaints have an opening that also
appears in training, so I expected a bigger drop. `src/b2b_template_effect.py` explains why it did not:

* 5,174 complaints (25.9%) share their first 60 characters with another complaint, and 93.6% of them are
  Credit reporting. They are copy-paste dispute letters ("In accordance with the Fair Credit Reporting act...").
* The winner gets 95.7% of templated test complaints right when the template was seen in training, and still
  94.4% when it was not (grouped split). The template vocabulary itself (FCRA, 15 USC 1681) is the signal, not
  the memorised opening.
* On organic, non-templated complaints the winner is at 82.1% in both splits.

What it tells me about the first split: the leakage is real but small for this model (about 1 point on
templated rows, under 0.2 points overall). The bigger problem is that the headline 85.5% is an average of
two populations: a quarter of traffic that is easy templated credit-report text at about 95%, and organic
complaints at 82%. If Halden's real traffic has fewer templates, accuracy falls toward 82% without anything
being wrong with the model. The drift window shows this is not hypothetical: the templated share halves
there (25.9% to 12.1%), see the model card.
