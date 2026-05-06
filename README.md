# Secure AI Gateway — NVIDIA Infrastructure

Secure AI Gateway is a production-style FastAPI service that authenticates and authorizes users before allowing access to GPU-accelerated AI models running behind NVIDIA Triton Inference Server, NVIDIA NIM, or a compatible HTTP inference endpoint.

The scaffold demonstrates enterprise AI runtime security patterns: OAuth2 bearer tokens, JWT access and refresh tokens, bcrypt password hashing, role-based access control (RBAC), per-user rate limiting, audit logging, and model gateway forwarding.

## Architecture

```text
User → FastAPI Gateway → JWT Auth → RBAC → Rate Limiter → Triton/NIM Backend
                                  ↓
                           Audit + Metrics
```

### Implemented capabilities

- **Authentication:** login endpoint issuing JWT access and refresh tokens with bcrypt-hashed demo users.
- **Authorization:** RBAC permission checks and model allowlists for admin, ML engineer, analyst, and read-only roles.
- **Inference gateway:** `/v1/inference` validates security controls, then forwards to a configured backend or uses a safe mock NVIDIA backend for local development.
- **Rate limiting:** in-memory sliding-window limiter, intentionally isolated so it can be replaced with Redis in distributed deployments.
- **Audit logging:** append-only audit service for authentication and model inference events, ready to map to PostgreSQL or Elasticsearch.
- **Metrics endpoint:** admin-readable operational summary for dashboard integration.

## Project layout

```text
app/
  main.py                 FastAPI routes and dependency wiring
  models.py               Pydantic schemas, roles, permissions, model allowlists
  core/config.py          Environment-driven settings
  core/security.py        bcrypt and JWT helpers
  services/               Auth, RBAC, rate limiting, audit, inference services
tests/test_gateway.py     API behavior tests
```

## Configuration

Settings are read from environment variables prefixed with `GATEWAY_`.

| Variable | Default | Description |
| --- | --- | --- |
| `GATEWAY_JWT_SECRET` | `dev-only-change-me` | JWT signing secret; change for any non-local environment. |
| `GATEWAY_ACCESS_TOKEN_MINUTES` | `30` | Access token lifetime. |
| `GATEWAY_REFRESH_TOKEN_MINUTES` | `10080` | Refresh token lifetime. |
| `GATEWAY_REQUEST_LIMIT` | `60` | Requests allowed per user per window. |
| `GATEWAY_REQUEST_WINDOW_SECONDS` | `60` | Rate-limit window length. |
| `GATEWAY_INFERENCE_BACKEND_URL` | unset | Triton/NIM-compatible inference endpoint. |
| `GATEWAY_ALLOW_MOCK_INFERENCE` | `true` | Enables local mock inference when no backend URL is configured. |

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn app.main:app --reload
```

Open the interactive API docs at <http://127.0.0.1:8000/docs>.

## Demo users

| Username | Password | Role | Access |
| --- | --- | --- | --- |
| `admin` | `admin-password` | `admin` | All models, logs, deployment, GPU access. |
| `analyst` | `analyst-password` | `analyst` | Llama, Mistral, embeddings, logs. |
| `viewer` | `viewer-password` | `read_only` | Logs only; no inference access. |

## Example requests

```bash
TOKEN=$(curl -s http://127.0.0.1:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin-password"}' | python -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')

curl http://127.0.0.1:8000/v1/inference \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"model_name":"llama","prompt":"Explain GPU-backed secure AI gateways."}'
```

## Testing

```bash
pytest
```

## Production hardening roadmap

- Replace the in-memory user store with PostgreSQL-backed users and refresh-token rotation.
- Replace in-memory rate limiting with Redis for multi-replica deployments.
- Persist audit events to PostgreSQL and stream high-volume security events to Elasticsearch.
- Add Prometheus metrics for latency histograms, authentication failures, token usage, and GPU utilization.
- Run behind HTTPS/TLS with managed secrets and short-lived signing-key rotation.
- Package with Docker Compose for FastAPI, Redis, PostgreSQL, Prometheus, Grafana, and Triton/NIM services.
- Add Kubernetes manifests using NVIDIA GPU Operator for GPU scheduling.
