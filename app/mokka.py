import json
import os
from pathlib import Path

from app.models import TopologyItem


DEFAULT_FIXTURE = Path(__file__).resolve().parent.parent / "examples" / "mokka-topology.json"


def load_mokka_inventory() -> list[TopologyItem]:
    """Load synthetic Mokka-oriented records for repeatable local demonstrations.

    This fixture is simulated data, not live Mokka telemetry or an observed
    NVIDIA fabric. Set TOPOLOGY_FIXTURE to use a different JSON fixture.
    """
    fixture_path = Path(os.getenv("TOPOLOGY_FIXTURE", str(DEFAULT_FIXTURE)))
    with fixture_path.open("r", encoding="utf-8") as fixture:
        records = json.load(fixture)
    if not isinstance(records, list):
        raise ValueError("topology fixture must contain a JSON array")
    return [TopologyItem.model_validate(record) for record in records]
