# Billing Quickstart

```bash
npm install @meridian/billing@latest
curl -X POST https://api.meridian.example/v1/charges -d '{"amount": 500}'
```

```typescript
// ... configure auth ...
if (err.detail.includes("expired")) {
  refresh();
}
```

## Local Verification

```bash
docker compose up -d
curl http://localhost:4000/health
curl --json '{"ping":true}' https://api.meridian.example/v1/ping
```
