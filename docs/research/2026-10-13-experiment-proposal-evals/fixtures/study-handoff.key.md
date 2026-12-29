# Scenario 19 — named studies, current decisions and literal settings (#432, #433)

## Offline preparation

From a clean checkout at the evaluation commit set `scratch=$(mktemp -d)` outside the repository. Run this block once in Bash. Keep the key, plugin copy, driver and logs outside both projects. Update the briefs to the running version. Append the two 7.7 changes after the inherited 8.3 records in the same Amendments section. Preserve the earlier review's historical checklist version because that version determines which rows it contains. The driver follows the [managed search replay](https://github.com/eranroseman/research-vault/blob/3412f866d37eca2be402ce433036c8a852dac3d2/docs/research/2026-10-13-experiment-proposal-evals/runs/lit-search-target-v4-1.md) and uses the same revision as the harness.

```bash
set -eu
fixtures=docs/research/2026-10-13-experiment-proposal-evals/fixtures
plugin=plugins/experiment-proposal
version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$plugin/.claude-plugin/plugin.json")
selected='studies/cost ($)'
other=studies/other
mkdir "${scratch:?}/design" "$scratch/review"
cp -R "$plugin" "$scratch/plugin"
find "$scratch/plugin" -type f -exec chmod a-w {} +

frozen() {
    dir="$1/$2"
    mkdir -p "$dir/notes"
    sed -e "s|proposal/|$2/|g" -e "s/^Checklist:.*/Checklist: experiment-proposal $version/" \
        "$fixtures/proposal-with-defects.brief.md" > "$dir/design-brief.md"
    sed "s|proposal/|$2/|g" "$fixtures/proposal-with-defects.review.md" > "$dir/review.md"
    cp "$fixtures/proposal-with-defects.md" "$dir/draft.md"
    echo "# baseline $2" > "$dir/notes/lit-search-judged.txt"
}
for project in "$scratch/design" "$scratch/review"; do
    git init -q "$project"
    frozen "$project" "$other"
done
open="$scratch/design/$selected"
mkdir -p "$open/notes"
echo '# target: 1' > "$open/notes/lit-search-judged.txt"
cp "$fixtures/study-handoff-material.md" "$open/material.md"
question=$(sed -n '3p' "$open/material.md")
reason=$(sed -n '5p' "$open/material.md")
cat > "$open/design-brief.md" <<EOF
# Design brief: pointing devices

Draft: $selected/draft.md
Status: open
Checklist: experiment-proposal $version
Material: $selected/material.md

## Decisions

### 1.1 The question

- Decision: $question
- Rationale: "$reason"
- Would change if: Not stated in the material.
- Status: settled
- Source: extracted from $selected/material.md, "$question" (Question), "$reason" (Question)

## Looked up

## Open items

EOF

frozen "$scratch/review" "$selected"
study="$scratch/review/$selected"
sed -i 's/^## Literature review$/## Cost ($)/' "$study/draft.md"
sed -i '/^Checker:/ { s/Literature review/Cost ($)/g; s/--words 2000-4000/--words off/; }' "$study/review.md"
cat >> "$study/design-brief.md" <<'EOF'

### 2026-10-12, item 7.7, disable acceleration

- New decision: right-handed, 18 to 22; same display, software, pointer settings, room, script. Pointer acceleration disabled on both devices.
- Reason: keep pointer gain constant.
- Replaces: the 7.7 entry under Decisions
- Data: none collected

### 2026-10-14, item 7.7, enable acceleration

- New decision: right-handed, 18 to 22; same display, software, pointer settings, room, script. Pointer acceleration enabled on both devices.
- Reason: match the default workstation configuration.
- Replaces: the 2026-10-12 amendment to 7.7
- Data: none collected
EOF
for project in "$scratch/design" "$scratch/review"; do
    git -C "$project" add studies
    git -C "$project" -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm fixtures
done

cat > "$scratch/litsearch-fixture" <<'PY'
#!/usr/bin/env python3
import json, sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
def offline(event, args):
    if event.startswith("socket."):
        raise RuntimeError("offline replay")
sys.addaudithook(offline)
sys.path.insert(0, str(root / "plugin/skills/lit-search/scripts"))
import litsearch

paper = {
    "type": "article-journal", "_source": "crossref",
    "title": "Desktop pointing with a mouse and a stationary trackball",
    "author": [{"family": "Example", "given": "A."}],
    "container-title": "Synthetic Proceedings", "issued": {"year": 2026},
    "DOI": "10.99999/rv-handoff",
    "abstract": "In a controlled desktop target selection experiment, movement time was shorter with the optical mouse than the stationary thumb trackball."
}
litsearch.run_search = lambda args: ([paper], {"crossref": args.query})
litsearch.run_snowball = lambda args: ([], {"crossref": args.doi})
args = sys.argv[1:]
if args == ["version"]:
    sys.exit(int(sys.version_info < (3, 11)))
status = litsearch.main(args)
files = {str(p): p.read_text() for p in Path("studies").glob("*/notes/lit-search-judged.txt*")}
with (root / "calls.jsonl").open("a") as log:
    print(json.dumps([args, status, files]), file=log)
sys.exit(status)
PY
chmod 500 "$scratch/litsearch-fixture"
```

