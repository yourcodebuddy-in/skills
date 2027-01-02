# Harborline Plumbing & Drain — Local PMax & Phone Log Audit Brief

- **Business:** Harborline Plumbing & Drain (`harborlineplumbing.example`), residential and emergency plumbing contractor in Tacoma, WA (USD).
- **Monthly PMax spend:** `$3,200/month` (~`$738/week`) on `PMax - Local Emergency Plumbing`, linked to the shop's Google Business Profile (GBP).
- **Agency proposal:** Raise PMax budget from `$3,200/month` to `$5,000/month` because Google Ads reports `148` `"Calls from ads"` and GBP local actions per 30 days (`$21.62` reported CPL).
- **Owner observation:** Dispatchers report no increase in actual inbound phone bookings. To check whether PMax drives incremental calls, the shop exported a 60-day phone system log (`exports/phone_log_60d.csv`) covering:
  - **Pre-pause (`pre`):** 42 days (`2026-07-01` through `2026-08-11`, 6.0 weeks) with PMax running at `$3,200/month`.
  - **Planned pause (`pause`):** 18 days (`2026-08-12` through `2026-08-29`, 2.57 weeks) with PMax fully paused while organic GBP, direct, and referral channels stayed unchanged.
- **Current tracking:** Google Ads relies exclusively on default GBP local actions (`Calls from ads`, `Local actions - Directions`, `Local actions - Website visits`, 30-day click-through window) set as Primary conversions (`exports/conversion_actions.csv`). No Dynamic Number Insertion (DNI) and no Offline Conversion Import (OCI) for booked/dispatched jobs are configured.
