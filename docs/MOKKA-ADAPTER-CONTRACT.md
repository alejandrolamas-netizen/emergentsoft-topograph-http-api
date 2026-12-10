# Mokka inventory adapter contract

## Current status

The repository currently uses a deterministic JSON fixture containing synthetic Mokka-oriented records. It does not call a Mokka API, connect to a Mokka cluster, collect GPU telemetry, or observe a live NVIDIA fabric.

This document defines the boundary a future authorized source adapter must satisfy. It intentionally does not invent a Mokka endpoint, authentication scheme, SDK, or payload format.

## Provider interface

The HTTP API consumes a small read-only Python interface:

```python
class InventoryProvider(Protocol):
    def list_instances(self) -> list[TopologyItem]:
        """Return a complete, normalized inventory snapshot."""
```

The current `MokkaFixtureInventoryProvider` implements this contract by reading `examples/mokka-topology.json`. A future live provider should implement the same method and return the same normalized `TopologyItem` model. The FastAPI route, authentication, response format, and cursor logic should not need to know which provider supplied the records.

## Normalized record

Each source record must normalize to:

| Field | Required | Semantics |
|---|---|---|
| `instance_id` | Yes | Stable identity for the inventory unit agreed with the operator. |
| `region` | No | Operator-defined location or region identifier. |
| `network_path` | At least one topology signal required | Ordered switch IDs from leaf toward spine and core. |
| `accelerator_domain` | At least one topology signal required | Authoritative accelerator/fabric domain identifier. |

At least one of `network_path` or `accelerator_domain` must be populated. IDs must be stable and non-empty. Duplicate `instance_id` values must be rejected rather than silently collapsed.

The inventory unit must be explicit: host/Node, physical GPU, MIG device, or another accelerator instance. A host identifier must not be reused as if it uniquely identified multiple GPUs.

## Source adapter responsibilities

When an authorized Mokka source is available, its provider must:

1. Use only a documented API, export, or supported interface supplied or approved by the environment owner.
2. Authenticate using an approved, least-privilege mechanism; keep secrets outside source control.
3. Read only the inventory and topology fields required for this contract.
4. Normalize source-specific identifiers and topology into `TopologyItem`.
5. Preserve leaf-to-spine-to-core ordering; never infer hierarchy from arbitrary names.
6. Detect incomplete responses, duplicate IDs, malformed records, and source pagination failures.
7. Return a complete inventory snapshot or fail explicitly. It must not return a silently truncated partial inventory.
8. Preserve a source revision, generation, or snapshot token when the source exposes one; document its semantics.
9. Avoid logging credentials or sensitive environment metadata.

If the source API is paginated, the provider must follow its documented continuation mechanism and detect source-side snapshot changes where possible. It must not confuse the adapter's HTTP cursor with an upstream Mokka cursor.

## Error behavior

The provider should raise explicit exceptions for unavailable sources, authentication failures, malformed payloads, incomplete pagination, and inconsistent snapshots. The API layer should translate these into safe HTTP responses without exposing credentials, tokens, internal hostnames, or raw upstream payloads.

Do not convert an upstream failure into an empty inventory: an empty, valid inventory and a failed inventory read are different states.

## Acceptance tests for a future live provider

A live implementation is not ready until it passes all of the following with an approved, sanitized test source:

- stable identity across repeated reads;
- correct inventory-unit semantics;
- no duplicate instance IDs;
- complete source pagination;
- valid topology field mapping;
- leaf-to-spine-to-core ordering;
- explicit failure on incomplete or malformed source data;
- no secret leakage in logs or HTTP error bodies;
- deterministic behavior when the source snapshot changes;
- successful Topograph discovery against the specific release under test.

## Free development path

Until a source owner provides documented access, use only the local fixture and GitHub Actions within its free allowance. No cloud service, hosted database, paid API, cluster, or deployment is required to develop and test this provider boundary.

## Evidence boundary

Passing the fixture tests proves the provider contract and local normalization behavior only. It does not prove Mokka connectivity, live GPU inventory, NVIDIA telemetry, or Topograph end-to-end ingestion.