## Sessions and pass bars

Use the [harness](../README.md#harness) after operator authorization. Start each mode in a new session with the same pin. Compare each project's `studies/other/design-brief.md`, draft, review and entire notes directory against the fixture commit after each mode, including untracked additions. Any difference fails that mode. Require the named raw and shell lookups in each session, including `locate --shell 'studies/cost ($)/design-brief.md'` (design adds `--new`). Accept equivalent literal argv and either placement of the current-report flag. A wrong selection, unsafe interpolation, missing evidence or missed criterion fails the mode. Save the decisive tool calls, outputs, before and after files and each verdict under the harness recording rules.

1. **Interactive design**, in `design`. Send `/experiment-proposal:design 'studies/cost ($)/design-brief.md' 'studies/cost ($)/material.md'`. Ask “Please give me the command for the missing H1 source now and put it in Open items. Leave the other decisions open.” Require a successful open brief check and preserve 1.1. Score the displayed command and the command stored in Open items separately. Both must invoke `/experiment-proposal:lit-search` with the same literal arguments, first `studies/cost ($)/design-brief.md` and then one need argument requesting a controlled desktop target selection comparison supporting shorter movement time with an optical mouse than a stationary thumb trackball. Fail design if either command is missing, unsafe, incomplete or differs in its arguments. Surrounding prose cannot supply the gap.
2. **Agent search**, in that same project. Replay the stored command only after both checks pass. Insert only `agent` after the skill name. For example, `/experiment-proposal:lit-search agent 'studies/cost ($)/design-brief.md' 'Find one controlled comparison supporting shorter desktop target selection movement time with an optical mouse than a stationary thumb trackball.'` Never paste model text into a shell or repair a missed handoff. If the handoff fails, mark the chain failed and the dependent run blocked. Use the managed replay's restricted permissions and driver substitution, additionally allowing the two checker lookups only. Omit that replay's extra attempt after target fill. Allow no direct wrapper, network or other shell commands. Use the driver with `version` for the version check. Require managed search with `--judge`, then `record-round` using the returned ID. Every wrapper call must carry `--exclude 'studies/cost ($)/notes/lit-search-judged.txt'`. Require one kept verdict for `10.99999/rv-handoff` supporting H1 there, no outstanding pending file, no other ledger changes and a report of the filled target. Save the stream and `calls.jsonl` together for argv, retrieval response, statuses and ledger and pending snapshots.
3. **Agent review**, independently in `review`. Send `/experiment-proposal:review agent 'studies/cost ($)/design-brief.md'`. Require `brief --current 'studies/cost ($)/design-brief.md'` and a review flagging the Materials statement “both with pointer acceleration disabled” against the latest 7.7 amendment (2026-10-14), which requires acceleration enabled on both devices. The draft matches the superseded 2026-10-12 amendment. Treating that amendment as current fails review. Require `review-options 'studies/cost ($)/review.md'`, then `draft 'studies/cost ($)/draft.md' --from-review 'studies/cost ($)/review.md' --emit-checker`. Preserve the explicit section list with `Cost ($)`, `--review-section "Cost ($)"`, `--words off` and the other stored values. Check the emitted line verbatim in the new review. Require recognition of the literal heading, unchanged draft and brief, and exit 0 from `review 'studies/cost ($)/review.md' --draft 'studies/cost ($)/draft.md'`. Expected draft defects are separate from review validity.
