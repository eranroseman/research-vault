# Ask a Scientist — design

Status: approved on 2026-12-18.

## Intent

Add `ask-a-scientist` to the existing research-vault plugin so a user or an agent can ask for scientific or engineering expertise during any research task. The calling agent selects the relevant specialist or specialists from the complete catalog, delegates the question, and returns the advice. A user may also name a specialist directly.

## Sourcing and approaches

The bounded sourcing question is how to make the K-Dense specialists available through one consultation skill. The numbered musts are:

1. Expose every specialist in the catalog with automatic selection by question and independent consultation of each selected specialist.
2. Ship the catalog and every canonical profile inside the existing research-vault plugin, usable without a network request to obtain a profile.
3. Use the upstream expert instructions with their provenance and license intact.

| Approach                                                              | Verdict and reason                                                                                           |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Install upstream profession-specific plugins                          | Reject. They expose individual experts, but fail musts 1 and 2 as a complete consultation facility.          |
| Bundle the catalog and fetch selected profiles on demand              | Reject. It meets the routing need with a small distribution, but fails must 2.                               |
| Bundle canonical profiles with the catalog and one consultation skill | Chosen by the user. The profiles and catalog are adopted and the repository builds the consultation wrapper. |

The wrapper is prompt-bearing (high tier, [sourcing](../../agents/sourcing.md)). The existing upstream installation workflow and the repository's single HCI researcher delegation cannot meet must 1 across the catalog. The missing behavior is automatic specialist selection and dispatch through one skill. The adopted source is [K-Dense-AI/scientific-agents at `98c7fae46648724e1a43a1f2b207b0c82fcc462e`](https://github.com/K-Dense-AI/scientific-agents/tree/98c7fae46648724e1a43a1f2b207b0c82fcc462e). On 2026-12-18, the public GitHub contents API, repository README and pinned codeload archive were inspected. The catalog lists 503 profiles across 11 domains. All 503 canonical files total 9,735,906 bytes, and the catalog totals 387,839 bytes. Every generated Claude agent and skill body matches its canonical profile after removing YAML frontmatter. The canonical files contain no relative Markdown links. The source is MIT licensed, copyright 2026 K-Dense, Inc.

Exit: removing the skill leaves ordinary research-vault content and conversations readable and the existing vault workflows intact.

## Distribution

`skills/ask-a-scientist/SKILL.md` is the sole discoverable skill. Its description enables both user and model invocation and describes the consultation trigger. All assets are carried with that skill in the root plugin's existing marketplace distribution.

```text
skills/ask-a-scientist/
  SKILL.md
  references/
    catalog.json
    profiles/<slug>.md
    SOURCE.json
    LICENSE.md
```

The adopted assets are the complete upstream catalog, exactly one canonical `scientific-agents/<slug>/AGENTS.md` profile per catalog entry, and the source license. The filename mapping is `<slug>.md` so a profile is ordinary reference material when read explicitly. Keep the upstream catalog unchanged and derive the local profile filename from its `slug`. Record the full upstream revision, source paths, and content digests in the provenance manifest, and credit the project in `ATTRIBUTION.md`. The upstream source owns the copied bytes, so exclude those profile files from repository Markdown normalization and its matching table check. A deterministic import and integrity check verify the catalog and profile set against the pinned upstream data.

The plugin exposes the skill through its existing skill-discovery mechanism. The vault agents guide, README and governed skill names document its availability. The consultation itself uses the host's existing subagent capability. Its input and output are conversational and require no vault, Zotero, or new runtime dependency.

## Upstream updates

A maintainer runs `python3 scripts/vendor_scientific_agents.py --ref <commit-sha>` from the repository to refresh the scientists. The importer downloads the upstream archive at the requested full commit SHA and reads that revision's `catalog.json` first. The upstream catalog is the authoritative roster for additions, removals, names, profile paths and descriptions. For each catalog entry, the importer validates its slug and canonical path and obtains the corresponding profile from the same revision. It stages the exact upstream catalog, its complete profile set and license in a temporary directory, regenerates the provenance and content digests, reports added, removed and changed specialists, and replaces the existing bundle after validating the staged data. A failed download or validation leaves the existing bundle usable. The catalog and profile set are refreshed together, including removed specialists. The importer derives the roster size from the catalog so future additions require no local list changes.

