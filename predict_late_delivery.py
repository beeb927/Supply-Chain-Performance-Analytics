"""Evaluate order-time late-delivery rankings on a chronological Olist holdout."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from threadpoolctl import threadpool_limits

FITTING_END = pd.Timestamp("2018-05-01")
TEST_START = pd.Timestamp("2018-06-01")
TEST_END = pd.Timestamp("2018-09-01")
FEATURES = [
    "customer_state", "purchase_weekday", "purchase_hour",
    "item_count", "seller_count", "basket_price", "basket_freight",
]
BASELINE_PRIOR_ORDERS = 50


def read_csv(archive, table, columns):
    filename = f"olist_{table}_dataset.csv"
    matches = [p for p in archive.namelist() if PurePosixPath(p).name == filename]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {filename} in the ZIP.")
    with archive.open(matches[0]) as stream:
        return pd.read_csv(stream, usecols=columns)


def load_orders(archive_path):
    with ZipFile(archive_path) as archive:
        orders = read_csv(archive, "orders", [
            "order_id", "customer_id", "order_status", "order_purchase_timestamp",
            "order_delivered_customer_date", "order_estimated_delivery_date",
        ])
        customers = read_csv(archive, "customers", ["customer_id", "customer_state"])
        items = read_csv(archive, "order_items", [
            "order_id", "order_item_id", "seller_id", "price", "freight_value",
        ])
    if (orders["order_id"].isna().any() or orders["order_id"].duplicated().any()
            or items.duplicated(["order_id", "order_item_id"]).any()):
        raise ValueError("Order and order-line keys must be unique, and orders need IDs.")

    basket = items.groupby("order_id").agg(
        item_count=("order_item_id", "size"),
        seller_count=("seller_id", "nunique"),
        basket_price=("price", lambda values: values.sum(min_count=1)),
        basket_freight=("freight_value", lambda values: values.sum(min_count=1)),
    )
    frame = orders.merge(customers, how="left", on="customer_id", validate="many_to_one")
    frame = frame.join(basket, on="order_id", validate="one_to_one")
    frame["customer_state"] = frame["customer_state"].fillna("Unknown")
    frame["purchase_time"] = pd.to_datetime(
        frame["order_purchase_timestamp"], format="%Y-%m-%d %H:%M:%S", errors="coerce",
    )
    frame["purchase_day"] = frame["purchase_time"].dt.normalize()
    frame["purchase_weekday"] = frame["purchase_time"].dt.dayofweek
    frame["purchase_hour"] = frame["purchase_time"].dt.hour
    frame["delivered_time"] = pd.to_datetime(
        frame["order_delivered_customer_date"], format="%Y-%m-%d %H:%M:%S", errors="coerce",
    )
    promised_day = pd.to_datetime(
        frame["order_estimated_delivery_date"], format="%Y-%m-%d %H:%M:%S", errors="coerce",
    ).dt.normalize()
    observed = (
        frame["order_status"].eq("delivered")
        & frame["delivered_time"].ge(frame["purchase_time"])
        & promised_day.ge(frame["purchase_day"])
    )
    frame["late"] = (
        frame["delivered_time"].dt.normalize().gt(promised_day)
        .astype("boolean").where(observed)
    )
    return frame


def split_orders(frame):
    scorable = frame["item_count"].notna()
    earlier = frame["purchase_time"].lt(FITTING_END)
    holdout = frame["purchase_time"].between(TEST_START, TEST_END, inclusive="left")
    train = frame.loc[
        scorable & earlier & frame["late"].notna() & frame["delivered_time"].lt(TEST_START)
    ].copy()
    test = frame.loc[scorable & holdout].copy()
    if train["late"].nunique() != 2 or test["late"].nunique() != 2:
        raise ValueError("The train and holdout windows each need both known outcome classes.")
    return train, test, int((holdout & ~scorable).sum())


def baseline_scores(train, test):
    # Shrink small-state estimates toward the overall training rate.
    rate = train["late"].mean()
    states = train.groupby("customer_state")["late"].agg(["sum", "count"])
    state_rates = (states["sum"] + rate * BASELINE_PRIOR_ORDERS) / (
        states["count"] + BASELINE_PRIOR_ORDERS
    )
    return test["customer_state"].map(state_rates).fillna(rate).astype(float).to_numpy()


def model_scores(train, test):
    preprocess = ColumnTransformer(
        [("state", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["customer_state"])],
        remainder="passthrough",
    )
    model = make_pipeline(preprocess, HistGradientBoostingClassifier(
        max_iter=200, learning_rate=0.08, max_leaf_nodes=15, min_samples_leaf=100,
        l2_regularization=1.0, early_stopping=False, random_state=42,
    ))
    with threadpool_limits(limits=2):
        model.fit(train[FEATURES], train["late"].astype(int))
        return model.predict_proba(test[FEATURES])[:, 1]


def evaluate(test, scores, daily_budget):
    scored = test.assign(score=scores)
    ranked = scored.sort_values(
        ["purchase_day", "score", "purchase_time", "order_id"],
        ascending=[True, False, True, True],
    )
    flagged = ranked.groupby("purchase_day", sort=False).head(daily_budget)
    known = scored["late"].notna()
    late = int(scored["late"].sum())
    hit = int(flagged["late"].sum())
    unknown = int(flagged["late"].isna().sum())
    return {
        "flagged": len(flagged),
        "flagged_with_unknown_outcome": unknown,
        "late_orders_flagged": hit,
        "precision_lower_bound": hit / len(flagged),
        "precision_known_outcomes": hit / (len(flagged) - unknown) if len(flagged) > unknown else None,
        "recall_observed_late_orders": hit / late,
        "average_precision_known_outcomes": average_precision_score(
            scored.loc[known, "late"].astype(int), scored.loc[known, "score"],
        ),
    }


def outcome_counts(frame):
    known = int(frame["late"].count())
    late = int(frame["late"].sum())
    return {"orders": len(frame), "labeled": known, "late": late, "late_rate": late / known}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--daily-budget", type=int, default=10, help="Maximum orders to review per day")
    parser.add_argument("--output", type=Path, default=Path("output/late_delivery_metrics.json"))
    args = parser.parse_args()
    if args.daily_budget < 1:
        parser.error("--daily-budget must be positive")
    frame = load_orders(args.archive)
    train, test, missing_baskets = split_orders(frame)
    with args.archive.open("rb") as archive:
        archive_sha256 = hashlib.file_digest(archive, "sha256").hexdigest()
    metrics = {
        "archive_sha256": archive_sha256,
        "source_orders": len(frame),
        "train_purchases_before": FITTING_END.date().isoformat(),
        "train_outcomes_available_before": TEST_START.date().isoformat(),
        "test_start_inclusive": TEST_START.date().isoformat(),
        "test_end_exclusive": TEST_END.date().isoformat(),
        "reviews_per_day_max": args.daily_budget,
        "test_days": int(test["purchase_day"].nunique()),
        "test_orders_without_basket_excluded": missing_baskets,
        "train": outcome_counts(train),
        "test": outcome_counts(test),
        "state_rate_baseline": evaluate(test, baseline_scores(train, test), args.daily_budget),
        "gradient_boosting": evaluate(test, model_scores(train, test), args.daily_budget),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = json.dumps(metrics, indent=2) + "\n"
    args.output.write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
