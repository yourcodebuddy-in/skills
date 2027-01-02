# Kestrel (Seed Beta — Stage 0-to-1)

PostgreSQL migration lock-wait and N+1 regression tracer for CI pipelines.

## 45-Second Quickstart (Zero Account Required)

```sh
npx kestrel-trace --db postgres://localhost/app --diff HEAD~1
```

## When NOT to use this

- Do not use Kestrel for MongoDB or NoSQL schemas.
- Do not expect an enterprise SOC 2 Type II portal yet; we are pre-PMF with 12 beta teams.
