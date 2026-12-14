"""Receipt validation.

Four checks, in order:

1. ``schema``       the document conforms to the JSON Schema;
2. ``no_sequence``  no key or value contains sequence residues;
3. ``binding``      an included ledger entry is the one the receipt signs,
                    and it records the same verdict and sequence hash;
4. ``signature``    with the ledger's public key, every ledger receipt is
                    signed by that ledger.

Checks 3 and 4 need a structurally valid document, so they run only when
check 1 passes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterator

from .ledger import ORIGIN_PREFIX, leaf_hash, origin_for_key, receipt_signature_valid
from .schema import schema_validator
from .sequences import find_residue_runs


@dataclass(frozen=True)
class Problem:
    check: str
    pointer: str
    message: str

    def __str__(self) -> str:
        location = self.pointer or "/"
        return f"{self.check}: {location}: {self.message}"


def validate(document: Any, *, log_key: bytes | None = None) -> list[Problem]:
    """Every problem found in ``document``. An empty list means the receipt is valid."""
    problems = list(_schema_problems(document))
    problems += _sequence_problems(document)
    if any(p.check == "schema" for p in problems):
        return problems
    problems += _binding_problems(document)
    if log_key is not None:
        problems += _signature_problems(document, log_key)
    return problems


def _schema_problems(document: Any) -> Iterator[Problem]:
    errors = sorted(schema_validator().iter_errors(document), key=lambda e: list(e.absolute_path))
    for error in errors:
        pointer = "".join(f"/{part}" for part in error.absolute_path)
        yield Problem("schema", pointer, error.message)


def _sequence_problems(document: Any) -> Iterator[Problem]:
    for run in find_residue_runs(document):
        yield Problem(
            "no_sequence",
            run.pointer,
            f"contains {run.length} consecutive {run.kind} residues; record a hash instead",
        )


def _binding_problems(document: dict[str, Any]) -> Iterator[Problem]:
    entry = document.get("ledger_entry")
    if entry is None:
        return
    receipt = document["ledger_receipt"]

    if leaf_hash(entry) != receipt["leaf_hash"]:
        yield Problem("binding", "/ledger_entry", "does not hash to ledger_receipt.leaf_hash")
    if entry["seq"] != receipt["seq"]:
        yield Problem("binding", "/ledger_entry/seq", "differs from ledger_receipt.seq")
    if ORIGIN_PREFIX + entry["instance"] != receipt["origin"]:
        yield Problem(
            "binding", "/ledger_entry/instance", "belongs to another ledger than ledger_receipt.origin"
        )
    if "type" in receipt and receipt["type"] != entry["type"]:
        yield Problem("binding", "/ledger_receipt/type", "differs from the type of the ledger entry")

    if entry["meta"]["verdict"] != document["verdict"]:
        yield Problem("binding", "/verdict", "differs from the verdict in the ledger entry")
    if entry["refs"]["seq_hash"] != document["seq_hash"]:
        yield Problem("binding", "/seq_hash", "differs from the sequence hash in the ledger entry")
    policy = entry["meta"].get("policy")
    if policy is not None and "policy_version" in document and document["policy_version"] != policy:
        yield Problem("binding", "/policy_version", "differs from the policy in the ledger entry")


def _signature_problems(document: dict[str, Any], log_key: bytes) -> Iterator[Problem]:
    origin = origin_for_key(log_key)
    receipts = [("/ledger_receipt", document["ledger_receipt"])]
    receipts += [(f"/related_receipts/{i}", r) for i, r in enumerate(document.get("related_receipts", []))]
    for pointer, receipt in receipts:
        if receipt["origin"] != origin:
            yield Problem("signature", f"{pointer}/origin", "is not the ledger of the supplied key")
        elif not receipt_signature_valid(receipt, log_key):
            yield Problem("signature", f"{pointer}/signature", "does not verify")
