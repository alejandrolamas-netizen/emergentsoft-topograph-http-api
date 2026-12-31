# EmergentSoft Topograph HTTP API

**Version:** 0.2.0  
**Status:** Server-side demonstration implementation; live NVIDIA Topograph ingestion has not yet been verified.

A read-only FastAPI service implementing the response shape for Topograph's generic HTTP topology provider. The Mokka-oriented fixture is synthetic and repeatable; it is not live infrastructure telemetry.

## Implemented

- `GET /v1/topology/instances` with `items` and `next_cursor`
- Topograph topology fields: `instance_id`, `region`, `network_path`, `accelerator_domain`
- Validation of non-empty IDs, unique inventory IDs, non-empty switch IDs, and topology signal presence
- HMAC-authenticated opaque cursor pagination
- API-key authentication via configurable `X-API-Key` header
- Fixture-driven Mokka simulation
- OpenAPI 3.1 at `/openapi.json`
- Dockerfile and GitHub Actions test workflow
- Separate NetQ credential preflight Helm chart under `deploy/netq-preflight`

## Quick start

Requirements: Python 3.12+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export TOPOLOGY_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export TOPOLOGY_CURSOR_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --reload
```

Query the API:

```bash
curl -sS -H "X-API-Key: $TOPOLOGY_API_TOKEN" \
  "http://127.0.0.1:8000/v1/topology/instances" | python -m json.tool
```

For pagination, request a smaller page and pass the returned cursor:

```bash
curl -sS -H "X-API-Key: $TOPOLOGY_API_TOKEN" \
  "http://127.0.0.1:8000/v1/topology/instances?limit=1"
```

## Response shape

```json
{
  "items": [
    {
      "instance_id": "mokka-gpu-001",
      "region": "mokka-simulated-lab",
      "network_path": ["mokka-leaf-01", "mokka-spine-01", "mokka-core-01"],
      "accelerator_domain": "mokka-nvlink-domain-a"
    }
  ],
  "next_cursor": null
}
```

## Tests

```bash
python -m pytest -q
python -m compileall app tests
helm lint deploy/netq-preflight --set-string provider.params.apiUrl=https://netq.example.invalid
helm template netq-preflight deploy/netq-preflight --namespace topograph \
  --set-string provider.params.apiUrl=https://netq.example.invalid
```

GitHub Actions runs the Python test suite and Helm lint/render checks.

## Topograph integration boundary

Configure the generic HTTP provider to call the deployed HTTPS endpoint, with API-key authentication mapped to the `X-API-Key` header. The exact provider configuration keys must match the Topograph release being tested.

The fixture is **simulated**. A live Mokka adapter, trusted HTTPS deployment, Kubernetes Node identity mapping, and successful end-to-end Topograph discovery remain separate validation milestones. This repository does not claim NVIDIA certification or production integration.

See [docs/TOPOGRAPH-INTEGRATION.md](docs/TOPOGRAPH-INTEGRATION.md) for the integration notes and [docs/TAS-LAB-VALIDATION.md](docs/TAS-LAB-VALIDATION.md) for the version-pinned interoperability test plan.

## Security

- No built-in default API credentials: both `TOPOLOGY_API_TOKEN` and `TOPOLOGY_CURSOR_SECRET` must be configured.
- Cursor signatures provide integrity, not encryption.
- Keep credentials outside source control.
- Deploy behind TLS with a trusted certificate, access controls, rate limiting, and observability before shared use.

## License

Apache-2.0. See [LICENSE](LICENSE).
