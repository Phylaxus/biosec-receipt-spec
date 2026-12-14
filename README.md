# biosec-receipt-spec

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25200071.svg)](https://doi.org/10.5281/zenodo.25200071)
[![PyPI](https://img.shields.io/pypi/v/phylaxus-receipt-spec)](https://pypi.org/project/phylaxus-receipt-spec/)

Part of the open formats published by [Phylaxus](https://phylaxus.com/open-source/).

An open format for proving that a DNA synthesis order was screened, without
disclosing the sequence.

A screening receipt names the verdict, identifies the sequence by its SHA-256
hash, and carries the signed receipt of the matching entry in the provider's
audit ledger. Anyone holding the sequence can confirm the receipt refers to
it. Anyone holding the provider's public key can confirm the ledger signed
it. The receipt itself never contains the sequence.

```json
{
  "receipt": "phylaxus-screening-receipt/1",
  "verdict": "CLEAR",
  "seq_hash": "cff5af2be79ab72d56d74dba079b8c365e66df52dcbbaf382bf580aa0460dbfb",
  "engine_version": "1.0.0",
  "policy_version": "p3",
  "degraded": false,
  "ledger_receipt": {
    "schema": "phylaxus-ledger-receipt/1",
    "origin": "phylaxus.com/log/inst_861bea2709adf43a",
    "seq": 4180,
    "leaf_hash": "cb518587e8d9416667c7d7ba7ede5fdd5c6c5868314d45a3a83d2384b37c2b7a",
    "ts": "2027-03-02T14:05:53.482Z",
    "type": "screening.result",
    "signature": "wpTL/tpslk+xFOK+u+ASi+leGLWmtb/ZJ76Xl31ZBrfocuv6iqMjj/RHn8Nie/bRiFJndD7G1m0DQkxoz7nYDQ=="
  }
}
```

| | |
| --- | --- |
| [`SPEC.md`](https://github.com/Phylaxus/biosec-receipt-spec/blob/main/SPEC.md) | The format: members, sequence hash, ledger binding, how to produce and verify a receipt. |
| [`schema/v1/`](https://github.com/Phylaxus/biosec-receipt-spec/blob/main/schema/v1/screening-receipt.schema.json) | JSON Schema 2020-12. Use it directly from any language. |
| [`src/receipt_spec/`](https://github.com/Phylaxus/biosec-receipt-spec/tree/main/src/receipt_spec) | Reference validator in Python, with the `receipt-validate` command. |
| [`examples/`](https://github.com/Phylaxus/biosec-receipt-spec/tree/main/examples) | Valid and invalid receipts, signed with a published test key. |

## Validate

```bash
pipx install phylaxus-receipt-spec
```

```console
$ receipt-validate examples/valid/with-ledger-entry.json \
                   examples/invalid/verdict-changed-after-signing.json \
                   examples/invalid/sequence-in-order-ref.json \
                   --log-key "$(cat examples/ledger-key.txt)"
valid    examples/valid/with-ledger-entry.json
invalid  examples/invalid/verdict-changed-after-signing.json
         binding: /verdict: differs from the verdict in the ledger entry
invalid  examples/invalid/sequence-in-order-ref.json
         no_sequence: /order/order_ref: contains 40 consecutive nucleotide residues; record a hash instead
```

Exit status is 0 when every file is valid, 1 when any is not, and 2 when a
file cannot be read. `--json` prints the problems per file instead.

| Check | Fails when |
| --- | --- |
| `schema` | the document does not conform to the JSON Schema |
| `no_sequence` | a member name or string value contains 20 or more residues in a row |
| `binding` | an included ledger entry is not the one the ledger receipt signs, or records a different verdict, sequence hash or policy |
| `signature` | with `--log-key`: a ledger receipt was not signed by that ledger |

Without `--log-key`, a passing receipt is well formed but not authenticated.
Get the key from the provider, not from the receipt.

From Python:

```python
from receipt_spec import validate

problems = validate(document, log_key=public_key_bytes)
for problem in problems:
    print(problem.check, problem.pointer, problem.message)
```

## What a receipt does not prove

A valid receipt shows the ledger recorded this verdict at `seq`. It does not
show the entry is still there. To prove the ledger has not been rewritten
since, verify an export of it with
[audit-verify](https://github.com/Phylaxus/audit-verify), passing the receipt
with `--receipt`.

## Development

```bash
pip install -e ".[test]"
pytest
```

The examples are generated, so they stay consistent with the format:

```bash
python tools/make_examples.py
```

CI regenerates them and fails if the result differs from what is committed.

## Citation

Cite this software as:

> Soliman, Z. (2026). *biosec-receipt-spec* (Version 1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25200072

`https://doi.org/10.5281/zenodo.25200071` always resolves to the latest release.
The format and its verification are described in:

> Soliman, Z. (2026). *Verifiable Nucleic Acid Synthesis Screening Without Sequence Egress: Offline Synthesis Permits and Tamper-Evident Audit Ledgers*. Technical report, version 1.0. Zenodo. https://doi.org/10.5281/zenodo.25198153

`CITATION.cff` holds the same metadata in machine-readable form.

## License

MIT
