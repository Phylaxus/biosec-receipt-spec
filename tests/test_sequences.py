import base64
import hashlib

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from receipt_spec.sequences import MIN_RUN, ResidueRun, find_residue_runs

NUCLEOTIDES = "ACGT" * 5
PROTEIN = "MKWVTFISLLFLFSSAYSRG"


def runs(document):
    return list(find_residue_runs(document))


@pytest.mark.parametrize("text", [NUCLEOTIDES, NUCLEOTIDES.lower(), "ACGU" * 5])
def test_finds_nucleotide_runs(text):
    assert runs({"note": text}) == [ResidueRun("/note", "nucleotide", MIN_RUN)]


@pytest.mark.parametrize("text", [PROTEIN, PROTEIN.lower()])
def test_finds_protein_runs(text):
    assert runs({"note": text}) == [ResidueRun("/note", "protein", MIN_RUN)]


def test_reports_the_full_length_of_a_run():
    assert runs(["xx" + "ACGT" * 30 + "xx"]) == [ResidueRun("/0", "nucleotide", 120)]


@pytest.mark.parametrize(
    "text",
    [
        NUCLEOTIDES[:-1],  # one residue short
        "ACGTACGTAC GTACGTACGT",  # broken by a space
        "ACGTACGTACgtacgtacgt",  # mixed case
        "a sentence about a sequence, not the sequence itself",
    ],
)
def test_ignores_text_that_is_not_a_run(text):
    assert runs({"note": text}) == []


def test_searches_keys_and_nested_values_with_json_pointers():
    document = {"a/b": [{"c~d": NUCLEOTIDES}], PROTEIN: 1}
    assert runs(document) == [
        ResidueRun("/a~1b/0/c~0d", "nucleotide", MIN_RUN),
        ResidueRun(f"/{PROTEIN}", "protein", MIN_RUN),
    ]


def test_ignores_non_string_values():
    assert runs({"n": 12345678901234567890, "b": True, "x": None}) == []


def test_no_false_positives_on_signatures_or_hashes():
    key = Ed25519PrivateKey.from_private_bytes(bytes(32))
    for i in range(5000):
        message = i.to_bytes(4, "big")
        signature = base64.b64encode(key.sign(message)).decode()
        assert runs([signature, hashlib.sha256(message).hexdigest()]) == []
