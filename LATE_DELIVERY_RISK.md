# Late-delivery risk at checkout

Can purchase-time information help an operations team choose which orders to review for late-delivery risk? This backtest uses the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). The model scores each order from checkout fields. At day end, the review queue takes up to **10 orders per day** with the highest scores. Ten is an assumed staffing capacity for this experiment.

## Data and validation

| Step | Time window | Orders |
| --- | --- | ---: |
| Train on known outcomes | Purchased before May 1, 2018 and delivered before June 1, 2018 | 71,023 |
| Test in chronological order | Purchased June 1 through August 31, 2018 | 18,885 scored |
| Evaluate observed test outcomes | Scored orders marked delivered with usable actual and estimated dates | 18,603 labeled, of which 672 were late (3.61%) |

The purchase cutoff leaves May out of training to give earlier orders time to mature. Any training order delivered on or after June 1 is also excluded. Test orders with a recorded basket remain in the queue even when their eventual outcome is unknown. There were 282 such orders and another 86 test-window orders without recorded baskets, which were outside the scoring scope. The queue uses 90 days with scorable orders.

Late means the actual delivery calendar date is after the estimated calendar date. The model uses customer state, purchase weekday and hour, item count, seller count, and checkout basket price and freight totals. Status and actual and estimated delivery dates determine the label only. Approval and carrier timestamps, shipping deadlines, reviews, and raw IDs are excluded from model inputs. IDs support joins and deterministic tie-breaking after purchase time. The basket comes from the published order-item snapshot. Using those values at checkout assumes they match the basket as placed, since the dataset has no revision history.

The baseline ranks orders by the training late-delivery rate for their state, smoothed toward the overall training rate with 50 prior orders. An unseen state receives the overall rate. The model is a histogram gradient-boosted classifier with preprocessing fit on training orders. Its scores rank the queue. The day's tenth score sets the practical cutoff when there are at least 10 orders, with ties resolved by earlier purchase time and then order ID. Both approaches use identical review capacity and no holdout labels to set the cutoff.

## Held-out results at 10 reviews per day

| Approach | Reviewed | Confirmed late | Reviewed with unknown outcome | Precision, lower bound | Recall among observed late orders | Average precision on known outcomes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| State late-rate baseline | 900 | 31 | 18 | 3.44% | 4.61% | 3.81% |
| Gradient boosting | 900 | 34 | 14 | 3.78% | 5.06% | 3.39% |

Precision here divides confirmed late orders by every review slot used. Unknowns still consume capacity, so this is a lower bound on the confirmed hit rate if their outcomes were resolved. On reviewed orders with known outcomes, precision was **3.51%** for the baseline and **3.84%** for gradient boosting. Recall divides confirmed late orders reviewed by the 672 observed late orders. It does not estimate recall on unknown outcomes. Average precision summarizes ranking quality over all thresholds on the known-outcome subset.

The model surfaced **three more confirmed late orders** at the same budget, while the baseline ranked orders better overall by average precision. The base late rate also fell from **7.51% in training** to **3.61% in the holdout**. These results support keeping the state baseline for comparison in a future shadow test before changing the review queue. A shadow test should track fully resolved outcomes, state and month mix, and whether reviewers can act on a flag in time.

## Reproduce

Download the original Olist ZIP from Kaggle and run from the repository root with Python 3.12. The input ZIP and order-level scores are omitted from the repository.

```powershell
python -m pip install -r requirements-risk.txt
python predict_late_delivery.py "C:\path\to\brazilian-ecommerce.zip" --daily-budget 10
python -m unittest discover -s tests -v
```

The script writes `output/late_delivery_metrics.json`. See the [committed results](late_delivery_metrics.json) for unrounded scores and the input archive checksum. The Power BI refresh continues to use the original SQL pipeline.
