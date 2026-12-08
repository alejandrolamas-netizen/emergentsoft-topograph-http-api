# Topograph integration notes

## Objective

Expose a provider-neutral HTTP topology endpoint for evaluation with the generic HTTP-based topology provider announced by the Topograph maintainers.

## Endpoint

`GET /v1/topology/instances`

Headers:
- `X-API-Key: <credential>`
- Optional `X-Topology-Provenance: simulated` (caller-supplied metadata only)

Query parameters:
- `limit`: integer from 1 to 500; defaults to 100
- `cursor`: opaque signed cursor returned by the previous page

Response:
- `items`: array of topology records
- `next_cursor`: opaque string or `null`

Topology fields:
- `instance_id`: stable instance identifier
- `region`: optional region
- `network_path`: ordered switch path, leaf to spine to core
- `accelerator_domain`: optional accelerator/fabric grouping

## Generic provider mapping

Intended mapping (not a validated release-specific YAML configuration):
- URL: `https://<trusted-host>/v1/topology/instances`
- Authentication: API key
- Header name: `X-API-Key`
- Credential value: `TOPOLOGY_API_TOKEN`

Copy the exact configuration property names from the generic provider documentation for the Topograph release being tested.

## Kubernetes mapping

This scaffold does not query Kubernetes. A production adapter must define and test how `instance_id` maps to Kubernetes Node names/UIDs and which labels or annotations the target Topograph release consumes.

## Validation plan

1. Run the API with non-default secrets.
2. Verify missing and invalid API keys are rejected.
3. Fetch every page and verify no missing or duplicate instance IDs.
4. Verify switch path ordering (leaf → spine → core).
5. Configure the generic HTTP provider using release-specific documentation.
6. Verify Topograph ingests the expected instances and path.
7. Replace simulated Mokka inventory with observed infrastructure data.
8. Add Kubernetes identity/labels and repeat end-to-end tests.

## Evidence boundary

Local tests validate this service only. They do not prove live Mokka telemetry, Kubernetes mapping, HTTPS deployment, or successful ingestion by NVIDIA Topograph.
