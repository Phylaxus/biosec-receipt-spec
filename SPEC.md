# Screening receipt, version 1

Identifier: `phylaxus-screening-receipt/1`
Schema: [`schema/v1/screening-receipt.schema.json`](schema/v1/screening-receipt.schema.json) (JSON Schema 2020-12)

The key words MUST, MUST NOT, SHOULD and MAY are used as described in RFC 2119.

## 1. Purpose

A screening receipt shows that one sequence was screened, which verdict it
received, and that the verdict is recorded in the screening provider's audit
ledger. It can be handed to a customer, an auditor or a downstream system
without disclosing the sequence: the sequence is identified only by its hash,
and a party that holds the sequence can recompute that hash to confirm the
receipt refers to it.

## 2. Document

A receipt is a UTF-8 JSON object. Members not listed here MUST NOT appear.

| Member | Required | Type | Meaning |
| --- | --- | --- | --- |
| `receipt` | yes | string | Always `phylaxus-screening-receipt/1`. |
| `verdict` | yes | string | `CLEAR`, `FLAG`, `REVIEW` or `BLOCK`. |
| `seq_hash` | yes | string | Sequence hash (section 3), 64 lowercase hex digits. |
| `engine_version` | yes | string | Screening engine release, as a semantic version. |
| `ledger_receipt` | yes | object | Ledger receipt for the verdict's `screening.result` entry (section 4). |
| `policy_version` | no | string | Screening policy in force. |
| `degraded` | no | boolean | `true` when a check could not run. |
| `order` | no | object | `order_id` (required), `order_ref`, `customer`. |
| `ledger_entry` | no | object | The `screening.result` entry the ledger receipt signs. |
| `related_receipts` | no | array | Up to 64 ledger receipts for other entries about the same order. |

When `degraded` is `true`, `verdict` MUST NOT be `CLEAR`.

No member name or string value may contain a run of 20 or more nucleotide
(`ACGTU`) or protein (`ACDEFGHIKLMNPQRSTVWY`) letters in a single letter case.
Producers MUST NOT place sequence data anywhere in a receipt, including in
`order_ref` and `customer`.

## 3. Sequence hash

```
canonical = the sequence with every character that is not an ASCII letter removed,
            then converted to uppercase
seq_hash  = lowercase_hex(SHA-256(ASCII(canonical)))
```

Only residues are hashed. A FASTA header line is not part of the sequence and
is dropped before this rule is applied; the rule itself removes whitespace,
line breaks, digits and gap characters.

## 4. Ledger binding

The ledger receipt is produced by the provider's audit ledger when the
`screening.result` entry is appended:

```json
{
  "schema": "phylaxus-ledger-receipt/1",
  "origin": "phylaxus.com/log/inst_<16 hex>",
  "seq": 4182,
  "leaf_hash": "<64 hex>",
  "ts": "2027-03-02T14:06:21.482Z",
  "type": "screening.result",
  "signature": "<base64 Ed25519 signature>"
}
```

The signature is made with the ledger's Ed25519 key over the bytes

```
phylaxus-ledger-receipt/1\n<origin>\n<seq>\n<leaf_hash>\n
```

and `origin` is `phylaxus.com/log/inst_` followed by the first 16 hex digits
of SHA-256 over the ledger's 32-byte public key. `leaf_hash` is the RFC 6962
leaf hash, SHA-256(0x00 || entry), of the entry in canonical form: keys sorted,
no insignificant whitespace, UTF-8 without escaping. The full ledger format is
documented in [audit-verify](https://github.com/Phylaxus/audit-verify/blob/main/docs/FORMAT.md).

The signature covers the entry, not the verdict directly. A receipt that
includes `ledger_entry` binds the verdict and sequence hash to the signature;
one that does not is bound only once the entry is fetched from the ledger and
compared.

## 5. Producing a receipt

Every value comes from the Phylaxus API. Members whose API value is null are
omitted.

| Receipt member | `POST /v1/screen` | `GET /v1/orders/{order_id}` |
| --- | --- | --- |
| `verdict` | `verdict` | `result.verdict` |
| `seq_hash` | `seq_hash` | `result.seq_hash` |
| `engine_version` | `engine_version` | `result.engine_version` |
| `policy_version` | `policy_version` | `result.policy_version` |
| `degraded` | `degraded` | `result.degraded` |
| `ledger_receipt` | `ledger_receipt` | `result.ledger_receipt` |
| `order` | | `order_id`, `order_ref`, `customer` |
| `related_receipts` | | the other entries of `ledger_receipts` |
| `ledger_entry` | `GET /v1/ledger/entries/{ledger_receipt.seq}` | same |

Scores, matched tiers, latency and enforcement mode are internal to the
provider and are not part of a receipt.

## 6. Verifying a receipt

A receipt is valid when every applicable step below succeeds. Steps 3 and 4
assume the document passed step 1.

1. The document conforms to the schema.
2. No member name or string value contains a residue run (section 2).
3. If `ledger_entry` is present: its leaf hash equals `ledger_receipt.leaf_hash`;
   its `seq` equals `ledger_receipt.seq`; `phylaxus.com/log/` followed by its
   `instance` equals `ledger_receipt.origin`; its `type` equals
   `ledger_receipt.type` when that is present; `meta.verdict` equals `verdict`;
   `refs.seq_hash` equals `seq_hash`; and `meta.policy`, when present, equals
   `policy_version`, when that is present.
4. If the ledger's public key is known: every ledger receipt has the origin
   derived from that key and a valid signature over the message in section 4.
5. If the verifier holds the sequence: its hash (section 3) equals `seq_hash`.

Steps 4 and 5 need information the receipt cannot supply. A receipt that
passes only steps 1 to 3 is well formed but its origin is not established.

The provider's public key is published with its ledger. To show that the
entry is part of the ledger and has not been removed or reordered since,
verify an export of the ledger with
[audit-verify](https://github.com/Phylaxus/audit-verify) and pass the receipt
to it with `--receipt`.

## 7. Versioning

The `receipt` member names the major version. Adding an optional member or a
verdict is a new major version, because version 1 documents reject unknown
members. Ledger entries may gain members without a version change: the schema
accepts unknown members inside `ledger_entry` because the leaf hash covers
them.

## 8. Security considerations

- **Key distribution.** Signature checks are only as good as the source of
  the ledger key. Obtain it from the provider out of band, never from the
  receipt being checked.
- **Without the entry.** A receipt without `ledger_entry` proves that some
  entry exists at `seq`, not what it says. Verifiers that need the verdict to
  be signed MUST require `ledger_entry`.
- **Hash confirmation.** `seq_hash` is unsalted so that anyone holding the
  sequence can confirm it. A party that can guess the sequence can therefore
  confirm a guess. Share receipts on the same terms as the order they belong
  to.
- **Scope.** A receipt records a verdict under a stated policy and engine
  release at a point in time. It is not a statement about any later order of
  the same sequence.
