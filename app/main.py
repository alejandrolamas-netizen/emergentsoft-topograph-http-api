import hmac
import os

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import APIKeyHeader

from app.inventory import InventoryProvider
from app.mokka import MokkaFixtureInventoryProvider
from app.models import TopologyItem, TopologyPage
from app.pagination import (
    InvalidCursor,
    decode_cursor,
    encode_cursor,
    inventory_fingerprint,
)

API_TOKEN = os.getenv("TOPOLOGY_API_TOKEN")
CURSOR_SECRET = os.getenv("TOPOLOGY_CURSOR_SECRET")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

app = FastAPI(
    title="EmergentSoft Topograph HTTP API",
    version="0.3.0",
    description=(
        "Read-only HTTP topology adapter with deterministic simulated inventory. "
        "Compatibility with a live Topograph release must be verified separately."
    ),
)

# Replace this provider only after an authorized source and its identity semantics
# have been documented and tested. The current provider reads a synthetic fixture.
inventory_provider: InventoryProvider = MokkaFixtureInventoryProvider()


def authenticate(api_key: str | None = Depends(api_key_header)) -> None:
    if not API_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API authentication is not configured",
        )
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-API-Key header required",
        )
    if not hmac.compare_digest(api_key, API_TOKEN):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )


def get_inventory() -> list[TopologyItem]:
    """Dependency seam for swapping inventory providers without changing the API."""
    return inventory_provider.list_instances()


@app.get(
    "/v1/topology/instances",
    response_model=TopologyPage,
    dependencies=[Depends(authenticate)],
    summary="List topology instances",
)
def list_topology_instances(
    limit: int = Query(default=100, ge=1, le=500),
    cursor: str | None = Query(default=None),
    inventory: list[TopologyItem] = Depends(get_inventory),
) -> TopologyPage:
    if not CURSOR_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cursor signing is not configured",
        )

    instance_ids = [item.instance_id for item in inventory]
    if len(instance_ids) != len(set(instance_ids)):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Inventory contains duplicate instance_id values",
        )

    snapshot = inventory_fingerprint(
        [item.model_dump(mode="json") for item in inventory]
    )

    offset = 0
    if cursor:
        try:
            offset = decode_cursor(cursor, CURSOR_SECRET, snapshot)
        except InvalidCursor as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    if offset > len(inventory):
        raise HTTPException(status_code=400, detail="Cursor offset is out of range")

    page_items = inventory[offset : offset + limit]
    next_offset = offset + len(page_items)
    next_cursor = (
        encode_cursor(next_offset, CURSOR_SECRET, snapshot)
        if next_offset < len(inventory)
        else None
    )
    return TopologyPage(items=page_items, next_cursor=next_cursor)


@app.get("/healthz", include_in_schema=False)
def healthz() -> dict[str, str]:
    return {"status": "ok"}
