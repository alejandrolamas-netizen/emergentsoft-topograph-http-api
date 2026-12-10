# Kubernetes Node-to-instance mapping

## Status

This document defines an implementation contract for a future Kubernetes adapter. The repository does not connect to a Kubernetes API, read a cluster, or claim a validated mapping to a particular Topograph release.

Do not add kubeconfig files, service-account tokens, cluster certificates, or production inventory to this repository. A live adapter must use an explicitly authorized, least-privilege identity and must be tested against the target cluster and Topograph release.

## First decision: what is an instance?

The API's `instance_id` identifies one Topograph inventory instance. A Kubernetes Node identifies a host, not necessarily one GPU or one accelerator instance.

- **One Node = one Topograph instance:** `metadata.name` can be used as the stable `instance_id`, provided the operator confirms that this matches the intended inventory semantics.
- **One Node = multiple GPUs/accelerators:** do not emit one record per Node and pretend it represents each GPU. The adapter needs an authoritative per-device inventory (for example, a device-plugin or vendor inventory source) and a stable device identifier.
- **MIG or partitioned accelerators:** the target granularity must be agreed before mapping. A physical GPU, MIG device, and Kubernetes allocatable resource are not interchangeable identities.

The adapter must fail closed when it cannot determine the required identity. It must not synthesize device IDs from array positions or ephemeral discovery order.

## Proposed mapping contract

| Source | Target field | Rule |
|---|---|---|
| Kubernetes Node identity | `instance_id` | Use Node name only after confirming one-Node/one-instance semantics; otherwise use an authoritative device ID. |
| Operator-approved location label | `region` | Optional. Configure the exact label key per cluster; do not assume a universal key. |
| Operator-approved topology source | `network_path` | Ordered list from leaf to spine to core. Do not derive switch hierarchy from arbitrary label names. |
| Authoritative accelerator/fabric inventory | `accelerator_domain` | Optional. Populate only when the source defines the domain meaning. |

Node labels and annotations are configuration inputs, not a universal schema. The adapter configuration must name the exact keys and document their owner, allowed values, and update process. No label or annotation convention is assumed by this repository.

## Minimum Node data required

A read-only adapter should request only the fields needed for the mapping:

- `metadata.name` and `metadata.uid` for Node identity and lifecycle tracking;
- only the explicitly configured labels or annotations;
- no Pod, Secret, or workload data unless a separately reviewed requirement makes it necessary.

The Kubernetes identity used by the adapter should have read-only access to Nodes and should not have permission to read Secrets, create workloads, or modify cluster resources.

## Example input (illustrative only)

The following is a shape example, not a claim that these labels exist in any cluster:

```json
{
  "metadata": {
    "name": "worker-gpu-01",
    "uid": "00000000-0000-0000-0000-000000000001",
    "labels": {
      "example.org/site": "lab-a",
      "example.org/fabric-domain": "fabric-a"
    },
    "annotations": {
      "example.org/network-path": "leaf-01,spine-01,core-01"
    }
  }
}
```

If the operator explicitly configures those illustrative keys and confirms the values' semantics, a one-Node/one-instance mapping could produce:

```json
{
  "instance_id": "worker-gpu-01",
  "region": "lab-a",
  "network_path": ["leaf-01", "spine-01", "core-01"],
  "accelerator_domain": "fabric-a"
}
```

This output is not valid evidence of real topology until the values are sourced from the actual environment and independently checked.

## Validation gates before implementation

1. Confirm the intended inventory unit: Node, physical GPU, MIG device, or another accelerator instance.
2. Identify the authoritative source for device identity and fabric connectivity.
3. Agree exact label/annotation keys and ownership with the cluster operator.
4. Verify that `network_path` is leaf-to-spine-to-core and contains stable switch identifiers.
5. Define behavior for missing values, duplicate IDs, Node replacement, and topology changes.
6. Test against a sanitized sample from an authorized environment.
7. Only then implement the adapter and run end-to-end discovery against the specific Topograph release.

Until these gates are met, the current synthetic Mokka fixture remains the only data source in this repository.
