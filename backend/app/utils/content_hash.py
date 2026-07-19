import hashlib
from typing import Any


def compute_content_hash(data: dict[str, Any], *fields: str) -> str:
    """Compute SHA-256 hash of specified fields from a dict.
    If no fields specified, hashes all string-convertible values."""
    if fields:
        values = [str(data.get(f, "")) for f in fields]
    else:
        values = [str(v) for v in data.values() if v is not None]
    raw = "|".join(values)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def verify_content_hash(data: dict[str, Any], expected_hash: str, *fields: str) -> bool:
    """Verify that the content hash matches the expected value."""
    return compute_content_hash(data, *fields) == expected_hash
