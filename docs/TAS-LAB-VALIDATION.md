# TAS Lab interoperability validation

## Purpose

Define a reproducible validation path for this API against NVIDIA Topograph and the TAS Lab topology-aware scheduling scenarios. This document is a test plan, not a claim that the integration has already passed.

## Reference version matrix

The TAS Lab version file supplied for this evaluation declares:

| Component | Version |
| --- | --- |
| kind | v0.32.0 |
| Kubernetes / kindest node | v1.37.0 |
| Kueue | v0.20.0 |
| LeaderWorkerSet | v0.11.1 |
| Chainsaw | v0.2.15 |
| NVIDIA Topograph image | nvcr.io/nvidia/topograph/topograph:v1.3.0 |

Keep these versions together. If any version changes, re-check the Kubernetes Workload/PodGroup APIs and feature gates, Kueue API and feature gates, and LeaderWorkerSet API compatibility as directed by the TAS Lab version file.

## Current implementation boundary

The service currently exposes:

- `GET /v1/topology/instances`
- `items[]` records with `instance_id`, optional `region`, ordered `network_path`, and optional `accelerator_domain`
- `next_cursor` pagination
- API-key authentication through `X-API-Key`

The bundled Mokka inventory is synthetic. It is suitable for deterministic contract and pagination tests only. It is not live Mokka telemetry, a physical GPU fabric, or proof of Topograph ingestion.

The endpoint's compatibility with Topograph v1.3.0 remains unverified until the exact HTTP-provider parameter schema, authentication-header configuration, pagination behavior, and JSON field mapping are tested against that release.

## Mapping hypotheses to verify

The service orders `network_path` from nearest/leaf toward spine and core. The TAS Lab describes Topograph fabric tiers with tier 0 as the nearest switch and higher tier numbers as progressively wider fabric levels.

The expected semantic mapping is therefore:

| EmergentSoft field | Intended Topograph concept | Required verification |
| --- | --- | --- |
| `network_path[0]` | fabric tier 0 / leaf | Confirm HTTP provider maps the field to Graph FabricTiers[0]. |
| `network_path[1]` | fabric tier 1 / spine | Confirm Graph ordering and node label. |
| `network_path[2]` | fabric tier 2 / core, if supported | Confirm target release behavior for additional tiers. |
| `accelerator_domain` | accelerator domain | Confirm Graph domain representation and Kubernetes label key. |
| `instance_id` | compute instance identity | Confirm exact mapping to Kubernetes Node identity or configured node metadata. |
| `region` | region metadata | Confirm whether the target provider/engine consumes it and how. |

Do not infer a successful mapping merely because the API returns these fields. Verify the resulting Topograph Graph and the actual Kubernetes Node labels.

## Validation stages

### Stage 0 — API contract

1. Run `python -m pytest -q`.
2. Run `python -m compileall app tests`.
3. Start the service with non-default API and cursor secrets.
4. Verify missing and incorrect `X-API-Key` values are rejected.
5. Fetch all pages and verify stable, unique instance IDs, no gaps/duplicates, and a terminating `next_cursor: null`.
6. Verify `network_path` ordering is leaf → spine → core.

Acceptance: all API tests pass; inventory provenance is explicitly recorded as synthetic.

### Stage 1 — Topograph v1.3.0 HTTP provider

1. Pin the Topograph image to `nvcr.io/nvidia/topograph/topograph:v1.3.0`.
2. Use the exact HTTP-provider configuration documented for v1.3.0; do not copy guessed property names.
3. Configure the provider to send the `X-API-Key` header without putting the key in a URL or logs.
4. Configure pagination using the provider's documented request and response fields. Confirm that it follows `next_cursor` and terminates correctly.
5. Trigger `POST /v1/generate`, then poll `GET /v1/topology?uid=...`.
6. Capture the resulting Graph JSON and verify instance count, tier ordering, and accelerator-domain representation.

Acceptance: Topograph v1.3.0 successfully ingests the API response and produces the expected Graph. An HTTP 200 from the API alone is not sufficient.

### Stage 2 — Kubernetes labels

1. Configure the Kubernetes engine and Node metadata according to the v1.3.0 configuration reference.
2. Establish an explicit, tested mapping between `instance_id` and Kubernetes Node identity.
3. Verify every expected node receives the appropriate `fabric.topograph.run/tier-N` and accelerator-domain labels.
4. Verify missing or ambiguous identity does not silently attach topology to the wrong node.

Acceptance: captured `kubectl get nodes --show-labels` output matches the Graph and the intended node mapping.

### Stage 3 — TAS Lab scheduling

Use the official TAS Lab harness and run tests serially; scenarios share cluster state and node labels.

Recommended first scenarios:

- **Scenario 01 — Unit in one rack:** proves a gang workload stays within one tier-0 value.
- **Scenario 02 — Node without a label:** proves a node missing the required accelerator-domain label is excluded.
- **Scenario 04 — Constraint-key coverage:** checks tier-0, tier-1, domain, and sub-domain semantics.
- **Scenario 05 — Kueue topology levels:** checks required and preferred locality behavior.

Only run scenarios 06–08 after the base labels and Kueue behavior are stable. Preserve Chainsaw output, node-label snapshots, Topograph Graph output, and scheduler/Kueue conditions as evidence.

Acceptance: the selected scenarios pass using labels produced from the EmergentSoft API, not the TAS Lab test provider or manually injected labels.

## Evidence classification

Report each result using one of these states:

- **API unit-tested:** only the EmergentSoft HTTP service was tested.
- **Helm-rendered:** the chart templates render and lint; no cluster install or external login is implied.
- **Topograph-ingested:** Topograph v1.3.0 successfully generated a Graph from the service.
- **Kubernetes-labeled:** the Kubernetes engine wrote the expected node labels.
- **TAS Lab-passed:** the named Chainsaw scheduling scenario passed using those generated labels.
- **Live infrastructure validated:** the inventory came from an authorized, observed infrastructure source and was validated against the real target environment.

Do not promote a result to a stronger evidence state without its corresponding artifacts.

## External prerequisites and blockers

A full E2E run requires:

- a reachable Topograph v1.3.0 deployment;
- the exact v1.3.0 HTTP-provider configuration and pagination semantics;
- an HTTPS endpoint reachable by Topograph, with a trusted certificate;
- an authorized source of topology data for the target environment;
- a Kubernetes cluster compatible with the TAS Lab version matrix;
- the official TAS Lab source and its setup scripts.

The current repository does not contain the TAS Lab cluster, NVIDIA Topograph image, NetQ credentials, or a live Mokka inventory. Those cannot be represented as completed local tests.
