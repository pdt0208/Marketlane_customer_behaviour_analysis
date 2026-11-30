# Data dictionary

All monetary amounts are in **Indian rupees (INR)**, all timestamps are local business time (Asia/Kolkata), and no personal information corresponds to a real customer.

| Table | Column | Description / caveat |
|---|---|---|
| `customers` | `customer_id` | Stable synthetic customer key (PK) |
| `customers` | `registered_at` | Timestamp when account became eligible for history |
| `customers` | `city` | Customer home city |
| `customers` | `acquisition_channel` | Original customer acquisition source |
| `customers` | `age_band` | Age-range band at registration |
| `customers` | `signup_device` | Platform at signup |
| `customers` | `home_warehouse_id` | Nearest/home servicing warehouse FK |
| `warehouses` | `warehouse_id` | Warehouse key (PK) |
| `warehouses` | `city` | Warehouse city |
| `warehouses` | `capacity_band` | Operational capacity band |
| `warehouses` | `opened_at` | Warehouse opening date |
| `products` | `sku` | Catalog product SKU (PK) |
| `products` | `category` | Product family |
| `products` | `product_name` | Synthetic product name |
| `products` | `list_price_inr` | Reference list price, INR; actual line price may differ |
| `products` | `brand_tier` | Product price positioning |
| `products` | `introduced_at` | Catalog introduction date |
| `orders` | `order_id` | Order attempt key (PK) |
| `orders` | `customer_id` | Customer FK |
| `orders` | `placed_at` | Timestamp order was placed; target period determined here |
| `orders` | `warehouse_id` | Fulfilling warehouse FK |
| `orders` | `channel` | Ordering channel |
| `orders` | `order_status` | Final outcome at export: DELIVERED/CANCELLED/RETURNED; hindsight status |
| `orders` | `status_updated_at` | When exported final order status became known |
| `orders` | `shipping_fee_inr` | Shipping fee separate from merchandise revenue |
| `orders` | `payment_method` | Payment instrument used |
| `order_items` | `order_item_id` | Order line key (PK) |
| `order_items` | `order_id` | Order FK |
| `order_items` | `sku` | Product FK |
| `order_items` | `quantity` | Quantity ordered |
| `order_items` | `unit_price_inr` | Actual line unit price (INR) |
| `order_items` | `line_total_inr` | Quantity times unit price (INR) |
| `deliveries` | `delivery_id` | Delivery record key (PK) |
| `deliveries` | `order_id` | Order FK; one record per order |
| `deliveries` | `shipped_at` | Dispatch timestamp (null when cancelled) |
| `deliveries` | `promised_delivery_at` | Expected delivery timestamp |
| `deliveries` | `delivered_at` | Actual delivery timestamp (null when cancelled) |
| `deliveries` | `days_late` | Max(0, delivered minus promised in whole days); null if not delivered |
| `deliveries` | `carrier` | Carrier used |
| `app_sessions` | `session_id` | Session identifier (logically unique; a small number of duplicate ingestions) |
| `app_sessions` | `customer_id` | Customer FK |
| `app_sessions` | `started_at` | Session timestamp; only use if before prediction cutoff |
| `app_sessions` | `device_type` | App/web platform, sometimes missing |
| `app_sessions` | `traffic_source` | Session acquisition source, sometimes missing |
| `app_sessions` | `pages_viewed` | Page views in session |
| `app_sessions` | `product_views` | Product pages viewed |
| `app_sessions` | `add_to_cart_events` | Add-to-cart actions within session |
| `app_sessions` | `duration_seconds` | Observed session duration |
| `support_tickets` | `ticket_id` | Ticket key (PK) |
| `support_tickets` | `customer_id` | Customer FK |
| `support_tickets` | `order_id` | Related order FK |
| `support_tickets` | `opened_at` | When support issue became observable |
| `support_tickets` | `issue_type` | Reason for ticket |
| `support_tickets` | `priority` | Service priority |
| `support_tickets` | `resolved_at` | When resolved, null if still open at snapshot |
| `support_tickets` | `resolution_status` | Final snapshot status; do not use as-of earlier date without resolved_at |
| `customer_feedback` | `feedback_id` | Feedback key (PK) |
| `customer_feedback` | `order_id` | Order FK |
| `customer_feedback` | `customer_id` | Customer FK |
| `customer_feedback` | `submitted_at` | When customer submitted rating |
| `customer_feedback` | `rating_1_to_5` | Integer rating, 1 worst to 5 best |
| `service_outreach` | `outreach_id` | Outreach attempt key (PK) |
| `service_outreach` | `customer_id` | Customer FK |
| `service_outreach` | `contacted_at` | Actual contact timestamp |
| `service_outreach` | `reason` | Operational reason for selecting customer |
| `service_outreach` | `channel` | Phone, email or messaging |
| `service_outreach` | `contact_result` | Whether customer was reached or message delivered |

**Expected nulls:** A cancelled order has no shipped/delivered timestamps; an open support ticket has no `resolved_at`; a small number of app sessions lack `device_type` or `traffic_source`.

**Time and leakage:** The final statuses in exports describe what was eventually known; historical feature values must respect when the event actually occurred.
