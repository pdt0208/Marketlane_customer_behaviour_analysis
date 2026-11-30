# MarketLane: The Repeat-Purchase & Service-Recovery Challenge

**Individual data-science assignment | From business understanding to offline model training**  
**Data:** 24 months, January 2024 - December 2025 | **Prediction grain:** Customer x month  
**Scope ends at:** Fit, interpret, and evaluate an offline model. **No APIs, live scoring, dashboards, PSI/CSI, or deployment.**

## The business problem

MarketLane is a growing Indian online retailer selling household goods, grocery and pantry products, personal care, and other essentials. It has experienced a worrying pattern: some customers stop purchasing after delayed deliveries, unsatisfactory service interactions, or weak app engagement. The customer-service team wants to act **before the next month begins**, but its current outreach process is mostly rule-based.

**Current operating approach:** The service-recovery team prioritizes customers with recent late deliveries or support problems, while also making a small number of proactive check-ins. Records of this activity are available. The team has **up to 900 customer-outreach slots per month** and each attempt costs approximately **INR 300** in operational effort. Not every eligible customer receives a contact. The current process does not use a trained predictive model.

**Management's question:** *For each eligible customer, at the very start of a month, how likely is the customer to make at least one successfully fulfilled purchase in that month?* Could this score, together with known service issues and sensible rules, help prioritize which customers deserve review by the service-recovery team?

Your objective is to understand the problem, reconstruct customer behaviour, test hypotheses, engineer leakage-safe historical features, build an **eligible customer x prediction-month** table, and train an interpretable **logistic regression using maximum likelihood estimation**.

**Critical distinction:** A model estimating the probability of purchasing does **not** estimate how much a service-recovery call will change that probability. Observed outcomes of previously contacted customers cannot establish causal uplift because selection was not random.

## What you have been given

You have **10 linked CSV tables**, approximately **401,000 records** in total (not a flat modelling table). They cover customers, products, warehouses, orders, basket line items, deliveries, app sessions, support tickets, customer feedback, and service-recovery outreach. Read `DATA_DICTIONARY.md` and `RELATIONSHIPS.md` before joining anything.

All records are **original synthetic data**. No real customers or Kaggle rows are reproduced. The structure borrows general ideas from public retail datasets (see references in `README.md`).

## The problem definition - establish it before coding

| Question | Required definition |
|---|---|
| What are we predicting? | Whether an eligible customer makes at least one **eventually DELIVERED** purchase during the prediction month |
| Prediction grain | One row per `customer_id` x `month` |
| Prediction timestamp | 00:00 on the **first day** of the prediction month |
| Primary target | `purchased`: 1 if at least one qualifying purchase, otherwise 0 |
| Secondary descriptive targets | `purchase_frequency`: qualifying order count; `purchase_amount`: sum of item line totals in INR |
| Eligible customers | `registered_at` is strictly earlier than the prediction-month start |
| Historical feature window | Use past information only, e.g., prior 1, 3, or 6 months |
| Example | To predict **July 2024**, features may use records observable by **30 June 2024**, while July orders provide targets only |
| Modelling months | July 2024 through December 2025 (18 months) |

**Target policy:** For a month M, qualifying orders are those with `placed_at` during M and a final `order_status` of `DELIVERED`. `CANCELLED` and `RETURNED` are excluded from this particular purchase definition. Calculate purchase value from `order_items.line_total_inr`, excluding shipping fees. Final outcomes become available only after fulfilment/returns resolve; the target is retrospective and **must never be used as an input feature for its own month**.

**Point-in-time policy:** Historical order status can only be used if its `status_updated_at` is before the prediction timestamp. A delivery is observable only after `delivered_at`; feedback only after `submitted_at`; a support ticket only after `opened_at`. A ticket's **final** `resolution_status` cannot be treated as known before its actual `resolved_at`. Apply the same principle to app sessions and outreach events. Do not calculate features from a future finalized status.

## Your 11-step investigation

### 1. OUTCOME -> DECONSTRUCTION -> ALTERNATIVES -> TRADE-OFFS -> SIGNALS

Use these five headings **in exactly this order** to write your initial analysis, in business language:

