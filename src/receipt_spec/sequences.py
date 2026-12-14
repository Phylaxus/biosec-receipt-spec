"""Detection of sequence data in a document.

A receipt proves a screening without carrying the sequence. This check walks
every key and string value and reports anything that looks like nucleotide or
protein residues. The threshold of 20 residues matches the rule the Phylaxus
ledger applies to every entry it writes.

A run must be in one letter case. Sequence files use one case throughout,
while random base64, which every receipt signature is, contains mixed-case
runs of protein letters often enough to cause false positives.
"""

from __future__ import annotations

import re
from typing import Any, Iterator, NamedTuple

MIN_RUN = 20


def _run_of(alphabet: str) -> re.Pattern[str]:
    return re.compile(f"[{alphabet}]{{{MIN_RUN},}}|[{alphabet.lower()}]{{{MIN_RUN},}}")


_NUCLEOTIDE_RUN = _run_of("ACGTU")
_PROTEIN_RUN = _run_of("ACDEFGHIKLMNPQRSTVWY")


class ResidueRun(NamedTuple):
    pointer: str
    kind: str  # "nucleotide" or "protein"
    length: int


def find_residue_runs(document: Any) -> Iterator[ResidueRun]:
    """Yield every string in ``document`` that contains a residue run."""
    for pointer, text in _strings(document, ""):
        for kind, pattern in (("nucleotide", _NUCLEOTIDE_RUN), ("protein", _PROTEIN_RUN)):
            match = pattern.search(text)
            if match:
                yield ResidueRun(pointer, kind, len(match.group()))
                break


def _strings(node: Any, pointer: str) -> Iterator[tuple[str, str]]:
    if isinstance(node, str):
        yield pointer, node
    elif isinstance(node, dict):
        for key, value in node.items():
            child = f"{pointer}/{_escape(str(key))}"
            yield child, str(key)
            yield from _strings(value, child)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _strings(value, f"{pointer}/{index}")


def _escape(token: str) -> str:
    """RFC 6901 escaping for a JSON Pointer reference token."""
    return token.replace("~", "~0").replace("/", "~1")
