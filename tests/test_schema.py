import pytest
from jsonschema import Draft202012Validator

from conftest import example_names, load_example
from receipt_spec import load_schema
from receipt_spec.schema import schema_validator


def test_schema_is_valid_draft_2020_12():
    Draft202012Validator.check_schema(load_schema())


@pytest.mark.parametrize("name", example_names("valid"))
def test_valid_examples_conform(name):
    assert list(schema_validator().iter_errors(load_example(f"valid/{name}"))) == []


def schema_errors(document):
    return [error.message for error in schema_validator().iter_errors(document)]


@pytest.mark.parametrize("field", ["receipt", "verdict", "seq_hash", "engine_version", "ledger_receipt"])
def test_required_fields(field):
    document = load_example("valid/minimal")
    del document[field]
    assert schema_errors(document) == [f"'{field}' is a required property"]


@pytest.mark.parametrize("verdict", ["FLAG", "REVIEW", "BLOCK"])
def test_degraded_screen_may_return_any_verdict_but_clear(verdict):
    document = load_example("valid/minimal")
    document.update(degraded=True, verdict=verdict)
    assert schema_errors(document) == []
    document["verdict"] = "CLEAR"
    assert schema_errors(document) == ["'CLEAR' is not one of ['FLAG', 'REVIEW', 'BLOCK']"]


def test_order_requires_order_id():
    document = load_example("valid/with-related-receipts")
    del document["order"]["order_id"]
    assert schema_errors(document) == ["'order_id' is a required property"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("origin", "example.com/log/inst_0123456789abcdef"),
        ("leaf_hash", "00" * 31),
        ("signature", "not base64"),
        ("seq", -1),
    ],
)
def test_ledger_receipt_fields_are_constrained(field, value):
    document = load_example("valid/minimal")
    document["ledger_receipt"][field] = value
    assert len(schema_errors(document)) == 1


def test_ledger_entry_must_be_a_screening_result():
    document = load_example("valid/with-ledger-entry")
    document["ledger_entry"]["type"] = "order.received"
    assert schema_errors(document) == ["'screening.result' was expected"]


def test_ledger_entry_may_carry_fields_this_version_does_not_know():
    document = load_example("valid/with-ledger-entry")
    document["ledger_entry"]["payload_commit"] = "sha256:" + "ab" * 32
    assert schema_errors(document) == []
