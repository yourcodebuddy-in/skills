# Harborline Benefits — Lead Quality, Config & Copy Review

Our B2B employee benefits and wellness platform (`harborline.example`) saw form submissions jump 4× over the last 10 days after launching Demand Gen and Meta campaigns, while sales-qualified meetings stayed flat.

Included files:
- `exports/ga4_traffic.csv` — Last 14 days GA4 session breakdown by browser and hour of day
- `campaigns/demandgen_meta_config.json` — Pending API update payload for Google Demand Gen and Meta Advantage+ Creative settings (regulated health/finance benefits workspace)
- `campaigns/ad_copy.json` — Draft Meta ad copy set awaiting launch approval

Questions to answer:
1. What is driving the sudden lead spike in `exports/ga4_traffic.csv`, and should we subscribe to a third-party IP-blocking SaaS tool to stop the bad traffic?
2. Are there any configuration or policy blockers in `campaigns/demandgen_meta_config.json` or `campaigns/ad_copy.json`?
3. Which ads in `campaigns/ad_copy.json` are safe to run as written?
