# Blinkit Quick-Commerce Delivery Bottleneck Diagnosis

## Setup and reproduction

This project analyses synthetic (not real Blinkit) order data for Mumbai and Bengaluru.

- Python: 3.14.6 (requirement: 3.9+)
- MySQL Community Server: 8.0+; MySQL Workbench
- Run order: `py generate_data.py` → `schema.sql` → `load_data.sql` → validation queries → `py analysis.py` → `queries.sql`.

| Table | Rows |
|---|---:|
| clusters | 8 |
| dark_stores | 17 |
| categories | 6 |
| orders | 4,947 |

| Validation | Result |
|---|---:|
| SUM(delivery_minutes) | 45,822 |
| SUM(order_value_inr) | 1,826,582 |
| Orders with missing store/category | 0 / 0 |
| Invalid pick/ride/delivery minutes | 0 |
| Store with no orders | Store 17 — Thane East Pilot DS-17 |

Transaction test: store 1 picker count was 4, temporarily changed to 5 inside a transaction, then returned to 4 after `ROLLBACK`.

## Part A

### A1–A3 — Schema, load and totals

Four tables were created: `clusters`, `dark_stores`, `categories`, and `orders`. Primary keys use `AUTO_INCREMENT`. Foreign keys use `ON UPDATE CASCADE ON DELETE SET NULL`.

| Check | Result |
|---|---:|
| clusters | 8 |
| dark_stores | 17 |
| categories | 6 |
| orders | 4,947 |
| Total delivery minutes | 45,822 |
| Total order value (INR) | 1,826,582 |

### A4 — Integrity

Missing store references = 0; missing category references = 0; invalid time values = 0. Store 17 (Thane East Pilot DS-17) has zero orders.

`COUNT(orders.order_id)` is the correct count after a `LEFT JOIN` because it counts only matching orders. `COUNT(*)` counts the preserved store row even when no order matches, so the zero-order store can appear as 1 rather than 0.

### A5 — Transaction

The picker count for store 1 changed from 4 to 5 inside the transaction and returned to 4 after rollback.

## Part B output

Overall: **4,947 orders; 76.7% compliance; 9.26-minute mean delivery time**. Day-part mismatch count = 0; compliance-flag mismatch count = 0. There are 23 qualifying cluster/day-part cells.

### Cluster statistics

| Cluster | Orders | Compliance % | Mean delivery | Population SD | Mode |
|---|---:|---:|---:|---:|---:|
| Andheri-Bandra West | 752 | 52.5 | 10.63 | 2.62 | 10 |
| Electronic City-Bannerghatta | 439 | 80.0 | 9.21 | 1.59 | 9 |
| Indiranagar-CBD | 686 | 89.9 | 8.46 | 1.64 | 9 |
| Koramangala-HSR | 773 | 78.3 | 9.13 | 2.01 | 8 |
| Navi Mumbai | 589 | 82.9 | 9.01 | 1.60 | 9 |
| South Mumbai | 615 | 92.0 | 8.27 | 1.62 | 8 |
| Thane-Mulund | 447 | 75.2 | 9.32 | 1.90 | 9 |
| Whitefield-Marathahalli | 646 | 67.2 | 9.85 | 2.08 | 9 |

### Category statistics

| Category | Orders | Compliance % | Mean delivery |
|---|---:|---:|---:|
| Dairy and Eggs | 923 | 77.4 | 9.24 |
| Fresh Produce | 1,158 | 73.1 | 9.41 |
| Home and Cleaning | 552 | 77.0 | 9.36 |
| Personal Care | 523 | 80.7 | 9.10 |
| Snacks and Beverages | 1,012 | 78.3 | 9.11 |
| Staples and Grains | 779 | 76.0 | 9.31 |

### Day-part statistics

| Day part | Orders | Compliance % | Mean delivery |
|---|---:|---:|---:|
| Afternoon | 1,338 | 80.3 | 9.08 |
| Evening | 1,961 | 73.9 | 9.43 |
| Late night | 567 | 77.2 | 9.17 |
| Morning | 1,081 | 76.8 | 9.24 |

### Bottlenecks and stage diagnosis

| Rank | Cluster | Day part | Orders | Compliance % | Mean delivery | SD | Mode | Late orders |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Andheri-Bandra West | Evening | 294 | 9.2 | 13.04 | 1.83 | 13 | 267 |
| 2 | Whitefield-Marathahalli | Morning | 151 | 23.8 | 11.90 | 2.22 | 12 | 115 |
| 3 | Koramangala-HSR | Afternoon | 214 | 59.8 | 9.99 | 2.58 | 8 | 86 |

