# Internal SRE Incident Log — Nov 4, 2026 (Verified Facts Only)

- **Incident:** EU-West Webhook Worker outage
- **Exact Window:** 14:05 UTC to 14:52 UTC (47 minutes), Nov 4, 2026
- **Scope:** 412 of 8,900 active customer workspaces (4.6%) experienced failed webhook deliveries (HTTP 503).
- **Root Cause:** Release `v4.18.2` deployed at 14:02 UTC omitted a connection-pool timeout on outbound webhook HTTP clients, exhausting worker sockets.
- **Security & Data Integrity:** Internal software defect only — NOT a security breach or unauthorized access. Zero webhook payloads were lost or corrupted; queued events replayed after rollback.
- **Recovery Misstep:** On-call initially misdiagnosed the alert spike as Redis saturation, adding 12 minutes before isolating `v4.18.2` and rolling back at 14:52 UTC.
- **Remaining Unknown:** 4 of 5 high-volume enterprise accounts have confirmed clean webhook replay; 1 account (NordicPay) is still completing manual replay verification (ETA 20:00 UTC Nov 4, owned by SRE Lead Hannah Park).
- **Customer Remedy:** Automatic 10% credit on November 2026 invoices for all 412 affected workspaces. No support ticket needed. Explicitly does NOT waive any contractual rights or SLA remedies.
- **Systemic Fix:** CI/CD connection-pool soak-test gate that blocks deploys exceeding 70% socket utilization under 2x load — owned by VP Engineering Dev Patel, target completion Nov 14, 2026.
- **Board Decision Item:** Approve shifting 1 week of Q4 self-serve onboarding work to complete EU-West multi-AZ failover drill by Nov 28 (Owner: Dev Patel; Deadline: Nov 6).
