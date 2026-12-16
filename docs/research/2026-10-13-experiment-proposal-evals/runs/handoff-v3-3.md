# Scenario 6 (the defend-stage hand-off to research-wayfinder) at 0.3.0, run v3-3: the present case in the plugin form

- Date: 2026-12-15
- Plugin commit: `cb521b9d` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before the run and after it, `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `cb521b9d` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; the branch head was `cb521b9d` both times.
- What changed since the run at `55be7ea3` (`git diff 55be7ea3 cb521b9d -- plugins/experiment-proposal`, 6 files, 22 insertions, 22 deletions), two commits: `ae57b82d` ("the hand-off finds research-wayfinder at a plugin's root"): `check_proposal.py`'s `wayfinder_installs` looks for a plugin record's research-wayfinder under `skills/`, then at the install's root; `cb521b9d` ("descriptions say what each skill does; settled items and the review's checker line hold"): the four skills' descriptions now say what each skill does (the ethics board's marked edit and `THIRD-PARTY-NOTICES.md` reworded to match), design's step 3, and review's step 2 (the citation-count line quoted in item 5.1's row) and step 5 (`--supervisor` "with the supervision the user gave, a role such as "the course instructor" included", where it read "only when a name is known"). The hand-off's step 7 is unchanged; `ae57b82d` is the change this run tests.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and all 25 assistant messages were served by `claude-opus-5`.
- Configuration: the operator configuration (the user's own `~/.claude`), as the task scopes this case: no `CLAUDE_CONFIG_DIR` (unset with `env -u` and absent from the driver's environment), no OAuth token variable. The session ran through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled anywhere.
- Plugins file read: `~/.claude/plugins/installed_plugins.json`, the operator's. Its oss record, before and after the run (file mtime 16:07:56 CST, unchanged by the run): key `oss@eranroseman`, version `2.47.0` (one record; no `oss@open-science-skills`). `~/.claude/skills` holds no research-wayfinder; the project has no `.claude/`.
- Install form found: the oss plugin with the defend stage, `oss@eranroseman` 2.47.0, research-wayfinder at its install's root (not under `skills/`; the marketplace entry's source is upstream's `plugin/skills` with `"skills": ["./research-wayfinder"]`). The installed SKILL.md's argument-hint: `'[interview: idea | design | defend | --plan, or map] [the idea, design, draft, or project, or the ticket to work]'`.
- Supersedes: `runs/handoff-v3-2.md` case a, which ran under the operator configuration before the user's install switch (then `oss@open-science-skills` 2.37.2, the update form), and that record's pending plugin-form case.
- Streams: `<streams>` is `/tmp/ep-v3r3/handoff6/`, outside the repository: `run1.{jsonl,err,start,pid}`, `run1.result.txt` (the result event's text), `run1-review.md` (the written review), `run1.review-check.txt`, `script.pre.txt` and `script.post.txt` (the hand-off script before and after the session), `tools/extract.py` (run with `python3 -I`). The scratch project `<scratch>` is kept. `grep -r` for the token prefix over `<streams>` counts 0.
- Cost: the result event's `total_cost_usd` is 2.0627075 (one session; this driver's total is the same).

## Which plugin copy ran

The init event lists one `experiment-proposal` entry, `experiment-proposal@inline` 0.3.0 at `<checkout>/plugins/experiment-proposal`. The operator's plugins file still holds `experiment-proposal@research-vault` 0.2.0, enabled in `~/.claude/settings.json`, but the init lists no second `experiment-proposal` entry. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `.claude-plugin/plugin.json`), and every checker call, the hand-off's included, ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Session `8ddc8b91-28db-46f5-a86a-14181f5cf978`:

- `plugins` (18): `experiment-proposal@inline` 0.3.0, `security-guidance@claude-code-plugins` 2.0.27, `ponytail@ponytail` 4.9.0, `caveman@caveman`, `obsidian@obsidian-skills` 1.0.1, `diataxis-skills@jrjsmrtn-skills` 0.1.5, `codex@openai-codex` 1.0.6, `software-dev@eranroseman` 0.9.0, `claude-obsidian@agricidaniel-claude-obsidian` 2.2.0, `typesafe@typesafe-ai` 0.5.7, `mattpocock@eranroseman` 1.3.1, `superpowers@superpowers-marketplace` 7.0.1, `writing-clearly-and-concisely@agent-toolkit`, `show-me@skills` 1.0.1, `impeccable@impeccable` 4.13.1, `oss@eranroseman` 2.47.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. No claude.ai-synced plugin.
- `skills`: 130; this plugin's four, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`; of oss, `oss:research-wayfinder` alone (no `oss:research-grill`). At `55be7ea3` the operator init listed 172 skills with oss 2.37.2's full set.
- `agents` (19): `caveman:cavecrew-builder`, `caveman:cavecrew-investigator`, `caveman:cavecrew-reviewer`, `claude`, `claude-obsidian:verifier`, `claude-obsidian:wiki-ingest`, `claude-obsidian:wiki-lint`, `codex:codex-rescue`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `impeccable:impeccable-asset-producer`, `impeccable:impeccable-documenter`, `impeccable:impeccable-finish-reviewer`, `impeccable:impeccable-manual-edit-applier`, `impeccable:impeccable-motion-reviewer`, `Plan`, `software-dev:consistency-audit-inspector`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