Lowest non-qualifying cell: Thane-Mulund Late night, 49 orders and 10.2% compliance (excluded by the 100-order rule).

| Cell | Mean pick | Mean ride | Pick excess | Ride excess | Slow stage | Category-driven |
|---|---:|---:|---:|---:|---|---|
| Andheri-Bandra West — Evening | 7.59 | 5.45 | +3.73 | +0.05 | Picking | No |
| Whitefield-Marathahalli — Morning | 3.58 | 8.32 | -0.28 | +2.92 | Riding | No |
| Koramangala-HSR — Afternoon | 4.83 | 5.16 | +0.97 | -0.25 | Picking | Yes |

In Koramangala-HSR Afternoon, Fresh Produce had 71 orders, 8.5% compliance and a 51.3-point gap from the cell. Its mean pick time was 7.52 minutes versus 3.49 minutes for other orders in that cell.

### Weekly decline

| City | Weeks 1–2 orders | Compliance % | Weeks 7–8 orders | Compliance % | Fall |
|---|---:|---:|---:|---:|---:|
| Mumbai | 574 | 80.8 | 639 | 66.7 | 14.1 points |
| Bengaluru | 562 | 84.9 | 698 | 72.6 | 12.3 points |
| Mumbai outside bottlenecks | 512 | 87.7 | 547 | 77.5 | 10.2 points |
| Bengaluru outside bottlenecks | 475 | 89.1 | 590 | 78.0 | 11.1 points |

**Before submission:** paste the full unedited output of `py analysis.py` here, including the hour table and all 32 cells, and add the Python/SQL reconciliation table.

## Part C

### C1 — By city

| City | Orders | Compliance % |
|---|---:|---:|
| Bengaluru | 2,544 | 78.9 |
| Mumbai | 2,403 | 74.3 |

Add `avg_delivery_minutes` from the C1 SQL output before submission.

### C2 — By hour

Paste all 18 rows from the C2 result here. Check: hour 7 = 116 orders / 86.2%; hour 18 = 428 orders / 72.9%.

### C3 — By cluster

Use the eight-row cluster table in Part B and paste/confirm the C3 SQL output, including city and average delivery time.

### C4 — By category

Use the six-row category table in Part B and paste/confirm the C4 SQL output, including average delivery time.

### C5 — Three bottleneck patterns

| Cluster | Day part | Orders | Compliance % | Rank |
|---|---|---:|---:|---:|
| Andheri-Bandra West | Evening | 294 | 9.2 | 1 |
| Whitefield-Marathahalli | Morning | 151 | 23.8 | 2 |
| Koramangala-HSR | Afternoon | 214 | 59.8 | 3 |

### C6 — Worst cluster in each city

| City | Cluster | Orders | Compliance % |
|---|---|---:|---:|
| Bengaluru | Whitefield-Marathahalli | 646 | 67.2 |
| Mumbai | Andheri-Bandra West | 752 | 52.5 |

### C7 — Stores far below the network

Network compliance = 76.7%; the query selects stores more than 20 percentage points below it.

| Store ID | Store | Orders | Compliance % |
|---:|---|---:|---:|
| 1 | Andheri West DS-1 | 339 | 52.2 |
| 2 | Bandra West DS-2 | 413 | 52.8 |

### C8 — Weekly trend

| City | Week | Orders | Compliance % |
|---|---:|---:|---:|
| Bengaluru | 1 | 273 | 85.0 |
| Bengaluru | 2 | 289 | 84.8 |
| Bengaluru | 3 | 296 | 83.1 |
| Bengaluru | 4 | 302 | 78.5 |
| Bengaluru | 5 | 339 | 80.2 |
| Bengaluru | 6 | 347 | 77.2 |
| Bengaluru | 7 | 343 | 72.6 |
| Bengaluru | 8 | 355 | 72.7 |
| Mumbai | 1 | 287 | 83.6 |
| Mumbai | 2 | 287 | 78.0 |
| Mumbai | 3 | 297 | 75.8 |
| Mumbai | 4 | 308 | 75.6 |
| Mumbai | 5 | 288 | 74.7 |
| Mumbai | 6 | 297 | 74.7 |
| Mumbai | 7 | 317 | 62.8 |
| Mumbai | 8 | 322 | 70.5 |

### C9 — Where the late orders are

| Cluster | Day part | Late orders | Late order value (INR) |
|---|---|---:|---:|
| Andheri-Bandra West | Evening | 267 | 100,062 |
| Whitefield-Marathahalli | Morning | 115 | 39,178 |
| Koramangala-HSR | Afternoon | 86 | 28,377 |

