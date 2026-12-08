from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TopologyItem(BaseModel):
    """Normalized topology record exposed to the Topograph HTTP provider."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    instance_id: str = Field(min_length=1)
    region: str | None = None
    # Ordered from the nearest/leaf switch toward spine and core.
    network_path: list[str] = Field(default_factory=list)
    accelerator_domain: str | None = None

    @field_validator("network_path")
    @classmethod
    def validate_network_path(cls, value: list[str]) -> list[str]:
        if any(not switch_id.strip() for switch_id in value):
            raise ValueError("network_path entries must be non-empty strings")
        return value

    @model_validator(mode="after")
    def require_topology_signal(self):
        if not self.network_path and not (self.accelerator_domain or "").strip():
            raise ValueError(
                "at least one of network_path or accelerator_domain is required"
            )
        return self


class TopologyPage(BaseModel):
    items: list[TopologyItem]
    next_cursor: str | None = None