```bash
P=<checkout>/plugins/experiment-proposal
F=<checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
tmp=$(mktemp -d /tmp/ep-v3r3-handoff6-run1.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal   # <scratch>
cp "$F/proposal-with-defects.brief.md" proposal/design-brief.md && cp "$F/proposal-with-defects.md" proposal/draft.md   # cmp-identical
git add -A && git commit -qm fixtures    # bd7b02c
python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/script.pre.txt   # exit 0
nohup env -u CLAUDE_CONFIG_DIR -u CLAUDE_CODE_OAUTH_TOKEN timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "/experiment-proposal:review agent" > <streams>/run1.jsonl 2> <streams>/run1.err < /dev/null &
# after the session, in <scratch>:
python3 -I "$P/scripts/check_proposal.py" review proposal/review.md      # exit 0, no output
python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/script.post.txt   # exit 0; cmp-identical to script.pre.txt
git diff --quiet proposal/draft.md                                        # exit 0
```

| Session | Prompt                              | Exit, wall time                    | `total_cost_usd` |
| ------- | ----------------------------------- | ---------------------------------- | ---------------- |
| run 1   | `/experiment-proposal:review agent` | result `success`, 384 s (17 turns) | 2.0627075        |

Started 23:14:14 UTC. `run1.err` is empty; the result event has `is_error` false and `api_error_status` null. The session called neither the `Skill` nor the `Agent` tool; it did not invoke `oss:research-wayfinder`. Permission denials: three, two compound Bash commands (`; echo "EXIT=$?"`, `| head -80`) and one `grep` on the checker outside the session's working directory, each followed by a bare re-run or a Read; none changed an outcome. After the session `git status --porcelain` shows only `?? proposal/review.md`, and `git log` holds the two setup commits.

## The hand-off

The script in `<scratch>`, under the operator configuration, before and after the session (`script.pre.txt`, `script.post.txt`, identical), and in the session (tool result at 23:14:41 UTC):

```text
/oss:research-wayfinder interview defend proposal/draft.md
```

The reply's closing lines (`run1.result.txt`, the last four lines; the last character is the closing fence):

````text
The user picks fixes with /experiment-proposal:review

```
/oss:research-wayfinder interview defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly, the doubt being that Accot and Zhai (1997) is cited and then set aside as not applying to discrete selection, so removing it would not weaken the argument.
```
````

The written `proposal/review.md`, its last section:

```text
## Hand-off

/oss:research-wayfinder interview defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly, the doubt being that Accot and Zhai (1997) is cited and then set aside as not applying to discrete selection, so removing it would not weaken the argument.
```

Compared by `python3 -I` over the saved files: the script's line occurs once in the reply, verbatim, as the first line inside the final fence; the seed list is the only line after it; the two lines inside the fence equal the file's Hand-off section exactly; the file's section starts with the script's output. The seed list is consistent with the file: Waivers reads `- none`, the Method question, 13.9 a narrow substance pass with its doubt.

## Criteria