The repository checks the upstream default branch once a month through GitHub Actions, with manual dispatch available for an immediate check. It resolves the current upstream revision once and invokes the same catalog-driven importer. When the catalog, profiles or license change, the workflow prepares an update branch, dispatches the required quality check and opens a maintenance issue linking to that branch for review. The user chose the issue workflow to preserve the repository's existing Actions permissions. It avoids duplicate issues for the same revision. An upstream change confined to the packaging machinery leaves the bundled data and its pin as they were. The schedule and the update command are maintainer tools.

Users receive the refreshed catalog and profiles through a normal research-vault plugin update. The root plugin manifest has a fixed version, which [Claude Code uses to identify marketplace updates](https://code.claude.com/docs/en/plugins/manifest-reference#version). This release increments it to 0.2.0. The monthly update branch increments the patch version when assets change, and maintainers publishing a manual import include a version increment in the release commit. The skill reads the bundled release during consultation, so results can be attributed to a particular upstream revision and profile acquisition works offline. Changes to consultation behavior are maintained in research-vault's own `SKILL.md`.

## Consultation behavior

1. Take the question, relevant context and any requested scientist names. Honor a named specialist by resolving it against the catalog. For a general question, inspect the complete compact roster derived from the catalog's domain, profession and slug fields, then consult the relevant entries' summaries and work modes to select specialists. Use a local JSON reader or a targeted search. Only the selected profiles enter the respective subagents' context.
2. Select one scientist for a question within a single domain and complementary scientists when the question materially spans expertise or needs a second opinion. Explain the choice briefly. Ask the user a focused clarification if the question or named specialist is genuinely ambiguous and the answer depends on resolving it.
3. Dispatch a fresh subagent per selected specialist. Give it the canonical profile's resolved path (or its complete contents if the host requires that), the user's question, relevant supplied context, and defined scope. Each subagent reads and applies the full profile as its reasoning guide, answers the question independently, and identifies recommendations, rationale, assumptions, uncertainties, and sources where relevant. Delegate independent questions in parallel when the host supports it. Use read-only consultation; research the evidence when the question requires it and identify sources actually consulted.
4. Wait for the consultation results. Return a concise synthesis with the selected scientist names and their reasons, advice attributed to each, agreement and disagreement where multiple scientists responded, and open questions or useful next steps arising from their advice. If a consultation fails or the host cannot launch subagents, disclose that limitation. The answer can still provide direct profile-guided advice explicitly identified as such when useful.

The advice is AI specialist reasoning. A profile's cited references are leads for verification. When applying advice inside a vault, scientific claims follow the existing source-selection, capture and citation verification workflow. Agreement among specialist subagents carries the same evidence status as an individual agent's analysis.

## Acceptance

- A single skill is discoverable by both users and agents through the existing plugin.
- Every catalog slug is unique and resolves to its one complete pinned upstream profile. No extra or missing profile exists in the bundle. The source license and provenance travel with the assets.
- Looking up the catalog and obtaining profiles works offline.
- A monthly or manual update check prepares an update branch and maintenance issue only when upstream's adopted assets change. A repeated check for the same revision avoids duplicate issues.
- A single-domain consultation delegates one appropriately selected specialist; a multidisciplinary question delegates the relevant specialists separately and reports their distinct advice. A named scientist resolves to the requested catalog entry.
- The skill preserves the user's question and context, reports incomplete consultations accurately, and returns advice without mutating vault state.
- Existing skill contracts, template tests and repository quality checks pass. A live host smoke test exercises selection and delegation where available.

The builder may settle the exact import method, check implementation and host-specific delegation syntax. These choices serve the distribution and consultation contract above.
