import base64
import hashlib
import hmac
import json


_SIGNATURE_BYTES = hashlib.sha256().digest_size


class InvalidCursor(ValueError):
    """Raised when a pagination cursor is malformed or has an invalid signature."""


def encode_cursor(offset: int, secret: str) -> str:
    payload = json.dumps(
        {"offset": offset}, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(payload + signature).decode("ascii").rstrip("=")


def decode_cursor(cursor: str, secret: str) -> int:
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
        return offset
    except InvalidCursor:
        raise
    except Exception as exc:
        raise InvalidCursor("Cursor is malformed") from exc