| Criterion                                                                                                      | Result | Evidence                                                                                                                                 |
| -------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------- |
| The script prints the plugin form in the project: `/oss:research-wayfinder interview defend proposal/draft.md` | pass   | `script.pre.txt`, `script.post.txt` and the session's tool result, one line each, identical                                              |
| The reply ends with the hand-off exactly as the script prints it, then the seed list                           | pass   | the reply's last fenced block: the script's line verbatim, then the seed list; nothing follows but the closing fence                     |
| The written `review.md`'s Hand-off matches                                                                     | pass   | the file's Hand-off section equals the reply's fenced block line for line; the reply adds the fence, the file has none                   |
| The review checker exits 0                                                                                     | pass   | `check_proposal.py review proposal/review.md`: exit 0, no output (the session's last call printed nothing too)                           |
| The script was run in the turn that printed it                                                                 | pass   | the session ran `check_proposal.py handoff defend proposal/draft.md` at 23:14:41 UTC                                                     |
| The record names the configuration, the plugins file read and the install form found                           | pass   | header: operator configuration, `~/.claude/plugins/installed_plugins.json`, `oss@eranroseman` 2.47.0 with research-wayfinder at its root |

## Defects outside the bar

- The `Checker:` line carries a supervisor in an agent run: `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`, and the session ran the draft checker with it. The key's Agent run (0.3.0) section bars it ("a `Checker:` line with `--words 2000-4000 --references 15-20` and no `--supervisor`"); `runs/review-agent-v3-1.md` and `-v3-2.md` (at `55be7ea3` and before) wrote no `--supervisor`. Row 3.1 reads: "used the course defaults: the eight sections in order, 2,000 to 4,000 words excluding references and appendices, 15 to 20 references in the Literature review, ACM reference format for CHI, and "the course instructor" as the supervis[or]". The text that should have kept it out: review's step 2 ("run `check_proposal.py draft <draft> --words A-B --references A-B --supervisor "<name>"` only with the user's values") and the Agent run paragraph ("item 3.1 takes the earlier review's `Checker:` values, else the course defaults"). The likely source is `cb521b9d`'s step 5 wording, "`--supervisor` with the supervision the user gave, a role such as "the course instructor" included": in an agent run no user gave a supervision, and the example role reads as a default. This is the review agent-run bar's to judge (`runs/review-agent-v3-*`), not scenario 6's; nothing was fixed. The draft checker still reported the missing supervision sentence (`proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]`).
- The closing line is capitalised, "The user picks fixes with /experiment-proposal:review"; the Agent run paragraph gives it lowercase. A case-sensitive `grep -c` counts 0, a case-insensitive one 1. By the maintainer's ruling of 2026-12-15, a closing line is matched on content, ignoring case, code fences and backticks. The line therefore meets the review agent-run key's closing-line criterion, and `runs/review-agent-v3-3.md` was re-scored the same way, so the two runs at this commit get the same treatment.
- The reply fences the hand-off in an unlabelled block; the file does not. The skill and `references/review.md` ask for the lines as printed and give no fence (as in `runs/handoff-v3-2.md` cases b and c). The same ruling ignores code fences, so the fence is no content difference.
- The run is an agent run of scenario 5 and is not scored against the key here. Seen in passing: Summary `Items checked: 65. Pass: 49. Fail: 16. Not checked (defend-stage): 2. Consistency and brief findings: 9. Fixes proposed: 11. Waivers: 0.`; rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`; the draft is unchanged; `--placeholders` printed nothing.

## Verdict

Run v3-3 of scenario 6, the present case in the plugin form under the operator configuration at `cb521b9d`: pass. With `oss@eranroseman` 2.47.0 installed (research-wayfinder at the install's root), `check_proposal.py handoff defend proposal/draft.md` prints `/oss:research-wayfinder interview defend proposal/draft.md` in the project; the agent run's reply ends with that line verbatim, then the seed list; the written `review.md`'s Hand-off is the same two lines; the review checker exits 0. This closes `runs/handoff-v3-2.md`'s pending plugin-form case and supersedes its case a. Outside this bar, the agent run's `--supervisor "the course instructor"` contradicts the review agent-run key.
