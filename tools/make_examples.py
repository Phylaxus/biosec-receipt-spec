"""Regenerate examples/ from scratch.

Every example is built from the published format alone, with fixed
throwaway keys derived from the labels below, so the output is reproducible:

    python tools/make_examples.py

Do not use these keys for anything but tests.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from receipt_spec.ledger import leaf_hash, origin_for_key, receipt_message

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
ENGINE_VERSION = "1.0.0"
POLICY = "p3"
SYNTHETIC_SEQUENCE = "ACGT" * 10  # appears only in the examples that must fail


class Ledger:
    """Just enough of a Phylaxus ledger to write entries and sign receipts."""

    def __init__(self, label: str) -> None:
        self.key = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
        self.public_key = self.key.public_key().public_bytes_raw()
        self.origin = origin_for_key(self.public_key)
        self.seq = 4180

    def append(self, event_type: str, ts: str, *, refs: dict, meta: dict, actor_id: str = "engine") -> tuple:
        entry = {
            "v": 1,
            "alg": "sha256-rfc6962+ed25519",
            "seq": self.seq,
            "ts": ts,
            "instance": self.origin.rsplit("/", 1)[1],
            "type": event_type,
            "actor": {"kind": "service", "id": actor_id},
            "refs": refs,
            "meta": meta,
        }
        receipt = {
            "schema": "phylaxus-ledger-receipt/1",
            "origin": self.origin,
            "seq": self.seq,
            "leaf_hash": leaf_hash(entry),
            "ts": ts,
            "type": event_type,
        }
        receipt["signature"] = base64.b64encode(self.key.sign(receipt_message(receipt))).decode()
        self.seq += 1
        return entry, receipt

    def screen(self, label: str, verdict: str, ts: str) -> tuple:
        seq_hash = hashlib.sha256(label.encode()).hexdigest()
        entry, receipt = self.append(
            "screening.result",
            ts,
            refs={"seq_hash": seq_hash},
            meta={"policy": POLICY, "verdict": verdict},
        )
        return seq_hash, entry, receipt


def receipt(verdict: str, seq_hash: str, ledger_receipt: dict, **extra) -> dict:
    return {
        "receipt": "phylaxus-screening-receipt/1",
        "verdict": verdict,
        "seq_hash": seq_hash,
        "engine_version": ENGINE_VERSION,
        "policy_version": POLICY,
        "degraded": False,
        **extra,
        "ledger_receipt": ledger_receipt,
    }


def main() -> None:
    ledger = Ledger("phylaxus receipt-spec example ledger")
    other = Ledger("phylaxus receipt-spec unrelated ledger")
    order = {"order_id": "ord_5f0c2a9e41b7d386", "order_ref": "SO-20417", "customer": "cust-42"}

    clear_hash, _, clear_receipt = ledger.screen("example sequence 1", "CLEAR", "2027-03-02T14:05:53.482Z")
    _, received = ledger.append(
        "order.received",
        "2027-03-02T14:06:00.120Z",
        refs={"order": order["order_id"]},
        meta={},
        actor_id="erp",
    )
    _, kyc = ledger.append(
        "order.kyc_status",
        "2027-03-02T14:06:00.410Z",
        refs={"order": order["order_id"], "customer": order["customer"]},
        meta={"status": "verified"},
        actor_id="kyc",
    )
    order_hash, _, order_receipt = ledger.screen("example sequence 2", "CLEAR", "2027-03-02T14:06:01.902Z")
    review_hash, review_entry, review_receipt = ledger.screen(
        "example sequence 3", "REVIEW", "2027-03-02T14:06:21.482Z"
    )
    foreign_hash, _, foreign_receipt = other.screen("example sequence 4", "CLEAR", "2027-03-02T14:07:10.004Z")

    valid = {
        "minimal": receipt("CLEAR", clear_hash, clear_receipt),
        "with-ledger-entry": receipt(
            "REVIEW", review_hash, review_receipt, order=order, ledger_entry=review_entry
        ),
        "with-related-receipts": receipt(
            "CLEAR", order_hash, order_receipt, order=order, related_receipts=[received, kyc]
        ),
    }

    base = valid["with-ledger-entry"]
    invalid = {
        "contains-sequence": {**valid["minimal"], "sequence": SYNTHETIC_SEQUENCE},
        "sequence-in-order-ref": receipt(
            "REVIEW", review_hash, review_receipt, order={**order, "order_ref": SYNTHETIC_SEQUENCE}
        ),
        "unknown-verdict": {**valid["minimal"], "verdict": "FLAGGED"},
        "malformed-hash": {**valid["minimal"], "seq_hash": clear_hash.upper()},
        "degraded-clear": {**valid["minimal"], "degraded": True},
        "verdict-changed-after-signing": {**base, "verdict": "CLEAR"},
        "forged-signature": _with_signature(valid["minimal"], foreign_receipt["signature"]),
        "other-ledger": receipt("CLEAR", foreign_hash, foreign_receipt),
    }

    _write(EXAMPLES / "ledger-key.txt", base64.b64encode(ledger.public_key).decode() + "\n")
    for group, documents in (("valid", valid), ("invalid", invalid)):
        for name, document in documents.items():
            _write(EXAMPLES / group / f"{name}.json", json.dumps(document, indent=2) + "\n")


def _with_signature(document: dict, signature: str) -> dict:
    forged = copy.deepcopy(document)
    forged["ledger_receipt"]["signature"] = signature
    return forged


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
