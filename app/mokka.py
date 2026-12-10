"""Mokka-oriented fixture provider.

The current implementation reads synthetic JSON only. It is deliberately not
presented as a live Mokka API client or observed telemetry integration.
"""
from app.inventory import JsonFixtureInventoryProvider
from app.models import TopologyItem


class MokkaFixtureInventoryProvider(JsonFixtureInventoryProvider):
    """Repeatable synthetic inventory used while no authorized Mokka source exists."""


def load_mokka_inventory() -> list[TopologyItem]:
    """Backward-compatible helper for tests and local fixture consumers."""
    return MokkaFixtureInventoryProvider().list_instances()
