import json
from pathlib import Path

from app.main import app, get_inventory
from app.models import TopologyItem


FIXTURE = (
    Path(__file__).resolve().parent.parent
    / "examples"
    / "mixed-depth-topology.json"
)


def test_mixed_depth_fixture_has_shared_root_path():
    records = [TopologyItem.model_validate(row) for row in json.loads(FIXTURE.read_text())]
    paths = {item.instance_id: item.network_path for item in records}

    # The API contract is closest-switch-first. The shorter path is a suffix
    # of the deeper path: both paths agree on the route from nn-3 to the root.
    assert paths["gpu-direct-001"] == ["nn-3", "nn-2", "nn-1"]
    assert paths["gpu-deep-001"] == ["nn-4", "nn-3", "nn-2", "nn-1"]
    assert paths["gpu-deep-001"][1:] == paths["gpu-direct-001"]


def test_api_preserves_mixed_depth_paths(client, auth_headers):
    records = [
        TopologyItem.model_validate(row)
        for row in json.loads(FIXTURE.read_text(encoding="utf-8"))
    ]
    app.dependency_overrides[get_inventory] = lambda: records
    try:
        response = client.get(
            "/v1/topology/instances",
            headers=auth_headers,
            params={"limit": 10},
        )
    finally:
        app.dependency_overrides.pop(get_inventory, None)

    assert response.status_code == 200
    body = response.json()
    assert [item["instance_id"] for item in body["items"]] == [
        "gpu-direct-001",
        "gpu-direct-002",
        "gpu-deep-001",
        "gpu-deep-002",
    ]
    assert body["items"][0]["network_path"] == ["nn-3", "nn-2", "nn-1"]
    assert body["items"][2]["network_path"] == ["nn-4", "nn-3", "nn-2", "nn-1"]
    assert body["next_cursor"] is None
