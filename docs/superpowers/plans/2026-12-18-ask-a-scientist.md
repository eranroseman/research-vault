# Ask a Scientist Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a catalog-driven scientific consultation skill through the existing research-vault plugin.

**Architecture:** The plugin includes a single invocation skill and one canonical profile per entry in the upstream catalog. A developer-side importer manages the pinned reference bundle, and a monthly workflow proposes updates through a maintenance issue. The consultation routes questions to fresh host-native subagents with selected profile context.

**Tech Stack:** Markdown Agent Skills, Python standard library, GitHub Actions and GitHub CLI.

**Spec:** [2026-12-18-ask-a-scientist-design.md](../specs/2026-12-18-ask-a-scientist-design.md).

## Global constraints

- The root research-vault plugin ships the skill. Both users and agents can invoke it.
- The initial exact upstream pin is `98c7fae46648724e1a43a1f2b207b0c82fcc462e`, with 503 canonical profiles and the complete catalog. Copy only catalog, canonical profile files and license, with a provenance record.
- The upstream catalog is the roster authority and future updates derive the complete profile set from it.
- Consultation loads only selected profiles in separate subagents, reports their advice and preserves the evidence boundary. Profile acquisition works offline and consultation is read-only.
- Monthly and manual upstream checks use the same importer. Changes confined to upstream packaging are a no-op.
- Commit explicit paths. Verify the required quality check on the feature branch before fast-forwarding main.

## Review focus

- A damaged or incomplete archive must leave the old bundle usable.
- Malformed or duplicate catalog slugs and mismatched paths must be rejected.
- Removed profiles and new profiles travel with the same upstream catalog revision.
- Upstream packaging-only changes and repeated refreshes must leave the bundle untouched.
- A request for a named specialist, a multidisciplinary request, and a host without delegation must remain understandable and accurate.

## Task 1 — Bundle and importer

**Files:** `scripts/vendor_scientific_agents.py`, `tests/test_vendor_scientific_agents.py`, `skills/ask-a-scientist/references/`.

- [x] **Test:** Use synthetic archives to assert exact catalog/profile/license bytes, expected source revision and source-path/digest entries, additions, changes and removals, rejection of malformed slug/path, duplicate or missing profile or catalog members, and old-bundle preservation on failure. Assert a packaging-only upstream revision leaves existing reference bytes and pin identical.
- [x] **Implement:** CLI `--ref <full-sha>` and optional `--archive PATH`, plus `--check` for offline integrity. Resolve each `scientific-agents/<slug>/AGENTS.md` from the requested catalog's `path`, stage the whole validated bundle, record SHA-256 hashes, and replace its predecessor with recoverable failure handling. Use `SOURCE.json` with `repository`, `ref`, `catalog`, `license`, `profiles` fields and per-file `path` and `sha256` values.
- [x] **Generate:** Run the importer against the pinned archive; ensure the bundled 503 files match exact canonical bytes.
- [x] **Verify:** Run `python -m pytest tests/test_vendor_scientific_agents.py -q` and `python scripts/vendor_scientific_agents.py --check` from the implementation tree.

## Task 2 — Consultation and integration

**Files:** `skills/ask-a-scientist/SKILL.md`, `README.md`, `ATTRIBUTION.md`, `docs/agents/terminology.md`, `research_vault/templates/vault/AGENTS.md` and the affected template/skill tests.

- [x] **Test:** Extend documentation/skill checks for the dual-invocable name and the routing contract (named expert, single domain, complementary experts, availability). Preserve existing template contract and trust rules.
- [x] **Implement:** The skill consults the installed `references/catalog.json`, obtains a compact domain/profession/slug roster and targeted summaries/work modes, resolves `references/profiles/<slug>.md`, and dispatches a fresh read-only subagent per selection. It returns specialist attribution, agreements/disagreements, confidence limits and any checked sources. It reports partial or unavailable delegation and labels direct profile-guided advice. Document invocation, provenance, upstream licensing and the monthly update mechanism in the repository's existing surfaces.
- [x] **Verify:** Run `python -m pytest tests/test_skill_files.py tests/test_skill_contracts.py tests/test_templates.py tests/test_config_validity.py -q` and exercise one representative consultation where host delegation is available.

## Task 3 — Monthly upstream check

**Files:** `.github/workflows/scientific-agents-update.yml`.

- [x] **Implement:** Monthly schedule and manual dispatch on the default branch. Resolve the upstream default branch SHA once, run the Task 1 importer with that SHA, and detect a changed references tree. Prepare a revision-specific update branch and maintenance issue when the data has changed, incrementing the root plugin patch version, with an existing-issue check and no duplicate branch pushes for the same revision. Arrange the required `quality` check to run on the exact update commit. Use the repository's existing GitHub Actions/CLI conventions and scope its permissions.
- [x] **Verify:** Run YAML formatting and static action validation. Exercise no-change and repeat-revision handling with a local or mocked invocation if needed. Record any host-level prerequisite or live verification limitation.

## Task 4 — Repository quality and landing

**Files:** `.pre-commit-config.yaml`, `.gitattributes`, `scripts/check_markdown_tables.py`, `.github/workflows/quality.yml`, `.claude-plugin/plugin.json`, `tests/test_current_state.py`, `tests/test_skeleton.py`, approved spec and this plan.

- [x] Exclude upstream-owned reference files from mdformat and the corresponding table check while retaining the normal formatter for the skill and authored docs. Preserve their bytes across Git checkouts with the vendor `-text` attribute. Document the shared provenance exception.
- [x] Run direct form owners on changed files, importer integrity check, and affected tests. Run the offline suite from the worktree using the existing venv with `PYTHONPATH=.` and confirm the import canary.
- [x] Independently review the whole change against the spec, verify exact vendor bytes and no upstream build machinery. Resolve blocking findings.
- [ ] Commit the approved design, plan and implementation with explicit pathspecs, push the feature branch, wait for the required quality check, fast-forward main and push according to repository instructions.

Implementation evidence (2026-12-18): 503 canonical profile files, catalog and license matched the upstream archive byte for byte. The live pinned download reported no changes. The offline suite passed 4,851 tests with 16 environment-gated skips; the staged, affected contracts passed 1,439 tests. A consultation smoke test used fresh HCI researcher and statistician subagents, each of which read its full profile and returned independent advice. Claude Code plugin validation passed with the existing root context and icon warnings. The monthly workflow passed actionlint and a mocked Git repository exercise covering no change, changed bundle, retry, deduplication and conflicting branch. The required remote quality check will run on the committed branch.
