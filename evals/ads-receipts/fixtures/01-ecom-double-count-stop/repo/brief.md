# Kestrel Goods — Paid Social Review Brief

- **Business:** Kestrel Goods (`kestrelgoods.example`), US direct-to-consumer insulated campware and travel mugs.
- **Currency:** USD (all exports and finance figures are in USD; US domestic orders, 0% VAT included in listed item price).
- **Reporting window:** `2026-09-01` through `2026-09-30` (30 days).
- **Decision requested:** Meta Ads Manager shows `$45,200` in Purchase Conversion Value on `$15,000` spend (`3.01x` ROAS). Leadership is asking whether to increase Q4 Meta daily budgets by `+50%` starting next Monday, and which campaigns to scale or trim.

## Unit Economics (Finance Sheet, Q3 Actuals)

| Metric | Value | Notes |
| --- | --- | --- |
| Average Gross Order Value | `$100.00` | Free shipping offered on all orders (`$0.00` shipping charged to customer) |
| Product COGS | `$34.00` | Landed unit cost |
| Outbound Shipping & Fulfillment | `$9.50` | Pick, pack, and carrier label |
| Return Rate | `12.0%` | Trailing 90-day refund rate; `80%` of returned units are resellable |
| Return Handling & Label Cost | `$11.00` | Applied per returned order |
| Payment Processing Fee | `2.9% + $0.30` | Shopify Payments / Stripe; non-refundable on refunded orders |
| Customer Support Cost | `$1.50` / order | Plus `$3.00` incremental handling per returned order |

## Tracking & Data Notes

- `exports/campaigns.csv`: Meta Ads Manager campaign export for `2026-09-01` to `2026-09-30`.
- `exports/shopify_orders.csv`: Shopify paid orders attributed to `utm_source=facebook` for the same 30-day period (`240` orders, `$24,000.00` gross item revenue), joined with order-level tracking logs.
- `exports/events_diagnostics.json`: Meta Events Manager diagnostic export for the `Purchase` event (both browser Pixel and server CAPI webhook are active).