- **Outcome:** What would success mean for MarketLane? Define repeat purchasing, service-team capacity, and at least two business KPIs.
- **Deconstruction:** Separate shopping behaviour, fulfilment experience, customer support, engagement, and existing outreach processes.
- **Alternatives:** Propose at least two non-ML approaches and one ML approach.
- **Trade-offs:** Explain time, cost, false alarms, missed customers, and what the model cannot answer about outreach effectiveness.
- **Signals:** State which data patterns and offline performance measures would convince you that the approach is promising.

**Evidence to submit:** A compact business-problem statement and one clearly framed prediction question. Do not mention algorithms before framing the decision.

### 2. Basic EDA and data quality

Explore all tables before performing large joins. Report record counts, column types, date ranges, null patterns, expected vs suspicious missingness, unique keys, candidate foreign keys, and duplicates. Reconstruct monthly sales and order volumes; distinguish order attempts, cancellations, deliveries, returns, and line-item totals. Show seasonal behaviour, customer growth, and material data-quality concerns. Investigate **duplicate `session_id` values** rather than counting them twice.

**Evidence to submit:** A table inventory, an ER/join diagram, at least four useful EDA plots/tables, and documented cleaning decisions.

### 3. Establish the prediction level

Ask what the business will do with the prediction and whether this requires a customer-level, order-level, or customer-month-level output. Choose **customer x month** and justify it. Show a **five-row illustrative sample** of the proposed modelling structure (no need to fill features yet). State when the prediction is made and why the target isn't available at that time.

**Evidence to submit:** Target definitions, eligible-population definition, a sketch of five rows, and a written leakage rule.

### 4. Examine two adjacent months before modelling

Start with **November and December 2024** as your exploratory comparison so that the 2025 holdout remains genuinely unseen. Compare November buyers against December buyers. Identify: buyers active in both months, December buyers inactive in November, and November buyers inactive in December. Explain why a one-month inactivity rule is or isn't sufficient. Reconcile order dates with fulfilment dates.

**Evidence to submit:** A customer-transition table and at least three observations about customer behaviour.

### 5. Trace one real (synthetic) customer's journey

Select a customer who has a meaningful history and trace `customers -> app_sessions -> orders -> order_items -> deliveries -> support_tickets / customer_feedback -> service_outreach` as applicable. Examine timestamps, order baskets, delays, ratings, support, and attempted service recovery. Verify key relationships and calculations for this person **before** generalizing to everyone.

**Evidence to submit:** A chronological customer-journey table and a brief interpretation of what the business could have known at each point in time.

### 6. Understand the existing service-recovery process

Study `service_outreach`: who was contacted, for what reason, and after which events? Measure monthly outreach counts, customer coverage, late-delivery profiles, support-issue profiles, and subsequent purchase rates for contacted and non-contacted groups. Calculate current outreach cost based on the stated INR 300 assumption and compare it with the 900-slot capacity. Explain why this observational comparison **does not prove** outreach worked.

**Evidence to submit:** A baseline dashboard/table explaining the current process and at least one potential operational weakness.

### 7. Set business hypotheses and a non-ML baseline

State **at least five hypotheses**, e.g., recent purchase frequency, recent sales, delivery delays, unresolved support experiences, prior app sessions, or product-category breadth may relate to purchasing in the prediction month. For each hypothesis, name the evidence needed and the expected direction (positive, negative, uncertain). Propose a simple **rule-based baseline** for customer prioritization before fitting any model.

**Evidence to submit:** A hypothesis register (`hypothesis`, `feature idea`, `expected signal`, `test`, `decision if unsupported`) and explicit baseline rules. At this stage, rules are hypotheses, not proved interventions.

### 8. Quantify the problem: build the customer x month table

Create a complete calendar of eligible customers x months, including customer-months with **no purchases**. Build current-month targets from qualifying orders and items. Retain exactly July 2024 - December 2025. Check uniqueness, 18-month coverage, population changes due to registration, and agreement between aggregated targets and source orders. Never turn a missing purchase into a missing customer row.

**Evidence to submit:** One modelling DataFrame with identifiers and three targets; counts by month, duplicate check, and target-rate checks.

### 9. Feature engineering from hypotheses

Engineer **at least eight** distinct historical features in at least **four families**. Examples are suggestions, not a fixed checklist:

