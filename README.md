# EmergentSoft Topograph HTTP API

**Version:** 0.1.0  
**Status:** Demonstration implementation; live NVIDIA Topograph compatibility is not yet verified.

A read-only FastAPI service exposing normalized infrastructure topology over HTTP. The included Mokka adapter provides deterministic simulated records for repeatable local demonstrations.

## Features

- `GET /v1/topology/instances`
- API-key authentication via `X-API-Key`
- JSON response with `items` and `next_cursor`
- HMAC-authenticated cursor pagination
- Ordered network path (`leaf → spine → core`)
- Region and accelerator-domain metadata
- Replaceable Mokka inventory adapter
- OpenAPI 3.1 at `/openapi.json`
- Dockerfile and automated tests

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export TOPOLOGY_API_TOKEN='local-demo-token'
export TOPOLOGY_CURSOR_SECRET='local-demo-cursor-secret'
uvicorn app.main:app --reload
```

Query the API:

```bash
curl -sS -H 'X-API-Key: local-demo-token' \
  'http://127.0.0.1:8000/v1/topology/instances?limit=2'
```

Use the returned `next_cursor` as the `cursor` query parameter to retrieve subsequent pages.

## Response shape

```json
{
  "items": [
    {
      "instance_id": "gpu-node-001",
      "region": "us-east-1",
      "network_path": ["leaf-01", "spine-01", "core-01"],
      "accelerator_domain": "h100-fabric-a"
    }
  ],
  "next_cursor": "<opaque-cursor-or-null>"
}
```

## Tests

```bash
pytest -q
```

## Topograph integration boundary

The service is designed for evaluation with the generic HTTP topology provider described by the Topograph maintainers. The exact provider configuration, response-field mapping, pagination behavior, and Kubernetes metadata mapping must be checked against the published documentation and the specific Topograph release under test.

This scaffold does **not** claim successful live integration with NVIDIA Topograph. The included Mokka data is simulated. Kubernetes node identity/labels, live infrastructure observation, TLS deployment, and end-to-end ingestion remain validation tasks.

## Security notes

- The endpoint is read-only.
- API-key comparison uses constant-time comparison.
- Cursor signatures provide integrity, not encryption.
- Set independent high-entropy secrets outside local demos.
- Deploy behind TLS and add rate limiting/observability before shared or production use.
- Never commit production credentials.

## License

Apache-2.0. See [LICENSE](LICENSE).
