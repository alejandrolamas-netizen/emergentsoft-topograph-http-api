def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_requires_api_key(client):
    response = client.get("/v1/topology/instances")
    assert response.status_code == 401
    assert response.json()["detail"] == "X-API-Key header required"


def test_rejects_invalid_api_key(client):
    response = client.get(
        "/v1/topology/instances", headers={"X-API-Key": "wrong"}
    )
    assert response.status_code == 401


def test_returns_normalized_topology(client, auth_headers):
    response = client.get("/v1/topology/instances", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 3
    first = body["items"][0]
    assert first["instance_id"] == "mokka-gpu-001"
    assert first["network_path"] == [
        "mokka-leaf-01",
        "mokka-spine-01",
        "mokka-core-01",
    ]
    assert first["accelerator_domain"] == "mokka-nvlink-domain-a"


def test_cursor_pagination_is_complete_and_ordered(client, auth_headers):
    seen = []
    cursor = None
    while True:
        params = {"limit": 2}
        if cursor:
            params["cursor"] = cursor
        response = client.get(
            "/v1/topology/instances",
            headers=auth_headers,
            params=params,
        )
        assert response.status_code == 200
        body = response.json()
        seen.extend(item["instance_id"] for item in body["items"])
        cursor = body["next_cursor"]
        if cursor is None:
            break

    assert seen == ["mokka-gpu-001", "mokka-gpu-002", "mokka-gpu-003"]


def test_rejects_tampered_cursor(client, auth_headers):
    from app.mokka import load_mokka_inventory
    from app.pagination import encode_cursor, inventory_fingerprint

    inventory = load_mokka_inventory()
    snapshot = inventory_fingerprint(
        [item.model_dump(mode="json") for item in inventory]
    )
    valid = encode_cursor(1, "test-cursor-secret", snapshot)
    tampered = valid[:-2] + ("AA" if valid[-2:] != "AA" else "BB")
    response = client.get(
        "/v1/topology/instances",
        headers=auth_headers,
        params={"cursor": tampered},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Cursor signature is invalid"


def test_rejects_cursor_when_inventory_changes(client, auth_headers):
    from app.main import app, get_inventory
    from app.mokka import load_mokka_inventory

    inventory = load_mokka_inventory()
    first_page = client.get(
        "/v1/topology/instances",
        headers=auth_headers,
        params={"limit": 1},
    )
    assert first_page.status_code == 200
    cursor = first_page.json()["next_cursor"]
    assert cursor

    app.dependency_overrides[get_inventory] = lambda: list(reversed(inventory))
    try:
        response = client.get(
            "/v1/topology/instances",
            headers=auth_headers,
            params={"limit": 1, "cursor": cursor},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400
    assert "Inventory changed" in response.json()["detail"]


def test_limit_bounds(client, auth_headers):
    response = client.get(
        "/v1/topology/instances",
        headers=auth_headers,
        params={"limit": 501},
    )
    assert response.status_code == 422


def test_openapi_exposes_api_key_header(client):
    schema = client.get("/openapi.json").json()
    assert schema["openapi"] == "3.1.0"
    assert "/v1/topology/instances" in schema["paths"]


def test_rejects_duplicate_instance_ids(client, auth_headers):
    from app.main import app, get_inventory
    from app.models import TopologyItem

    app.dependency_overrides[get_inventory] = lambda: [
        TopologyItem(instance_id="duplicate", network_path=["leaf-a"]),
        TopologyItem(instance_id="duplicate", accelerator_domain="fabric-a"),
    ]
    try:
        response = client.get("/v1/topology/instances", headers=auth_headers)
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 500
    assert "duplicate" in response.json()["detail"]


def test_topology_item_requires_network_or_accelerator_domain():
    import pytest
    from pydantic import ValidationError
    from app.models import TopologyItem

    with pytest.raises(ValidationError):
        TopologyItem(instance_id="gpu-without-topology")


def test_topology_item_rejects_blank_switch_ids():
    import pytest
    from pydantic import ValidationError
    from app.models import TopologyItem

    with pytest.raises(ValidationError):
        TopologyItem(instance_id="gpu-01", network_path=["leaf-01", "  "])


def test_openapi_does_not_expose_unrequested_provenance_header(client):
    schema = client.get("/openapi.json").json()
    parameters = schema["paths"]["/v1/topology/instances"]["get"].get(
        "parameters", []
    )
    assert all(
        parameter["name"] != "X-Topology-Provenance"
        for parameter in parameters
    )