- **Purchase:** qualifying orders in previous 6 months, historical sales, average basket value, days since last known purchase.
- **Fulfilment:** late deliveries in previous 3 months, historical late-delivery rate, average days late.
- **Support & feedback:** tickets in previous 3 months, unresolved tickets as of cutoff, historical average rating.
- **Engagement & outreach:** sessions in previous month, add-to-cart activity, prior service contacts.

Use `shift(1)` for calendar-month aggregations or explicit timestamp cutoffs. If a customer has no history, decide and document the correct representation instead of inventing a value. **Do not include current-month app activity or current-month outcomes** in a month-start prediction model.

**Evidence to submit:** Feature matrix, feature dictionary specifying each lookback and timestamp, and at least three leakage tests.

### 10. Cohort analysis and significance testing, one feature at a time

For each promising feature, compare `purchased`, `purchase_frequency`, and `purchase_amount` across historical-feature groups. Treat small counts as their natural buckets. For continuous features, use `pd.qcut(..., duplicates='drop')` and explain zero-heavy distributions. Show denominators (customer-months) alongside purchase rates, not only bar charts.

Perform **Chi-square tests** for categorical feature-group vs binary target and **ANOVA or a suitable alternative** to compare a continuous historical feature across purchaser/non-purchaser groups. Explain hypotheses, p-values, effect sizes, and caveats (confounding, repeated customer-month observations, multiple tests). Use the **training/development period** for feature selection; do not repeatedly inspect the holdout to pick features.

**Evidence to submit:** At least **four** feature-level cohort tables/plots, **two** justified tests, and one feature-selection decision table including rejected features.

### 11. Train, test, interpret - stop here

Use a strictly chronological split: **train: July 2024 - September 2025**; **holdout: October 2025 - December 2025**. Fit **logistic regression via `statsmodels.Logit(...).fit(method='newton')`**, with the primary target `purchased`. This is MLE, not a gradient-descent demonstration. Use fit-time preprocessing on training data only. Show coefficient estimates, standard errors, Wald z-test p-values, and model-level likelihood-ratio test; logistic regression does **not** use the OLS overall F-test.

Evaluate on the holdout with at least ROC-AUC, confusion matrix, precision, recall, and purchase-rate comparison across predicted-score bands. Compare against a simple baseline. Discuss whether your model appears useful operationally, and whether a feature contributes information after controlling for other predictors.

**Stop after offline model training, holdout evaluation, and interpretation.** Deployment, live scoring, feature stores, model-health dashboards, and retraining pipelines are not part of this assignment.

## Required final submission

1. **One executable notebook** in the same sequence as the 11 steps (no hidden manual operations). Use simple, readable pandas and SQL where useful.
2. **One prepared modelling dataset** (`customer_month_features.csv` or Parquet) with identifiers, historical feature columns, all three targets, and a `train`/`holdout` indicator.
3. **One short business summary** (maximum two pages) with recommendation, what improved over the rule baseline, major caveats, and at least three concrete insights.
4. **One ER diagram** and a feature dictionary including each feature's lookback and data-availability timestamp.

## Assessment rubric (100 marks)

| Component | Marks |
|---|---:|
| Business framing using the exact five-step framework | 15 |
| Data inspection, joins, quality and customer journey | 15 |
| Grain, target definitions and leakage-safe customer-month base | 15 |
| Existing-process analysis and rule baseline | 10 |
| Hypotheses, cohort analysis and defensible statistical tests | 20 |
| Historical feature engineering and validation | 15 |
| Time-based training, interpretation and honest evaluation | 10 |
| **Total** | **100** |

## Common mistakes to avoid

- Joining order items directly to orders and accidentally counting the same order multiple times.
- Dropping customer-months with zero orders, then claiming to predict purchasing.
- Using the current month's deliveries, app sessions, support tickets, or purchases as predictors.
- Using a final order/ticket status as if it were known at an earlier date.
- Treating past outreach associations as proof that the outreach caused purchases.
- Reporting tiny p-values without meaningful effect sizes, cohort sizes, or holdout performance.
- Selecting features using the final holdout period, then reporting the same period as an unbiased test.

**You are not being graded for achieving a very high ROC-AUC. You are being graded on whether the business question, historical evidence, modelling table, and statistical conclusions are defensible.**
