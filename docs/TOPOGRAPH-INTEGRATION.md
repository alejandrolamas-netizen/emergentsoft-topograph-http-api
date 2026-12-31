# Topograph integration notes

## Objective

Expose a provider-neutral HTTP topology endpoint for NVIDIA Topograph's generic HTTP provider. The provider is merged upstream as PR [#706](https://github.com/dsx-ai-factory/topograph/pull/706). Its current configuration reference is [HTTP API Topology Provider](https://github.com/dsx-ai-factory/topograph/blob/main/docs/providers/http.md).

## Endpoint and response

`GET /v1/topology/instances`

The service response matches the provider's default parser contract:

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

The HTTP provider's default parser expects `items`, `instance_id`, `network_path`, optional `accelerator_domain`, optional `region`, and `next_cursor`. No field-mapping parser is required for this response shape.

Each item has a stable, non-empty `instance_id`. At least one of `network_path` or `accelerator_domain` must be present. Switch identifiers are ordered from the nearest/leaf switch toward spine and core. The provider maps the first switch to fabric tier 0, the next to tier 1, and so on.

## Exact HTTP provider configuration

For Topograph releases that include the merged HTTP provider contract documented above, the following is the intended Kubernetes configuration:

```yaml
provider:
  name: http
  params:
    request:
      url: https://<trusted-host>/v1/topology/instances
    auth:
      type: apiKey
      headerName: X-API-Key
    pagination:
      mode: cursor
      cursorParam: cursor
engine:
  name: k8s
config:
  credentialsSecret: emergentsoft-topology-credentials
  nodeMetadata:
    instanceID:
      type: label
      key: emergentsoft.io/instance-id
    region:
      type: label
      key: topology.kubernetes.io/region
nodeDataBroker:
  enabled: false
```

Create the Secret from a local `credentials.yaml` file containing only:

```yaml
apiKey: <TOPOLOGY_API_TOKEN>
```

For example:

```bash
kubectl create secret generic emergentsoft-topology-credentials \
  --from-file=credentials.yaml=./credentials.yaml \
  --namespace topograph
```

The credential key must be `apiKey`; Topograph sends it in the `X-API-Key` header. Do not put the token in Helm values, static headers, URLs, or source control.

The API's `cursor` query parameter and `next_cursor` response field match the HTTP provider's default cursor pagination. No `sizeParam` is necessary: the API defaults to 100 records per page, matching Topograph's default `pageSize` of 100.

The Node Data Broker must be disabled for this provider. The Kubernetes engine reads instance identity and region from existing node labels/annotations configured with `nodeMetadata`. The value of `emergentsoft.io/instance-id` must exactly match an API `instance_id`; the region label must exactly match the API record's `region`.

## Authentication and pagination

- Authentication: API key in `X-API-Key` header.
- Topograph credentials file: flat YAML map with `apiKey`.
- Query parameter `limit`: integer from 1 to 500; defaults to 100.
- Query parameter `cursor`: opaque HMAC-signed cursor returned by the previous page.
- `next_cursor: null` indicates the inventory is exhausted.
- Set independent high-entropy values for `TOPOLOGY_API_TOKEN` and `TOPOLOGY_CURSOR_SECRET`.

Topograph's cursor mode omits the cursor on the first request, passes the returned `next_cursor` on subsequent requests, and stops when it is missing, null, or empty.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export TOPOLOGY_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export TOPOLOGY_CURSOR_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --reload
```

The included `examples/mokka-topology.json` is synthetic demonstration data. It is not a live Mokka inventory, not observed GPU-fabric telemetry, and not evidence of an NVIDIA production integration.

## Kubernetes identity and topology labels

Before discovery, each Kubernetes node that should receive topology must have the configured instance-ID label and region label. The identity value must match exactly; Topograph does not infer a mapping from an arbitrary cloud instance ID to a Kubernetes node name.

The provider's `network_path` describes fabric switches only, not the compute node itself. For example:

- `network_path[0]` → `fabric.topograph.run/tier-0` (closest switch / leaf)
- `network_path[1]` → `fabric.topograph.run/tier-1` (next switch / spine)
- `network_path[2]` → `fabric.topograph.run/tier-2` (next switch / core, if present)
- `accelerator_domain` → accelerator-domain label produced by Topograph

The Kubernetes engine's actual label output must be inspected; do not assume that a successful HTTP request proves the expected node labels were written.

## Validation plan

1. Run `python -m pytest -q` and `python -m compileall app tests`.
2. Start the API with non-default secrets.
3. Verify missing and invalid API keys are rejected.
4. Fetch every page and verify no missing or duplicate instance IDs.
5. Verify switch path ordering (leaf → spine → core).
6. Deploy behind HTTPS with a certificate trusted by the Topograph server; redirects are not followed.
7. Install the matching Topograph release with the configuration above.
8. Verify the Graph output contains the expected instances, switch paths, and accelerator domains.
9. Verify the Kubernetes Node labels and instance identity mapping.
10. Run TAS Lab Chainsaw scenarios serially, using labels generated by Topograph from this API.
11. Replace the fixture adapter with an authorized, observed Mokka inventory source before claiming live infrastructure validation.

## Evidence boundary

Local unit tests validate this HTTP service only. Helm lint/render validates chart templates, not a live NetQ login or Topograph installation. The fixture is **simulated**. Successful Topograph Graph generation, Kubernetes labeling, and TAS Lab scheduling must each be demonstrated independently. Do not claim live Mokka telemetry, NVIDIA certification, or production integration until an observed source is connected and independently validated.
