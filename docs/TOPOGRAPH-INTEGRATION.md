# Topograph integration notes

## Objective

Expose a provider-neutral HTTP topology endpoint for evaluation with the generic HTTP-based topology provider merged into Topograph in [PR #706](https://github.com/dsx-ai-factory/topograph/pull/706).

## Endpoint and response

`GET /v1/topology/instances`

The response follows the default parser implemented by Topograph's HTTP provider:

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

Each item has a stable, non-empty `instance_id`. At least one of `network_path` or `accelerator_domain` must be present. Switch identifiers are ordered from the nearest/leaf switch toward spine and core. The Topograph parser maps these fields directly; it does not reverse, flatten, or infer paths.

## Inventory provider boundary

The API depends on the read-only `InventoryProvider.list_instances()` contract. The current `MokkaFixtureInventoryProvider` reads synthetic JSON from `examples/mokka-topology.json`; it is not a live Mokka connector.

A future source adapter must return a complete, normalized `list[TopologyItem]` snapshot or fail explicitly. It must not silently convert upstream errors or incomplete pagination into an empty/partial inventory. No Mokka endpoint, auth mechanism, or payload schema is assumed. See [MOKKA-ADAPTER-CONTRACT.md](MOKKA-ADAPTER-CONTRACT.md).

## Authentication and pagination

- Authentication: API key in `X-API-Key` header.
- Topograph authentication type: `apiKey`, with `headerName: X-API-Key` and credential key `apiKey`.
- Query parameter `limit`: integer from 1 to 500; defaults to 100.
- Query parameter `cursor`: opaque HMAC-signed cursor returned by the previous page.
- `next_cursor: null` indicates the inventory is exhausted.
- Cursors are bound to a SHA-256 fingerprint of the exact ordered inventory. If the inventory changes between requests, the API returns HTTP 400 and the client must restart from the first page.
- Set independent high-entropy values for `TOPOLOGY_API_TOKEN` and `TOPOLOGY_CURSOR_SECRET`. The Topograph `apiKey` credential must equal `TOPOLOGY_API_TOKEN`.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export TOPOLOGY_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export TOPOLOGY_CURSOR_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --reload
```

The local command above serves HTTP for local API unit tests. It is not suitable as the Topograph upstream endpoint: the generic HTTP provider rejects plain HTTP and requires HTTPS with a certificate trusted by the Topograph host. Do not use a public or production Topograph endpoint until trusted HTTPS is configured.

The included `examples/mokka-topology.json` is synthetic demonstration data. It is not a live Mokka inventory, not observed GPU-fabric telemetry, and not evidence of an NVIDIA production integration.

## Topograph client configuration

The following example is aligned with the HTTP provider configuration reference in the [Topograph repository](https://github.com/dsx-ai-factory/topograph/blob/main/docs/providers/http.md). It is a configuration template, not evidence that a running Topograph instance has consumed this API.

- [Topograph server configuration template](../examples/topograph-http-config.yaml.example)
- [Credential file template](../examples/topograph-credentials.yaml.example)
- [Deterministic node request](../examples/topograph-nodes-request.json)

The configuration uses:
- `provider.name: http`
- `auth.type: apiKey` and `auth.headerName: X-API-Key`
- `pagination.mode: cursor`, `sizeParam: limit`, and `cursorParam: cursor`
- `engine.name: graph` to validate ingestion without requiring a Kubernetes cluster
- `pageSize: 2` so the three-record fixture exercises a multi-page discovery

For a direct discovery test, start Topograph with the example server configuration and submit the node request to `POST /v1/generate`. The request contains only `nodes`, so Topograph uses the provider, credentials, and engine from its server configuration. Retrieve the resulting topology using the UID returned by Topograph at `GET /v1/topology?uid=<UID>`. The graph output should contain the three requested instances and their closest-first fabric paths.

The endpoint URL in the Topograph configuration must be an absolute HTTPS URL with a trusted certificate, no redirect, and no query string. Keep the actual API key in the external credentials file; never commit it to this repository.

## Kubernetes mapping

The graph-engine test above validates the HTTP provider without a Kubernetes cluster. Kubernetes integration is a separate step.

This service does not query Kubernetes. A Kubernetes Node is a host identity and is not automatically equivalent to one GPU/accelerator instance. Before implementing an adapter, confirm whether the intended inventory unit is a Node, physical GPU, MIG device, or another accelerator instance.

For Kubernetes, Topograph's HTTP provider documentation specifies reading instance IDs from existing Node labels or annotations through `nodeMetadata`, and disabling the Node Data Broker for this provider. The instance ID exposed by this API must match the metadata value exactly. For a one-Node/one-instance environment, an operator-approved Node name may be used as `instance_id`. For multiple devices per Node, obtain stable per-device identity from an authoritative inventory source; do not duplicate the Node name or generate IDs from discovery order.

The adapter should use read-only Node access, request only the required metadata, and never read Kubernetes Secrets. See [KUBERNETES-MAPPING.md](KUBERNETES-MAPPING.md) for the proposed mapping contract and validation gates.

## Validation plan

1. Run `python -m pytest -q` and `python -m compileall app tests`.
2. Start the API with non-default secrets.
3. Verify missing and invalid API keys are rejected.
4. Fetch every page and verify no missing or duplicate instance IDs.
5. Change the inventory between pages and verify the old cursor is rejected.
6. Verify switch path ordering (leaf → spine → core).
7. Confirm the intended Kubernetes inventory unit and authoritative identity source.
8. Deploy the API behind trusted HTTPS without redirects, using a free environment only if available.
9. Start Topograph with the example HTTP provider configuration.
10. Submit the deterministic node request and verify that Topograph ingests the expected three instances and paths.
11. Replace the fixture provider with an authorized, observed Mokka inventory source.
12. Add and test Kubernetes identity/labels against a sanitized sample.

## Evidence boundary

GitHub Actions passing on this repository validates the Python service and its fixture-provider tests. It does not prove live Mokka telemetry, Kubernetes mapping, trusted HTTPS deployment, or successful ingestion by NVIDIA Topograph. The Topograph configuration and request examples document the integration path; report the fixture as **simulated** until an end-to-end run against a trusted HTTPS endpoint and an observed source is independently completed.
