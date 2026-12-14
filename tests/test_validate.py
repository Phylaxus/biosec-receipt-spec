import pytest

from conftest import example_names, load_example
from receipt_spec import validate
from receipt_spec.ledger import leaf_hash

EXPECTED = {
    "contains-sequence": {("schema", ""), ("no_sequence", "/sequence")},
    "degraded-clear": {("schema", "/verdict")},
    "forged-signature": {("signature", "/ledger_receipt/signature")},
    "malformed-hash": {("schema", "/seq_hash")},
    "other-ledger": {("signature", "/ledger_receipt/origin")},
    "sequence-in-order-ref": {("no_sequence", "/order/order_ref")},
    "unknown-verdict": {("schema", "/verdict")},
    "verdict-changed-after-signing": {("binding", "/verdict")},
}


def found(document, **kwargs):
    return {(problem.check, problem.pointer) for problem in validate(document, **kwargs)}


@pytest.mark.parametrize("name", example_names("valid"))
def test_valid_examples(name, log_key):
    assert validate(load_example(f"valid/{name}"), log_key=log_key) == []


def test_every_invalid_example_has_an_expectation():
    assert set(example_names("invalid")) == set(EXPECTED)


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_invalid_examples(name, log_key):
    assert found(load_example(f"invalid/{name}"), log_key=log_key) == EXPECTED[name]


def test_signatures_are_checked_only_with_a_key():
    assert validate(load_example("invalid/forged-signature")) == []


def test_binding_is_skipped_when_the_schema_fails(receipt_with_entry):
    receipt_with_entry["verdict"] = "FLAGGED"
    assert found(receipt_with_entry) == {("schema", "/verdict")}


@pytest.mark.parametrize(
    ("change", "pointer"),
    [
        (lambda d: d.update(seq_hash="0" * 64), "/seq_hash"),
        (lambda d: d.update(policy_version="p9"), "/policy_version"),
        (lambda d: d["ledger_receipt"].update(type="order.received"), "/ledger_receipt/type"),
    ],
)
def test_receipt_must_agree_with_its_entry(receipt_with_entry, change, pointer):
    change(receipt_with_entry)
    assert found(receipt_with_entry) == {("binding", pointer)}


@pytest.mark.parametrize(
    ("change", "pointer"),
    [
        (lambda e: e.update(seq=e["seq"] + 1), "/ledger_entry/seq"),
        (lambda e: e.update(instance="inst_0000000000000000"), "/ledger_entry/instance"),
    ],
)
def test_entry_must_be_the_one_the_receipt_signs(receipt_with_entry, change, pointer):
    change(receipt_with_entry["ledger_entry"])
    assert found(receipt_with_entry) == {("binding", "/ledger_entry"), ("binding", pointer)}


def test_any_change_to_the_entry_breaks_the_leaf_hash(receipt_with_entry, log_key):
    receipt_with_entry["ledger_entry"]["ts"] = "2027-03-02T14:06:22.000Z"
    assert found(receipt_with_entry, log_key=log_key) == {("binding", "/ledger_entry")}


def test_re_signing_requires_the_ledger_key(receipt_with_entry, log_key):
    entry = receipt_with_entry["ledger_entry"]
    entry["meta"]["verdict"] = receipt_with_entry["verdict"] = "CLEAR"
    receipt_with_entry["ledger_receipt"]["leaf_hash"] = leaf_hash(entry)
    assert found(receipt_with_entry) == set()
    assert found(receipt_with_entry, log_key=log_key) == {("signature", "/ledger_receipt/signature")}


def test_related_receipts_are_verified(log_key):
    document = load_example("valid/with-related-receipts")
    document["related_receipts"][1]["seq"] += 1
    assert found(document, log_key=log_key) == {("signature", "/related_receipts/1/signature")}


def test_rejects_documents_that_are_not_objects():
    assert found([]) == {("schema", "")}
