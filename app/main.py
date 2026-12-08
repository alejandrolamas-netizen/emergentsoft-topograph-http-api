import hmac
import os
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.security import APIKeyHeader

from app.models import TopologyItem, TopologyPage
from app.mokka import load_mokka_inventory
from app.pagination import InvalidCursor, decode_cursor, encode_cursor

API_TOKEN = os.getenv("TOPOLOGY_API_TOKEN", "local-demo-token")
CURSOR_SECRET = os.getenv("TOPOLOGY_CURSOR_SECRET", "local-demo-cursor-secret")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

app = FastAPI(
    title="EmergentSoft Topograph HTTP API",
    version="0.1.0",
    description=(
        "Read-only HTTP topology adapter with a deterministic simulated inventory. "
        "Compatibility with a live Topograph release must be verified separately."
    ),
    openapi_version="3.1.0",
)


def authenticate(api_key: Annotated[str | None, Depends(api_key_header)]) -> None:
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
    """Dependency seam for replacing simulated inventory with a live adapter."""
    return load_mokka_inventory()


@app.get(
    "/v1/topology/instances",
    response_model=TopologyPage,
    dependencies=[Depends(authenticate)],
    summary="List topology instances",
)
def list_topology_instances(
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    cursor: Annotated[str | None, Query()] = None,
    inventory: Annotated[list[TopologyItem], Depends(get_inventory)] = None,
    x_topology_provenance: Annotated[
        str | None, Header(alias="X-Topology-Provenance")
    ] = None,
) -> TopologyPage:
    # Caller-supplied provenance is metadata only, never proof of observation.
    del x_topology_provenance

    offset = 0
    if cursor:
        try:
            offset = decode_cursor(cursor, CURSOR_SECRET)
        except InvalidCursor as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    records = inventory if inventory is not None else []
    if offset > len(records):
        raise HTTPException(status_code=400, detail="Cursor offset is out of range")

    page_items = records[offset : offset + limit]
    next_offset = offset + len(page_items)
    next_cursor = (
        encode_cursor(next_offset, CURSOR_SECRET)
        if next_offset < len(records)
        else None
    )
    return TopologyPage(items=page_items, next_cursor=next_cursor)


@app.get("/healthz", include_in_schema=False)
def healthz() -> dict[str, str]:
    return {"status": "ok"}
