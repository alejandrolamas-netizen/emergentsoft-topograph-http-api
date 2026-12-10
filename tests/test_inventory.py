import json

import pytest
from pydantic import ValidationError

from app.inventory import JsonFixtureInventoryProvider
from app.mokka import MokkaFixtureInventoryProvider


def test_mokka_fixture_provider_returns_normalized_records():
    inventory = MokkaFixtureInventoryProvider().list_instances()

    assert len(inventory) == 3
    assert inventory[0].instance_id == "mokka-gpu-001"
    assert inventory[0].network_path == [
        "mokka-leaf-01",
        "mokka-spine-01",
        "mokka-core-01",
    ]


def test_fixture_provider_accepts_an_explicit_path(tmp_path):
    fixture = tmp_path / "inventory.json"
    fixture.write_text(
        json.dumps(
            [
                {
                    "instance_id": "node-a",
                    "region": "lab-a",
                    "network_path": ["leaf-a"],
                }
            ]
        ),
        encoding="utf-8",
    )

    inventory = JsonFixtureInventoryProvider(fixture).list_instances()

    assert [item.instance_id for item in inventory] == ["node-a"]


def test_fixture_provider_rejects_non_array_document(tmp_path):
    fixture = tmp_path / "inventory.json"
    fixture.write_text(json.dumps({"items": []}), encoding="utf-8")

    with pytest.raises(ValueError, match="JSON array"):
        JsonFixtureInventoryProvider(fixture).list_instances()


def test_fixture_provider_rejects_duplicate_instance_ids(tmp_path):
    fixture = tmp_path / "inventory.json"
    record = {"instance_id": "duplicate", "network_path": ["leaf-a"]}
    fixture.write_text(json.dumps([record, record]), encoding="utf-8")

    with pytest.raises(ValueError, match="duplicate instance_id"):
        JsonFixtureInventoryProvider(fixture).list_instances()


def test_fixture_provider_validates_topology_records(tmp_path):
    fixture = tmp_path / "inventory.json"
    fixture.write_text(
        json.dumps([{"instance_id": "gpu-without-topology"}]),
        encoding="utf-8",
    )

    with pytest.raises(ValidationError):
        JsonFixtureInventoryProvider(fixture).list_instances()
