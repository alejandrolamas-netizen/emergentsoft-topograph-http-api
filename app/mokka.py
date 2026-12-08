from app.models import TopologyItem


def load_mokka_inventory() -> list[TopologyItem]:
    """Return deterministic simulated inventory for local demonstrations.

    Replace this adapter with observed Mokka inventory before claiming live
    infrastructure integration. The records below are synthetic.
    """
    return [
        TopologyItem(
            instance_id="gpu-node-001",
            region="us-east-1",
            network_path=["leaf-01", "spine-01", "core-01"],
            accelerator_domain="h100-fabric-a",
        ),
        TopologyItem(
            instance_id="gpu-node-002",
            region="us-east-1",
            network_path=["leaf-01", "spine-01", "core-01"],
            accelerator_domain="h100-fabric-a",
        ),
        TopologyItem(
            instance_id="gpu-node-003",
            region="us-west-2",
            network_path=["leaf-02", "spine-02", "core-02"],
            accelerator_domain="h200-fabric-b",
        ),
        TopologyItem(
            instance_id="gpu-node-004",
            region="us-west-2",
            network_path=["leaf-03", "spine-02", "core-02"],
            accelerator_domain="h200-fabric-b",
        ),
        TopologyItem(
            instance_id="gpu-node-005",
            region="eu-west-1",
            network_path=["leaf-04", "spine-03", "core-03"],
            accelerator_domain="a100-fabric-c",
        ),
    ]
