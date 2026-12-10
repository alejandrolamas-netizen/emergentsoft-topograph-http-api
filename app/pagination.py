import base64
import hashlib
import hmac
import json


_SIGNATURE_BYTES = hashlib.sha256().digest_size


class InvalidCursor(ValueError):
    """Raised when a pagination cursor is malformed or has an invalid signature."""


def inventory_fingerprint(records: list[dict]) -> str:
    """Return a stable digest for the exact ordered inventory being paginated."""
    canonical = json.dumps(
        records, separators=(",", ":"), sort_keys=True, ensure_ascii=True
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def encode_cursor(
    offset: int, secret: str, snapshot: str | None = None
) -> str:
    data = {"offset": offset}
    if snapshot is not None:
        data["snapshot"] = snapshot
    payload = json.dumps(data, separators=(",", ":"), sort_keys=True).encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(payload + signature).decode("ascii").rstrip("=")


def decode_cursor(
    cursor: str, secret: str, expected_snapshot: str | None = None
) -> int:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        raw = base64.b64decode(
            padded.encode("ascii"), altchars=b"-_", validate=True
        )
        if len(raw) <= _SIGNATURE_BYTES:
            raise InvalidCursor("Cursor is malformed")

        payload = raw[:-_SIGNATURE_BYTES]
        signature = raw[-_SIGNATURE_BYTES:]
        expected = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            raise InvalidCursor("Cursor signature is invalid")

        data = json.loads(payload.decode("utf-8"))
        offset = data.get("offset")
        if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
            raise InvalidCursor("Cursor offset is invalid")

        if expected_snapshot is not None:
            snapshot = data.get("snapshot")
            if not isinstance(snapshot, str) or not hmac.compare_digest(
                snapshot, expected_snapshot
            ):
                raise InvalidCursor(
                    "Inventory changed during pagination; restart from the first page"
                )
        return offset
    except InvalidCursor:
        raise
    except Exception as exc:
        raise InvalidCursor("Cursor is malformed") from exc
