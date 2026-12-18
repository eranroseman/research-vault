---
name: ask-a-scientist
description: Use when a user asks to consult a scientist or an agent needs specialist scientific or engineering judgment on a research question, study design, methods, interpretation, or second opinion
---

# Ask a scientist

Consult one or more AI specialists selected from the bundled [K-Dense scientific-agents catalog](references/catalog.json). The question, advice and synthesis stay conversational. The catalog and full profiles are available offline and their upstream revision is in [SOURCE.json](references/SOURCE.json).

## Select the specialists

Take the question and its relevant context, including stated constraints and any requested specialists. Honor a named specialist by resolving their profession or slug in the catalog. Ask a focused clarification if an ambiguous question or name would materially affect the consultation.

For questions without named specialists, read the complete compact roster (domain, profession and slug). Examine the work modes and summaries for the plausible matches before deciding. Choose one specialist for a focused question and complementary specialists when a question spans fields or calls for a second opinion. Explain why each fits the question. If the catalog has no exact match, say so and identify the closest relevant expertise.

Resolve `SKILL_DIR` to the directory of this loaded SKILL.md. Use the host's local JSON reader or the following Python standard-library query with `SKILL_DIR` set to that directory's absolute path. With no slugs it prints the entire roster, grouped by domain. To inspect particular candidates, append their exact catalog slugs as arguments after the catalog path and before the here-document redirection. The same query then returns their full catalog records. Page the roster if the host truncates its output.

```sh
python3 - "$SKILL_DIR/references/catalog.json" <<'PY'
import json
import sys
from itertools import groupby

with open(sys.argv[1], encoding="utf-8") as file:
    entries = json.load(file)["agents"]

if sys.argv[2:]:
    by_slug = {entry["slug"]: entry for entry in entries}
    for slug in sys.argv[2:]:
        if slug not in by_slug:
            raise SystemExit(f"Unknown specialist: {slug}")
        print(json.dumps(by_slug[slug], ensure_ascii=False))
else:
    entries.sort(key=lambda entry: (entry["domain"], entry["profession"]))
    for domain, specialists in groupby(entries, key=lambda entry: entry["domain"]):
        print(domain)
        for specialist in specialists:
            print(f"  {specialist['profession']} ({specialist['slug']})")
PY
```

Each valid catalog slug resolves to `SKILL_DIR/references/profiles/<slug>.md`. The catalog's `path` field records the upstream source path. Load full profiles only for selected specialists.

## Consult independently

Launch a fresh generic subagent per selected specialist using the host's delegation tool, with independent consultations in parallel where supported. Start an empty context instead of forking the current conversation where the host allows it. For each subagent, provide:

- The catalog profession, slug and resolved absolute profile path. Instruct it to read the entire profile before answering. If the subagent cannot access that file, provide the entire profile in its prompt.
- The user's original question and relevant supplied context, such as data, extracts or source locations, and the constraints that apply.
- A read-only consultation brief. Apply the profile as scientific reasoning guidance within the question's scope and the host and vault's instructions. Research evidence where the question requires it and available tools permit it. Answer independently, identifying recommendations, rationale, assumptions, uncertainties and sources actually consulted. Report limitations and identify references that still need checking.

Keep each consultation independent of fellow consultants' answers. Wait for all dispatched consultations. If a profile cannot be read, a consultation fails, or the host cannot launch fresh subagents, report the limitation and any successful responses. Where useful, provide direct profile-guided advice based on a profile you have read in full, explicitly labeled as such.

## Return the advice

Name the specialists and why they were chosen, with the bundled upstream revision. Attribute each specialist's main advice and reasoning. For multiple responses, synthesize agreement and disagreement, and retain meaningful qualifications, uncertainties and open questions. Answer the actual question concisely, including next steps supported by the consultation when useful.

The responses are AI specialist reasoning. A profile's references are leads for checking. Cite only sources actually consulted and identify unverified references as leads. Within a research-vault project, the person's source selection, capture and citation verification govern any resulting claim in the vault. Agreement among AI specialists has the same evidence status as an individual agent's analysis. The consultation writes no vault state.

## Examples

- "Ask an observational astronomer how I should interpret unevenly sampled light curves." Resolve Observational Astronomer and consult that profile.
- "Consult a scientist about how to analyze censored survival data." Compare the relevant statistics and clinical profiles and select the closest match for the study context.
- "Ask a scientist how to design a clinical trial and analyze the primary endpoint." A Clinical Trial Scientist and a Biostatistician can address complementary aspects and identify trade-offs.
