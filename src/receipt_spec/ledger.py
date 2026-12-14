"""The parts of the Phylaxus ledger format a receipt depends on.

See https://github.com/Phylaxus/audit-verify/blob/main/docs/FORMAT.md for the
full format.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ORIGIN_PREFIX = "phylaxus.com/log/"
RECEIPT_SCHEMA = "phylaxus-ledger-receipt/1"


def canonical_json(value: Any) -> bytes:
    """The ledger's canonical serialization: sorted keys, no whitespace, UTF-8."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def leaf_hash(entry: dict[str, Any]) -> str:
    """RFC 6962 leaf hash of an entry, in hex."""
    return hashlib.sha256(b"\x00" + canonical_json(entry)).hexdigest()


def origin_for_key(public_key: bytes) -> str:
    return f"{ORIGIN_PREFIX}inst_{hashlib.sha256(public_key).hexdigest()[:16]}"


def receipt_message(receipt: dict[str, Any]) -> bytes:
    """The bytes a ledger receipt signature covers."""
    return f"{RECEIPT_SCHEMA}\n{receipt['origin']}\n{receipt['seq']}\n{receipt['leaf_hash']}\n".encode()


def receipt_signature_valid(receipt: dict[str, Any], public_key: bytes) -> bool:
    try:
        signature = base64.b64decode(receipt["signature"], validate=True)
        Ed25519PublicKey.from_public_bytes(public_key).verify(signature, receipt_message(receipt))
    except (InvalidSignature, KeyError, ValueError, binascii.Error):
        return False
    return True
