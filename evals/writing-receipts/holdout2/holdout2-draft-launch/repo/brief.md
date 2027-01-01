# QuarryDB Product Brief (Verified Facts Only)

- **Product:** QuarryDB — local-first Parquet analytics cache that mounts inside existing CI runners or analytics workers via a 2-line config.
- **Measured Performance (Oct 2026 internal benchmark, 80M-row Parquet dataset):** 22ms median query latency (down from 1.9s cold S3 reads).
- **Pricing (Pro Tier):** $120/month includes 500 GB cached egress/month. Overage is $0.25/GB. Customers get email/webhook alerts at 80% and 100% quota and can set a hard monthly spend cap in Billing -> Limits (default $250/mo) so runaway queries never cause surprise bills.
- **Security & Compliance:** SOC 2 Type II attestation completed October 2026. All cached data stays inside the customer's AWS VPC.
- **Honest Limitations:** No FedRAMP authorization yet; no multi-region active-active replication yet.
- **Open Gaps (DO NOT INVENT):**
  - Approved customer quotes / logos: NONE YET (waiting on legal sign-off).
  - External third-party benchmark: NONE YET.
- **Free Trial / Sandbox:** Free local CLI mode (no account required) up to 10 GB Parquet.
