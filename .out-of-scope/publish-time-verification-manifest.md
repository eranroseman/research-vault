# Publish-time verification manifest

This project will not emit an RO-Crate-shaped export of the verification record
at publish time, or an export in any other packaging format.

## Why this is out of scope

ADR 0001 (`docs/adr/0001-vault-outlives-its-tools.md`) makes the vault itself
the portable artifact. Among its considered options it rejected
"export-boundary-only projection, emitting a conformant bundle only at publish
time", because that insures the published output but not the living vault.
That rejection concerned the portability mechanism, not an extra export. It
still settles where portability lives: in place.

The record is already portable where it lives:

- each note's `verified` events, in OKF §5.2 shape
- failure rows
- the CSL file, with each literature note's `csl-sha256`
- publish's git tag and its project-level `publish` verified event
  (`research_vault/publish.py`)

A second copy of that record at publish would have costs: a new tracked
surface, a schema version to pin and drift-check, and probably a validator
dependency. Nobody would read it, because no consumer of such an export exists.

## What would reopen this

A named consumer that requires the export, such as a journal or data
repository that asks for an RO-Crate supplement. Reopening would then have to
settle three things: where the crate is written, what it carries, and which
RO-Crate version and validator it pins. Whatever it carries must never turn
UNREACHABLE or SKIPPED into a pass (ADR 0002).

## Prior requests

- [#148 — Publish-time portable verification manifest](https://github.com/eranroseman/research-vault/issues/148)
