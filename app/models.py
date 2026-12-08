from pydantic import BaseModel, ConfigDict, Field


class TopologyItem(BaseModel):
    """Normalized topology record exposed to the Topograph HTTP provider."""

    model_config = ConfigDict(extra="forbid")

    instance_id: str = Field(min_length=1)
    region: str | None = None
    # Ordered from leaf to spine to core.
    network_path: list[str] = Field(default_factory=list)
    accelerator_domain: str | None = None


class TopologyPage(BaseModel):
    items: list[TopologyItem]
    next_cursor: str | None = None