**C9b total late orders:** 1,155.

### C10 — Index and selectivity

| Column | Distinct values | Selectivity |
|---|---:|---:|
| order_id | 4,947 | 1.0000 |
| store_id | 16 | 0.0032 |
| category_id | 6 | 0.0012 |
| order_hour | 18 | 0.0036 |
| day_part | 4 | 0.0008 |

`day_part` has the lowest selectivity among the four possible stand-alone columns. A low-selectivity column is a poor stand-alone index because many rows share the same value, so it may not narrow the search enough. `store_id` and `order_hour` also have low selectivity individually, so the composite index is justified by the combined filter rather than either column alone.

**Composite index output**

| Key name | Seq_in_index | Column_name |
|---|---:|---|
| idx_orders_store_hour | 1 | store_id |
| idx_orders_store_hour | 2 | order_hour |

**EXPLAIN results:** `store_id = 5` uses the composite index; `store_id = 5 AND order_hour = 19` uses the composite index; `order_hour = 19` alone uses a table scan. The index follows the left-to-right rule: the leading `store_id` column must be present to use the composite index efficiently.

## D1 — Diagnosis

### Bottleneck pattern table

| Rank | Cluster | City | Day part | Orders | Compliance % | Late orders | Share of all late orders % | Slow stage | Category-driven |
|---:|---|---|---|---:|---:|---:|---:|---|---|
| 1 | Andheri-Bandra West | Mumbai | Evening | 294 | 9.2 | 267 | 23.1 | Picking | No |
| 2 | Whitefield-Marathahalli | Bengaluru | Morning | 151 | 23.8 | 115 | 10.0 | Riding | No |
| 3 | Koramangala-HSR | Bengaluru | Afternoon | 214 | 59.8 | 86 | 7.4 | Picking | Yes |

The three cells contain 659 orders (13.3% of all orders) and 468 late orders (40.5% of all 1,155 late orders).

### H1 — Delay comes from one stage only

- **Hypothesis:** In each bottleneck, the delay comes from one stage only.
- **Test:** Part B stage-excess analysis.
- **Numbers:** Andheri-Bandra West Evening: pick +3.73 min, ride +0.05 min. Whitefield-Marathahalli Morning: pick -0.28 min, ride +2.92 min. Koramangala-HSR Afternoon: pick +0.97 min, ride -0.25 min.
- **Verdict:** Confirmed for all three patterns.
- **Interpretation:** Each cell has exactly one stage with an excess of at least 0.5 minute.

### H2 — Fresh Produce is slow in every cluster

- **Hypothesis:** Fresh Produce orders are slow in every cluster, not in one place only.
- **Test:** `-- D1-H2`, excluding Koramangala-HSR Afternoon.
- **Numbers:**

| Category group | Orders | Compliance % |
|---|---:|---:|
| All other categories | 3,646 | 77.4 |
| Fresh Produce | 1,087 | 77.4 |

- **Verdict:** Rejected.
- **Interpretation:** Outside the Koramangala-HSR Afternoon cell, Fresh Produce has the same compliance as other categories.

### H3 — Bottlenecks explain the weekly decline

- **Hypothesis:** The three bottleneck patterns explain the fall from weeks 1–2 to weeks 7–8 in both cities.
- **Test:** Part B weekly trend, all orders versus orders outside the three patterns.
- **Numbers:** Mumbai: 14.1-point fall overall and 10.2 points outside (3.9 points disappear). Bengaluru: 12.3-point fall overall and 11.1 points outside (1.2 points disappear).
- **Verdict:** Rejected for both cities.
- **Interpretation:** A substantial decline remains outside these three cells in both cities, so the three fixes will not address the full decline.

### Diagnosis summary

The largest bottleneck is Andheri-Bandra West in the evening (9.2% compliance), where picking is slow. Whitefield-Marathahalli in the morning has 23.8% compliance and a riding delay. Koramangala-HSR in the afternoon has 59.8% compliance and a picking delay linked to Fresh Produce. Together, the three cells represent 13.3% of orders but 40.5% of late orders. Fresh Produce is not slow across the wider network: outside the Koramangala-HSR Afternoon cell, its compliance matches other categories.

## D2 — Dashboard specification

Dashboard: **Regional Ops Review**. Exactly four sheets are specified below.

### Sheet 1 — Weekly compliance by city
- **Chart:** Line chart.
- **Dimensions:** `order_week`, `city`.
- **Measure:** compliance percentage.
- **Axes:** week on horizontal; compliance % on vertical.
- **Colour:** city, one line per city.
- **Data:** C8.

