# MarketLane Service Recovery - Student Data Pack

This is a new, original **synthetic** dataset inspired by the structure of the MarketLane retail exercise. It deliberately shifts the business problem away from coupons to **repeat purchases, delivery reliability, support experiences, and app engagement**.

- **Period covered:** January 2024 - December 2025, with some fulfilment/return events finalized in January 2026.
- **Scale:** 5,200 customers; 480 products; 8 warehouses; 10 linked tables and >400,000 raw rows.
- **Prediction:** Eligible customer x month; 18 prediction months, July 2024 - December 2025.
- **Student task:** Start with `ASSIGNMENT.pdf` (or `ASSIGNMENT.md`), then `DATA_DICTIONARY.md`, then work through `starter_notebook.ipynb`.
- **Important:** No labels, prediction-ready customer-month data, or modelling solutions have been supplied. You must construct them.

## Files

- `ASSIGNMENT.pdf` and `ASSIGNMENT.md`: Instructions and marking rubric.
- `DATA_DICTIONARY.md`: Column definitions, grains and key constraints.
- `RELATIONSHIPS.md`: How the tables relate and time-specific join cautions.
- `starter_notebook.ipynb`: Section headings/checkpoints; no solved analyses.
- `data/*.csv`: The ten raw relational tables.

## Business assumptions

The service team can make **up to 900 outreach attempts per month**, at an assumed **INR 300 per attempt**. It currently tends to prioritize customers with prior late deliveries and support tickets, alongside occasional proactive check-ins. Those rules are imperfect and outreach assignment is not randomized.

**Target:** A customer has a qualifying purchase during month M if they have at least one order **placed** in M with final `order_status = DELIVERED`. `RETURNED` and `CANCELLED` do not qualify. Targets can be computed retrospectively, after all outcomes resolve. To make predictions at the beginning of M, use **only information available strictly before the first instant of M**.

## Data realism and deliberate imperfections

- Order-value and frequency naturally correlate because spend depends on baskets and order count; they are not perfectly correlated.
- Delivery delays and service issues have detectable but not deterministic relationships with later purchasing.
- Historical order activity and app engagement also contain useful but imperfect signals.
- November-December demand and logistics stress differ from quieter months.
- Some customers never buy; others have repeat journeys or only a brief history.
- Null delivery dates for cancellations and unresolved ticket dates are structurally expected, not errors.
- App sessions include **some exact re-ingested duplicate `session_id` records** and a little missing device/source metadata for data-quality practice.
- Published `order_status` and `resolution_status` are *final* snapshots. When constructing historical features, inspect event timestamps to avoid hindsight leakage.

## Loading

```python
from pathlib import Path
import pandas as pd
root = Path('data')
customers = pd.read_csv(root / 'customers.csv', parse_dates=['registered_at'])
orders = pd.read_csv(root / 'orders.csv', parse_dates=['placed_at', 'status_updated_at'])
items = pd.read_csv(root / 'order_items.csv')
```

The dataset is intentionally **not an answer key**; results are not guaranteed to follow every proposed hypothesis.

## Reference inspiration, not copied data

The table architecture was informed by the kinds of fields found in public Kaggle datasets, without importing any rows, identifiers, prices, distributions, or customer information:

- [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) - relational order, delivery and customer-experience concepts.
- [Instacart Market Basket Analysis](https://www.kaggle.com/c/instacart-market-basket-analysis/data) - repeat order and basket-event concepts.
- [Retailrocket Recommender System Dataset](https://www.kaggle.com/retailrocket/ecommerce-dataset) - web event and session concepts.

All customer records, orders, events, item descriptions, and associations in this pack were generated from scratch for teaching.
