import json

import pytest

from conftest import EXAMPLES
from receipt_spec.cli import EXIT_INPUT, EXIT_INVALID, EXIT_VALID, main

VALID = sorted(str(p) for p in (EXAMPLES / "valid").glob("*.json"))
FORGED = str(EXAMPLES / "invalid" / "forged-signature.json")
KEY = (EXAMPLES / "ledger-key.txt").read_text().strip()


def test_valid_receipts(capsys):
    assert main([*VALID, "--log-key", KEY]) == EXIT_VALID
    assert capsys.readouterr().out.count("valid    ") == len(VALID)


def test_invalid_receipt_lists_its_problems(capsys):
    assert main([VALID[0], FORGED, "--log-key", KEY]) == EXIT_INVALID
    out = capsys.readouterr().out
    assert f"invalid  {FORGED}\n         signature: /ledger_receipt/signature: does not verify" in out


def test_json_output(capsys):
    assert main([FORGED, "--log-key", KEY, "--json"]) == EXIT_INVALID
    assert json.loads(capsys.readouterr().out) == {
        FORGED: [{"check": "signature", "pointer": "/ledger_receipt/signature", "message": "does not verify"}]
    }


def test_unreadable_file(tmp_path, capsys):
    broken = tmp_path / "broken.json"
    broken.write_text("{")
    assert main([str(broken)]) == EXIT_INPUT
    assert str(broken) in capsys.readouterr().err


@pytest.mark.parametrize("key", ["not base64!", "AAAA"])
def test_bad_log_key(key):
    with pytest.raises(SystemExit) as exit_info:
        main([VALID[0], "--log-key", key])
    assert exit_info.value.code == EXIT_INPUT
