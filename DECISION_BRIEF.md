# Late deliveries decision brief

**Decision:** Start with Rio de Janeiro (RJ), then review São Paulo (SP) for
volume-driven opportunities. Check Bahia (BA) next and run a focused review in
Maranhão (MA). Use this analysis to prioritize investigation before changing
carrier assignments or delivery promises.

**Baseline:** 6,534 of 96,470 eligible delivered Olist orders arrived after their
estimated delivery date (**6.77%**). Rates use delivered orders with usable actual
and estimated dates. Pending and cancelled orders are outside this measure.

| Priority | Customer state | Eligible deliveries | Late orders | Late rate | Why investigate |
| --- | --- | ---: | ---: | ---: | --- |
| 1 | Rio de Janeiro (RJ) | 12,350 | 1,495 | 12.11% | Second-most late orders and about 1.8 times the overall rate. |
| 2 | São Paulo (SP) | 40,494 | 1,820 | 4.49% | Highest late-order count and 27.85% of all late orders, with a rate below the overall benchmark. |
| 3 | Bahia (BA) | 3,256 | 396 | 12.16% | Similar late rate to RJ with enough affected orders to justify a follow-up. |
| Focused review | Maranhão (MA) | 717 | 125 | 17.43% | Highest rate among states with at least 500 eligible deliveries. |

**Why volume matters:** Counts show how many orders were affected. Rates show
how often orders were late within each state. Alagoas (AL) had a **21.41%** rate
with **85 late orders out of 397**, compared with **1,495 late orders** in RJ.
The 500-order screen helps put smaller denominators in context. It does not
establish statistical significance.

## Checks before changing operations

1. **Check persistence and severity.** Break down counts and rates by purchase
   month. Compare days past the estimate to see whether delays are concentrated
   in one period or persist across months.
2. **Locate the delay.** Check purchase-to-approval, approval-to-carrier, and
   carrier-to-customer times. Flag missing or out-of-order timestamps before
   comparing stages.
3. **Compare similar orders.** Compare seller origin, customer destination,
   product category, and promised lead time. Keep the headline totals at one row
   per order to avoid double-counting multi-item orders. Request carrier or
   service-level data before attributing delays to a carrier.

**Decision gate:** If a comparable segment in RJ shows a persistent delay at one
stage, pilot a change at that stage. Track late rate, late-order count, and actual
delivery time against a comparable group. Track promised lead time too so a
longer promise does not look like faster delivery.

Source: [Olist dataset and project methodology](README.md#metric-definitions).
Figures are available in the [state dashboard](delivery-overview.png) and can
be reproduced from `output/regional_summary.csv`.
