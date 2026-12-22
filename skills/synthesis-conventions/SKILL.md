---
name: synthesis-conventions
description: Use when creating or editing pages of the compiled layer under wiki/ in a research-vault vault, arranging sources into concept pages, or asking about the rules of that layer
---

# Conventions for the compiled layer

The compiled layer lives under `wiki/` — per-source pages under `wiki/sources/`, cross-source pages under `wiki/concepts/` — and is written by the adopted compile tool (claude-obsidian) through its transaction engine; research-vault's own `seal` then normalises a page's links, and `propagate` rewrites its citation keys. It asserts arrangement, not evidence: nothing under `wiki/` passes an evidence gate, which is why the folder is the boundary. The evidence underneath it never moves: every page links its source by citation key — the tool writes the wikilink `[[<citation key>]]`, which resolves to `literature/<citation key>.md` — and a page may cite only a source capture wrote — the `captured-set` check fails a commit otherwise. The commit hook's fixer never normalises `wiki/`. The vault's own link form, `[<citation key>](/literature/<citation key>.md)` with a `/`-led vault path (OKF §6.1), reaches compiled pages only when they are normalised at seal.

## Never write the layer by hand

`wiki/` is a machine surface: pages are created and replaced only through the tool's wiki-ingest skill and its `transaction inspect` / `transaction apply` gate. Never `Write` or `Edit` under `wiki/`: the pre-tool-use guard refuses the tools, the seeded deny rules refuse the common shell forms, and `compiled-layer` holds the commit on a hand or shell edit to a page. It does not detect a page and its record entry co-edited through an interpreter and committed with `--no-verify`, or beside planted local evidence (a compile journal or a seal-store copy); the vault's `AGENTS.md` lists every such gap. Register sources first with `python3 -m research_vault compile KEY --vault PATH` (see `capture-source`). Every file under `wiki/` is hashed in `system/compiled-pages.json`. `seal` accepts bytes a complete compile wrote, a change only of link targets that follow a rename, or a citation-key rewrite named by a propagation record applied after the seal; it refuses any other change. A hand edit holds the commit until it is reverted, rewritten through the tool and sealed, or acknowledged.

## Orientation first

Before proposing any page, read `wiki/index.md`, `wiki/hot.md` and the recent `log/` entries. Arrive knowing which concept pages exist and what happened recently — never propose a page that duplicates one already indexed.

## The 2+-source threshold, and the tool's compilation-value gate

A concept page earns its existence at two or more captured sources on the same topic — the vault's one threshold. The tool adds its own gate, which is compatible and stricter: create or expand a canonical page only when the source adds durable synthesis, navigation, a decision, or a reusable connection beyond the source page itself. Two sources set side by side with nothing said about how they relate are a compilation, and a compilation earns no page: say plainly that there was nothing to arrange yet.

## Minimum-link discipline

Every concept page carries at least two outgoing links, at least one of them to a literature note: `[[<citation key>]]` as the tool writes it. The tool's wiki-lint reports orphans (no incoming link) and dead links; the vault never runs the tool's checkpoint, so its lint blocks nothing — the vault's own commit gate closes on `captured-set`, `dead-link`, `okf-frontmatter` and `okf-structure`, not on the tool's lint, so a dead link on a page under `wiki/` is refused at commit and an orphan is not.

## Frontmatter

The tool's lint requires six keys on every page under `wiki/`: `title`, `type`, `status`, `created`, `updated`, `tags`. `type` is one of the tool's own `PAGE_TYPES` at 32ac5a0 — `source`, `entity`, `concept`, `question`, `comparison`, `session`, `overview`, `meta`, `fold` (`claude_obsidian/page_schema.py`, read 2026-09-16); the vault derives none for `wiki/`. No `{{TITLE}}`-style template exists for this layer any more.

## Entity pages are compiled pages

The tool's `entity` pages follow every rule above. They are derived from captured sources, and they are created and replaced only through the tool. So they are no place for durable, person-authored knowledge about a person, place or event, and the vault has no entity identity class. A vault-owned entity layer is deferred until a biographical or place-based workload exists. Reopening it needs a design session and an ADR (#155), not a new page type here.

## Index registration

Every canonical page create or removal includes an update to `wiki/index.md` in the same transaction — the tool's rule, and the tool performs it. Never edit `wiki/index.md` by hand; it and the tool's `wiki/canvases/index.md` are the two nested indexes that legitimately carry frontmatter (the first row of the OKF conformance register, `docs/agents/okf-conformance.md`).

## What is frozen

Claim lines, stance links (`supports`/`disputes`) and claim links (`[[key#^claim-id]]`) are no longer the arrangement's currency; the checks that read them are frozen pending the workflow-component audit. Do not write new ones into `wiki/`.
