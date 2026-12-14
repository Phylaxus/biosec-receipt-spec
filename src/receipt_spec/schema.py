"""Access to the published JSON Schema."""

from __future__ import annotations

import json
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA_FILE = "screening-receipt.schema.json"


@cache
def load_schema(version: str = "v1") -> dict[str, Any]:
    """The receipt schema. Wheels carry a copy; a source checkout reads ``schema/`` directly."""
    packaged = resources.files(__package__) / "schemas" / version / SCHEMA_FILE
    if packaged.is_file():
        return json.loads(packaged.read_text(encoding="utf-8"))
    checkout = Path(__file__).resolve().parents[2] / "schema" / version / SCHEMA_FILE
    return json.loads(checkout.read_text(encoding="utf-8"))


@cache
def schema_validator(version: str = "v1") -> Draft202012Validator:
    schema = load_schema(version)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)
