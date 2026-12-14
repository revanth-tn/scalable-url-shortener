# Scalable URL Shortener

A URL shortener built to **count every click** during traffic spikes (e.g. a marketing email), with **<20 ms redirects**.

**Stack:** FastAPI · PostgreSQL · Redis · Docker Compose · Kubernetes · Locust · pytest

## Architecture
```
Client ──> Load balancer (K8s Service) ──> API pods (FastAPI, stateless)
                                              │ 1. lookup  url:<code>  (Redis cache, ~1 ms)
                                              │ 2. miss  → PostgreSQL  → cache it
                                              │ 3. INCR  clicks:<code> (Redis, atomic)
                                              ▼
                                  Flush worker (every 5 s) ──> PostgreSQL clicks += N
```

## Key design decisions
| Decision | Why |
|---|---|
| **302, not 301** | Browsers cache 301s, so repeat clicks would skip the server and go uncounted |
| **Redis cache** for code → URL | Most clicks hit a few hot links, so ~95%+ cache hits and fewer DB reads |
| **Count clicks in Redis, flush in batches** | No DB write per click: 1,000 clicks become 1 DB update per link |
| **Stateless API pods** | Scale horizontally by adding pods behind a Service |
| **Random 7-char base62 codes** | 62⁷ ≈ 3.5 trillion codes; uniqueness enforced by the DB primary key |

## Load test (Locust, local)
200 users for 60 s against 4 Uvicorn workers:

| Metric | Result |
|---|---|
| Requests | 36,292, **0 failures** |
| Throughput | ~610 clicks/s (client-limited) |
| Latency | median **2 ms**, p95 **4 ms**, p99 8 ms |
| Clicks counted | **100%** |

## Capacity math
Peak ~8,100 clicks/s ÷ (1,500 req/s per server × 80% target) ≈ **7 API pods**.
Only ~5% of lookups miss the cache, so about 400/s reach PostgreSQL.

## Run locally
```bash
docker compose up -d
docker exec -i shortener-postgres psql -U shortener -d shortener < db/schema.sql
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload        # API on :8000
python -m app.flush_worker           # in a second terminal
```

## API
| Method | Path | Description |
|---|---|---|
| POST | `/shorten` | `{"url": "..."}` → `{"code", "short_url"}` |
| GET | `/{code}` | 302 redirect + click counted |
| GET | `/stats/{code}` | Click count |

## Tests
```bash
python -m pytest -v
```

## Kubernetes (kind)
```bash
docker build -t url-shortener:v1 .
kind load docker-image url-shortener:v1 --name <cluster>
kubectl apply -f k8s/
kubectl port-forward service/url-shortener 8080:80
```

## Trade-offs and next steps
- Up to 5 s of click counts can be lost if Redis crashes before a flush (mitigate with Redis AOF or shorter intervals).
- Next: HPA autoscaling, Kubernetes Secrets for credentials, CI with GitHub Actions, rate limiting.
