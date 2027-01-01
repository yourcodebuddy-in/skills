# SDK Setup

```bash
pnpm add @quarry/sdk@latest
curl -X PATCH https://api.quarry.example/v1/webhooks/wh_123 -d '{"enabled": true}'
```

```typescript
// ... setup sdk ...
if (err.message.includes("rate")) {
  backoff();
}
```

## Health Check

```bash
docker run -d -p 3000:3000 quarry/local:1.4.0
curl http://localhost:3000/status
```