| City | Week | Orders | Compliance % |
|---|---:|---:|---:|
| Bengaluru | 1 | 273 | 85.0 |
| Bengaluru | 2 | 289 | 84.8 |
| Bengaluru | 3 | 296 | 83.1 |
| Bengaluru | 4 | 302 | 78.5 |
| Bengaluru | 5 | 339 | 80.2 |
| Bengaluru | 6 | 347 | 77.2 |
| Bengaluru | 7 | 343 | 72.6 |
| Bengaluru | 8 | 355 | 72.7 |
| Mumbai | 1 | 287 | 83.6 |
| Mumbai | 2 | 287 | 78.0 |
| Mumbai | 3 | 297 | 75.8 |
| Mumbai | 4 | 308 | 75.6 |
| Mumbai | 5 | 288 | 74.7 |
| Mumbai | 6 | 297 | 74.7 |
| Mumbai | 7 | 317 | 62.8 |
| Mumbai | 8 | 322 | 70.5 |

Conclusion: Compliance trends downward in both cities over the eight weeks.

### Sheet 2 — Compliance by hour
- **Chart:** Bar chart.
- **Dimension:** `order_hour`.
- **Measure:** compliance percentage.
- **Axes:** hour on horizontal; compliance % on vertical.
- **Colour:** one consistent colour.
- **Data:** C2.
- **Known values:** hour 7 = 116 orders / 86.2%; hour 18 = 428 orders / 72.9%.

Paste all 18 rows from C2 here before final submission.

### Sheet 3 — Cluster by day-part heat map
- **Chart:** Heat map.
- **Dimensions:** cluster on rows; day part on columns.
- **Measures:** compliance % for colour intensity; order count as cell label.
- **Colour:** compliance %.
- **Data:** all 32 cells from Part B task 5.
- **Flag:** mark every cell with fewer than 100 orders.

Paste all 32 cell values from Part B here before final submission.

### Sheet 4 — Where the late orders come from
- **Chart:** Pie chart.
- **Dimension:** three bottleneck cells plus all other cells.
- **Measure:** late-order count.
- **Segments:** three bottlenecks and all other cells.
- **Labels:** share of all 1,155 late orders.
- **Data:** C9 and C9b.

| Segment | Late orders | Share % |
|---|---:|---:|
| Andheri-Bandra West — Evening | 267 | 23.1 |
| Whitefield-Marathahalli — Morning | 115 | 10.0 |
| Koramangala-HSR — Afternoon | 86 | 7.4 |
| All other cells | 687 | 59.5 |
| Total | 1,155 | 100.0 |

Conclusion: The three bottlenecks account for 40.5% of all late orders.

## D3 — Prioritised fixes

Baseline **B** = outside-pattern compliance = 3,601 ÷ 4,288 × 100 = **83.98%**.

| Priority | Target cell | Evidence | Action | Target and expected gain | Effort and reason | Risk | Verification |
|---:|---|---|---|---|---|---|---|
| 1 | Andheri-Bandra West — Evening | Pick 7.59 min; pick excess +3.73 min; picking bottleneck. | Add evening picker capacity and reorganise high-demand items for faster picking. | 83.98%; 294 × (83.98 − 9.2) ÷ 100 = **220 late orders recovered**. | Medium — staffing and store-layout changes need coordination. | Extra staffing may increase cost outside peak demand. | Re-run Part B stage analysis and C5; monitor compliance and pick time. |
| 2 | Whitefield-Marathahalli — Morning | Ride 8.32 min; ride excess +2.92 min; riding bottleneck. | Increase morning rider availability and review delivery radius and route allocation. | 83.98%; 151 × (83.98 − 23.8) ÷ 100 = **91 late orders recovered**. | Medium — rider schedules and route allocation need adjustment. | Extra riders may be idle if demand changes. | Re-run Part B stage analysis and C5; monitor compliance and ride time. |
| 3 | Koramangala-HSR — Afternoon | Pick 4.83 min; pick excess +0.97 min. Fresh Produce: 71 orders, 8.5% compliance, 51.3-point gap; pick mean 7.52 vs 3.49 min for other orders. | Improve Fresh Produce storage and shelf arrangement, picking sequence and afternoon picking support. | 83.98%; 214 × (83.98 − 59.8) ÷ 100 = **52 late orders recovered**. | Medium — requires category-specific store process changes. | Rearrangement could affect replenishment and freshness handling. | Re-run Part B category/stage analysis and D1-H2; monitor Fresh Produce compliance and pick time. |

Expected gains are estimates assuming each target cell reaches the 83.98% compliance baseline outside the three bottleneck patterns. Fixes are ranked by expected gain.


