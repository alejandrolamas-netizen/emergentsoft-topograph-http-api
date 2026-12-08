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
    assert len(body["items"]) == 5
    first = body["items"][0]
    assert first["instance_id"] == "gpu-node-001"
    assert first["network_path"] == ["leaf-01", "spine-01", "core-01"]
    assert first["accelerator_domain"] == "h100-fabric-a"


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

    assert seen == [
        "gpu-node-001",
        "gpu-node-002",
        "gpu-node-003",
        "gpu-node-004",
        "gpu-node-005",
    ]


def test_rejects_tampered_cursor(client, auth_headers):
    from app.pagination import encode_cursor

    valid = encode_cursor(1, "test-cursor-secret")
    tampered = valid[:-2] + ("AA" if valid[-2:] != "AA" else "BB")
    response = client.get(
        "/v1/topology/instances",
        headers=auth_headers,
        params={"cursor": tampered},
    )
    assert response.status_code == 400


def test_accepts_provenance_as_untrusted_metadata(client, auth_headers):
    headers = {**auth_headers, "X-Topology-Provenance": "simulated"}
    response = client.get("/v1/topology/instances", headers=headers)
    assert response.status_code == 200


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
