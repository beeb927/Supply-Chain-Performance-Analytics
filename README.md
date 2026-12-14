# Supply Chain Performance Analytics

Which Brazilian customer states account for the most late deliveries, and which
have high late-delivery rates given their order volume?


## Decision brief

See the [one-page decision brief](DECISION_BRIEF.md) for state investigation
priorities and the checks to run before changing delivery operations.

## Predict late deliveries

The [late-delivery risk evaluation](LATE_DELIVERY_RISK.md) compares a customer-state baseline and a gradient-boosted model using only checkout features. It fits on earlier orders, scores 18,885 later orders, and reports precision and recall at a capacity of 10 reviews per day. The evaluation includes setup instructions and the published metrics.

## Dashboard

![Delivery performance by state](delivery-overview.png)

![Late orders by product category](category-analysis.png)



## Run the analysis

1. Download the original [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
   as a ZIP from Kaggle. Keep it zipped.
2. In Windows Command Prompt, open this folder and run:

   ```bat
   py build.py "C:\path\to\brazilian-ecommerce.zip"
   ```

   On macOS or Linux, use `python3 build.py /path/to/brazilian-ecommerce.zip`.
   Python 3.10+ is sufficient. The loader uses Python's built-in SQLite and
   CSV libraries. You can choose a different CSV destination with `--output`.

The pipeline imports five source tables, enforces nonempty unique keys, runs
`analysis.sql`, reconciles the order counts and category coverage, and writes
five CSVs to `output/`.

| Output | Grain and purpose |
| --- | --- |
| `order_fact.csv` | One row per eligible delivered order. Use for headline KPIs and state analysis. |
| `category_fact.csv` | One row per order and product category. Use for category analysis. |
| `regional_summary.csv` | One row per state with the late rate and contribution to the overall late-order count. |
| `category_summary.csv` | One row per category, with distinct orders within that category. |
| `data_quality.csv` | Reconciliation counts, missing fields, and category overlap checks. |

## Metric definitions

- **Eligible deliveries** are orders marked delivered with parseable actual and
  estimated delivery dates. The rate describes the eligible deliveries and
  excludes pending or cancelled orders.
- **Late delivery** means the actual delivery calendar date is after the
  estimated date. Arrival at any time on the estimated date counts as on time.
- **Late rate** is late orders divided by eligible delivered orders. **Share of
  late orders** is a state's late orders divided by all late orders.
- **Delivery days** counts calendar days from purchase to delivery. Missing
  purchase dates or delivery dates preceding purchase leave this value blank.
- **Category metrics** give an order credit once per associated category.
  An order can appear in several categories. Use distinct order counts for
  category totals, and use the order fact for headline totals.

## Initial findings

- The source contains **99,441 orders**. After excluding 2,963 orders with a
  status other than delivered and eight delivered orders without usable dates,
  **96,470** qualify. **6,534** were late, a **6.77%** late-delivery rate.
- **São Paulo (SP)** had the most late orders at **1,820**, or **27.85%** of all
  late orders. Its own late rate was **4.49%**.
- **Rio de Janeiro (RJ)** had **1,495** late orders and a **12.11%** late rate.
  It is a candidate for operational review because it combines substantial
  volume and a rate above the overall 6.77%.
- **Maranhão (MA)** had the highest rate among states with at least 500 eligible
  deliveries, **17.43%** across 717 orders. Treat the 500-order cutoff as a
  simple volume screen. These descriptive results do not identify the causes
  of delays.

## Power BI

See [Power BI setup](POWER_BI.md) for the data types, measures, and report
layout. The CSV pipeline is executable separately from Power BI Desktop.

Source data is attributed to Olist. The archive and generated row-level exports
are excluded from this project package. Download source data from Kaggle and
review its terms before redistributing it.
