# Topograph integration notes

## Objective

Expose a provider-neutral HTTP topology endpoint for evaluation with the generic HTTP-based topology provider merged into Topograph.

## Endpoint and response

`GET /v1/topology/instances`

The path is configurable in the Topograph provider. The response follows the generic HTTP provider shape:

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

Each item has a stable, non-empty `instance_id`. At least one of `network_path` or `accelerator_domain` must be present. Switch identifiers are ordered from the nearest/leaf switch toward spine and core.

## Inventory provider boundary

The API depends on the read-only `InventoryProvider.list_instances()` contract. The current `MokkaFixtureInventoryProvider` reads synthetic JSON from `examples/mokka-topology.json`; it is not a live Mokka connector.

A future source adapter must return a complete, normalized `list[TopologyItem]` snapshot or fail explicitly. It must not silently convert upstream errors or incomplete pagination into an empty/partial inventory. No Mokka endpoint, auth mechanism, or payload schema is assumed. See [MOKKA-ADAPTER-CONTRACT.md](MOKKA-ADAPTER-CONTRACT.md).

## Authentication and pagination

- Authentication: API key in `X-API-Key` header (configure the generic provider's API-key header accordingly).
- Query parameter `limit`: integer from 1 to 500; defaults to 100.
- Query parameter `cursor`: opaque HMAC-signed cursor returned by the previous page.
- `next_cursor: null` indicates the inventory is exhausted.
- Cursors are bound to a SHA-256 fingerprint of the exact ordered inventory. If the inventory changes between requests, the API returns HTTP 400 and the client must restart from the first page.
- Set independent high-entropy values for `TOPOLOGY_API_TOKEN` and `TOPOLOGY_CURSOR_SECRET`.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
export TOPOLOGY_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export TOPOLOGY_CURSOR_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --reload
```

The included `examples/mokka-topology.json` is synthetic demonstration data. It is not a live Mokka inventory, not observed GPU-fabric telemetry, and not evidence of an NVIDIA production integration.

## Generic provider mapping

Intended mapping (not a validated release-specific YAML configuration):

- URL: `https://<trusted-host>/v1/topology/instances`
- Authentication: API key
- Header name: `X-API-Key`
- Credential value: `TOPOLOGY_API_TOKEN`

Use the exact property names and authentication configuration documented for the Topograph release under test. The endpoint must be exposed over HTTPS with a trusted certificate and must not rely on redirects.

## Kubernetes mapping

This service does not query Kubernetes. A Kubernetes Node is a host identity and is not automatically equivalent to one GPU/accelerator instance. Before implementing an adapter, confirm whether the intended inventory unit is a Node, physical GPU, MIG device, or another accelerator instance.

For a one-Node/one-instance environment, an operator-approved Node name may be used as `instance_id`. For multiple devices per Node, obtain stable per-device identity from an authoritative inventory source; do not duplicate the Node name or generate IDs from discovery order. Configure exact label/annotation keys explicitly rather than assuming a universal convention.

The adapter should use read-only Node access, request only the required metadata, and never read Kubernetes Secrets. See [KUBERNETES-MAPPING.md](KUBERNETES-MAPPING.md) for the proposed mapping contract and validation gates.

## Validation plan

1. Run `python -m pytest -q` and `python -m compileall app tests`.
2. Start the API with non-default secrets.
3. Verify missing and invalid API keys are rejected.
4. Fetch every page and verify no missing or duplicate instance IDs.
5. Change the inventory between pages and verify the old cursor is rejected.
6. Verify switch path ordering (leaf → spine → core).
7. Confirm the intended Kubernetes inventory unit and authoritative identity source.
8. Deploy behind HTTPS without redirects (only when an authorized free environment is available).
9. Configure Topograph's generic HTTP provider using release-specific documentation.
10. Run a discovery and verify Topograph ingests the expected instances and paths.
11. Replace the fixture provider with an authorized, observed Mokka inventory source.
12. Add and test Kubernetes identity/labels against a sanitized sample.

## Evidence boundary

Local unit tests validate this HTTP service and its fixture provider only. They do not prove live Mokka telemetry, Kubernetes mapping, HTTPS deployment, or successful ingestion by NVIDIA Topograph. Report the fixture as **simulated** until an observed source is connected and independently validated.
