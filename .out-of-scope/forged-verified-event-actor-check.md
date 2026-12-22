# Forged verified-event actor check

This project will not lint a literature note's `verified:` list for events
that claim a `research_vault/` actor but were written by hand.

## Why this is out of scope

A note's `verified:` list has two writers: verify's own events, whose `by`
is `research_vault/<version>`, and events a person writes by hand
(`human:<name>`). Nothing proves that an event claiming the machine actor
came from research_vault, so a person or an agent can type one in and the
trust tier will read it as a machine verification.

The evidence layer already draws this line for its other machine-owned
writes. `_frontmatter_attestation_outcomes` in `research_vault/lints.py`
states its boundary: it catches accidents and oblivious agents, and
"forging the attestation — hand-writing a machine-class `by` — is
deliberate circumvention (recorded-bypass class)". A check on `verified`
events would face the same limit. Whoever can edit the note can also forge
whatever signal the check trusts, so the check would only move the place
where the forgery happens.

The obvious signal is also wrong. Verify's own appends never bump
`generated`, so a rule that admits a machine-prefixed event only alongside a
`generated` attestation would flag every verify run.

ADR 0002 says verification records tell the truth. That is a rule about the
tool: research_vault never writes a record that misstates a check. It does
not promise to defend the record against the vault's own owner, who can edit
any file in the vault. The threat that remains is a person forging records
in their own vault, which no in-vault lint can prevent.

This decision does not reject actor validation where a writer is accidental:
a malformed `by`, or an event shape verify could not have produced. It also
does not settle how human attestation reaches the `human-reviewed` tier
(#17). It rejects only a lint that claims to tell a hand-forged machine
event from a real one.

## Prior requests

- [#275 — A hand-written verified event may claim a research_vault/ actor; no lint rejects it](https://github.com/eranroseman/research-vault/issues/275)
