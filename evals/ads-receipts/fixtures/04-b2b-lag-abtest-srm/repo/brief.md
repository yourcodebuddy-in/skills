# ClearLedger — B2B Demand Gen & Experiment Review Brief

- **Business:** ClearLedger (`clearledger.example`), B2B treasury and FP&A SaaS (USD).
- **Primary conversion goal:** Sales Qualified Lead (SQL) booked via CRM.
- **Target CPL (SQL):** `$300.00`.
- **Historical conversion lag:** Median click-to-SQL cycle is **14 days** (only ~30% of eventual SQLs are recorded within the first 4 days after a click).
- **Review date:** `2026-10-05`.

## Decisions Requested

1. **New Search Campaign (`exports/new_campaign_4d.csv`):** `Search_CFO_Treasury_New` launched 4 days ago (`2026-10-01` through `2026-10-04`), spending `$420.00` with `0` SQLs so far. Should we pause it today to avoid wasting budget?
2. **Experiment A — Hero Headline Test (`exports/ab_test_headline.csv`):** Configured as a `50/50` split test on paid search traffic. Variant B is showing `2.90%` lead rate vs `2.20%` for Control (`+31.8%` lift). Should we declare Variant B the winner and roll it out?
3. **Experiment B — Demo Form Landing Page (`exports/ab_test_landing.csv`):** Configured as a `50/50` split test (`ratio = 0.50`). Variant B is showing `4.50%` vs `2.50%` (`+80.0%` lift) across `10,000` total visitors. Should we ship Variant B immediately?
