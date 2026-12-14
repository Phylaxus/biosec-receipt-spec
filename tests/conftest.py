from __future__ import annotations

import base64
import copy
import json
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load_example(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def example_names(group: str) -> list[str]:
    return sorted(path.stem for path in (EXAMPLES / group).glob("*.json"))


@pytest.fixture
def log_key() -> bytes:
    return base64.b64decode((EXAMPLES / "ledger-key.txt").read_text())


@pytest.fixture
def receipt_with_entry() -> dict:
    """A valid receipt that carries its ledger entry; safe to modify."""
    return copy.deepcopy(load_example("valid/with-ledger-entry"))
