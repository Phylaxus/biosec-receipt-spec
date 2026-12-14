"""``receipt-validate``: check screening receipts against the specification.

Exit status: 0 when every receipt is valid, 1 when at least one is not, 2
when a file cannot be read or the arguments are wrong.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .validate import Problem, validate

EXIT_VALID = 0
EXIT_INVALID = 1
EXIT_INPUT = 2


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="receipt-validate",
        description="Validate Phylaxus screening receipts against schema v1.",
    )
    parser.add_argument("files", nargs="+", type=Path, metavar="FILE", help="receipt JSON files")
    parser.add_argument(
        "--log-key",
        metavar="BASE64",
        help="the ledger's Ed25519 public key; when given, receipt signatures are verified",
    )
    parser.add_argument("--json", action="store_true", help="print results as JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    log_key = _decode_key(parser, args.log_key) if args.log_key else None

    results: dict[str, list[Problem]] = {}
    for path in args.files:
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            print(f"error  {path}: {error}", file=sys.stderr)
            return EXIT_INPUT
        results[str(path)] = validate(document, log_key=log_key)

    if args.json:
        print(json.dumps({path: [vars(p) for p in problems] for path, problems in results.items()}, indent=2))
    else:
        for path, problems in results.items():
            print(f"{'invalid' if problems else 'valid  '}  {path}")
            for problem in problems:
                print(f"         {problem}")

    return EXIT_INVALID if any(results.values()) else EXIT_VALID


def _decode_key(parser: argparse.ArgumentParser, value: str) -> bytes:
    try:
        key = base64.b64decode(value, validate=True)
    except binascii.Error:
        parser.error("--log-key: not valid base64")
    if len(key) != 32:
        parser.error(f"--log-key: an Ed25519 public key is 32 bytes, got {len(key)}")
    return key


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
