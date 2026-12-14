import unittest

import pandas as pd

from predict_late_delivery import baseline_scores, evaluate, split_orders


class LateDeliveryEvaluationTests(unittest.TestCase):
    def test_split_waits_for_training_outcomes_and_keeps_unknown_holdout_labels(self):
        frame = pd.DataFrame({
            "order_id": ["early", "early-late", "matures-late", "gap", "on-time",
                         "late", "unknown", "no-basket", "after"],
            "purchase_time": pd.to_datetime([
                "2018-04-15", "2018-04-30", "2018-04-30", "2018-05-01",
                "2018-06-01", "2018-08-31", "2018-08-31", "2018-08-31", "2018-09-01",
            ]),
            "delivered_time": pd.to_datetime([
                "2018-04-17", "2018-05-30", "2018-06-01", "2018-05-04", "2018-06-03",
                "2018-09-04", None, None, "2018-09-04",
            ]),
            "item_count": [1, 1, 1, 1, 1, 1, 1, None, 1],
            "late": pd.array([False, True, True, False, False, True, None, None, False], dtype="boolean"),
        })
        train, test, excluded = split_orders(frame)
        self.assertEqual(train["order_id"].tolist(), ["early", "early-late"])
        self.assertEqual(test["order_id"].tolist(), ["on-time", "late", "unknown"])
        self.assertEqual(excluded, 1)

    def test_daily_cap_breaks_ties_by_purchase_time_and_counts_unknown_reviews(self):
        purchases = pd.to_datetime([
            "2018-06-01 10:00", "2018-06-01 09:00", "2018-06-02 09:00", "2018-06-02 10:00",
        ])
        test = pd.DataFrame({
            "purchase_time": purchases,
            "purchase_day": purchases.normalize(),
            "order_id": ["b", "a", "c", "d"],
            "late": pd.array([False, True, None, True], dtype="boolean"),
        })
        metrics = evaluate(test, [0.7, 0.7, 0.9, 0.8], 1)
        self.assertEqual(metrics["flagged"], 2)
        self.assertEqual(metrics["flagged_with_unknown_outcome"], 1)
        self.assertEqual(metrics["late_orders_flagged"], 1)
        self.assertEqual(metrics["precision_lower_bound"], 0.5)
        self.assertEqual(metrics["precision_known_outcomes"], 1.0)
        self.assertEqual(metrics["recall_observed_late_orders"], 0.5)

    def test_state_baseline_shrinks_small_states_and_handles_unseen_states(self):
        train = pd.DataFrame({"customer_state": ["SP", "SP", "RJ"], "late": [0, 0, 1]})
        test = pd.DataFrame({"customer_state": ["SP", "RJ", "AM"]})
        sp, rj, unseen = baseline_scores(train, test)
        self.assertLess(sp, unseen)
        self.assertGreater(rj, unseen)
        self.assertAlmostEqual(unseen, 1 / 3)


if __name__ == "__main__":
    unittest.main()
