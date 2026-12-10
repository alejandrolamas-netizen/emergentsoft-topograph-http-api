# EmergentSoft Topograph HTTP API

**Version:** 0.3.0  
**Status:** Server-side demonstration implementation; live NVIDIA Topograph ingestion has not yet been verified.

A read-only FastAPI service implementing the response shape for Topograph's generic HTTP topology provider. The Mokka-oriented fixture is synthetic and repeatable; it is not live infrastructure telemetry.

## Implemented

- `GET /v1/topology/instances` with `items` and `next_cursor`
- Topograph topology fields: `instance_id`, `region`, `network_path`, `accelerator_domain`
- Validation of non-empty IDs, unique inventory IDs, non-empty switch IDs, and topology signal presence
- HMAC-authenticated opaque cursor pagination bound to an ordered inventory snapshot
- Explicit rejection when the inventory changes between pagination requests
- API-key authentication via configurable `X-API-Key` header
- A provider interface separating inventory acquisition from the HTTP API
- Fixture-driven Mokka simulation (synthetic JSON only)
- OpenAPI 3.1 at `/openapi.json`
- Dockerfile and GitHub Actions test workflow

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

A cursor is valid only for the exact ordered inventory snapshot from which it was issued. If inventory changes before the next page is requested, the API returns HTTP 400 and instructs the caller to restart pagination. This prevents silent omissions or duplicates caused by offset pagination over a moving inventory.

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
```

## Topograph integration boundary

Configure the generic HTTP provider to call the deployed HTTPS endpoint, with API-key authentication mapped to the `X-API-Key` header. The exact provider configuration keys must match the Topograph release being tested.

The fixture is **simulated**. The new provider interface separates inventory acquisition from the HTTP route, but a live Mokka source, trusted HTTPS deployment, Kubernetes identity mapping, and successful end-to-end Topograph discovery remain separate validation milestones. This repository does not claim NVIDIA certification or production integration.

See [docs/TOPOGRAPH-INTEGRATION.md](docs/TOPOGRAPH-INTEGRATION.md), [docs/KUBERNETES-MAPPING.md](docs/KUBERNETES-MAPPING.md), and [docs/MOKKA-ADAPTER-CONTRACT.md](docs/MOKKA-ADAPTER-CONTRACT.md).

## Security

- No built-in default API credentials: both `TOPOLOGY_API_TOKEN` and `TOPOLOGY_CURSOR_SECRET` must be configured.
- Cursor signatures provide integrity, not encryption.
- Cursor snapshots are digests, not retained server-side snapshots; a changed inventory requires pagination to restart.
- Keep credentials outside source control.
- Deploy behind TLS with a trusted certificate, access controls, rate limiting, and observability before shared use.

## License

Apache-2.0. See [LICENSE](LICENSE).
