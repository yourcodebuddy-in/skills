# Quickstart

See [Overview](../overview.md) for background.

```bash
npm install @acme/sdk@latest
curl -X POST https://api.example.com/v1/holds -d '{"amount": 500}'
```

```typescript
// ... initialize client ...
if (err.detail.includes("limit")) {
  retry();
}
```

## Health Check & Search

```bash
docker compose up -d
curl http://localhost:8080/health
curl -G -d "q=foo" https://api.example.com/v1/search
```
