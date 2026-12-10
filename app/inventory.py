"""Inventory provider contract and fixture-backed implementation.

A future live source can implement InventoryProvider without changing the
Topograph HTTP endpoint. No live Mokka API or cluster integration is assumed.
"""
import json
import os
from pathlib import Path
from typing import Protocol

from app.models import TopologyItem


class InventoryProvider(Protocol):
    """Minimal read-only contract consumed by the Topograph API."""

    def list_instances(self) -> list[TopologyItem]:
        """Return a complete, normalized inventory snapshot."""


class JsonFixtureInventoryProvider:
    """Load and validate a local JSON fixture; this is not a live data source."""

    DEFAULT_FIXTURE = (
        Path(__file__).resolve().parent.parent
        / "examples"
        / "mokka-topology.json"
    )

    def __init__(self, fixture_path: str | Path | None = None) -> None:
        configured_path = fixture_path or os.getenv("TOPOLOGY_FIXTURE")
        self.fixture_path = Path(configured_path) if configured_path else self.DEFAULT_FIXTURE

    def list_instances(self) -> list[TopologyItem]:
        with self.fixture_path.open("r", encoding="utf-8") as fixture:
            records = json.load(fixture)

        if not isinstance(records, list):
            raise ValueError("topology fixture must contain a JSON array")

        inventory = [TopologyItem.model_validate(record) for record in records]
        instance_ids = [item.instance_id for item in inventory]
        if len(instance_ids) != len(set(instance_ids)):
            raise ValueError("topology fixture contains duplicate instance_id values")

        return inventory
