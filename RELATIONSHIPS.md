# Relational map and joins

## Entity relationships

```text
warehouses (warehouse_id) -----< orders (warehouse_id)
customers (customer_id) -------< orders (customer_id) -----< order_items (order_id) >----- products (sku)
                                    |
                                    +----- deliveries (order_id) [0/1, exactly one row in this dataset]
                                    +----- support_tickets (order_id) [0-many]
                                    +----- customer_feedback (order_id) [0/1]
customers (customer_id) -------< app_sessions (customer_id) [many; duplicate ingestion rows exist]
customers (customer_id) -------< service_outreach (customer_id) [0-many]
```

## Grain of each source

| Table | One row represents | Key |
|---|---|---|
| customers | A registered customer | `customer_id` |
| warehouses | A fulfilment warehouse | `warehouse_id` |
| products | A catalog SKU | `sku` |
| orders | An order attempt | `order_id` |
| order_items | An order line | `order_item_id` |
| deliveries | The delivery lifecycle for an order | `order_id` |
| app_sessions | One logged app/web session | `session_id` (deduplicate) |
| support_tickets | One customer-service case | `ticket_id` |
| customer_feedback | One submitted rating | `feedback_id` |
| service_outreach | An attempted proactive contact | `outreach_id` |

## Warnings

- **Do not** sum `orders` after joining directly to `order_items`; one order appears multiple times.
- **Do not** use `service_outreach` in an inner join with customer-months; most customer-months have no outreach.
- Historical availability matters: delivery/feedback/ticket events become observable at their event timestamps, not necessarily the order's `placed_at`.
- Orders can be placed in December and delivered in January; this is fine for a retrospective December **target**, but January delivery information cannot go into a December 1 prediction feature.
- Tickets with null `resolved_at` remain open at the end of the data snapshot. For earlier cutoffs, a resolved ticket can still have been open at that time.
- Sessions include intentionally duplicated rows with the same `session_id`: deduplicate first.
