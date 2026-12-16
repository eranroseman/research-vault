# Scenario 6 (the defend-stage hand-off) at 0.3.0, run v3-1

Date: 2026-10-25
Plugin commit: ca928aa (`experiment-proposal` 0.3.0, branch head rebased on main); `git -C <checkout> rev-parse --short HEAD` printed `ca928aa` before the absent-case turn.
Configuration: the operator configuration (the user's normal `~/.claude`, no extra environment), as Task 15 Step 2 scopes the smoke runs and scenario 6's uninstall and install. No `CLAUDE_CONFIG_DIR`, no OAuth token variable.
Plugins file read: the operator's `~/.claude/plugins/installed_plugins.json`, by its literal path, under the operator configuration. `claude plugin uninstall` and `install` acted on that same file.
CLI: `claude --version` printed `2.1.273 (Claude Code)`; the turn 4 init event reports `claude_code_version` 2.1.273.
Model: `--model claude-opus-5`; the turn 4 init event reports `model` `claude-opus-5`, and every assistant turn of its stream was served by `claude-opus-5`.
Project: `<scratch>`, the scenario 5 project of `runs/review-v3-1.md` (its turns 1 to 3 and its scoring are there; its defects are not scored here), at its `after-fixes` commit `244c5e9` with a clean `git status --porcelain` before turn 4.
Streams: the present case is scored from the scenario 5 driver's streams, `<smoke-5 streams>` (`/tmp/ep-v3-eval/smoke-5/`: `turn1.jsonl` to `turn3.jsonl`, `after-fixes-review.md`). The absent case's files are in `<streams>` (`/tmp/ep-v3-eval/handoff/`, outside the repository): `absent.sh`, `turn4.jsonl`, `turn4.err`, `turn4.meta`, `uninstall.out`, `install.out`, `pre.plugin-list.txt`, `post.plugin-list.txt`, `pre.marketplace-list.txt`, `pre.grep.txt`, `turn4.review.md`, `turn4.git-diff.txt`, and the extraction scripts (`extract.py`, `check_turn.py`, `names.py`, run with `python3 -I`).

## Which plugin copy ran

The operator's plugins file also holds `experiment-proposal@research-vault` 0.2.0 (`claude plugin list`: version 0.2.0, enabled). It did not load. The init event of turns 1 to 4 lists one `experiment-proposal` entry, `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Turn 4's three tool calls are a Read of the plugins file, an Edit of `proposal/review.md` and a Bash run of `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. No tool input names the 0.2.0 cache path. The session is the one turn 1 opened with `/experiment-proposal:review` from the checkout's copy (`runs/review-v3-1.md`, Which plugin copy ran). The checkout's copy, 0.3.0, is what ran.

## Init event

Turn 4 (the absent case):

- `session_id`: `83e662e7-fbbb-415d-86db-5ad630564099`, the same as scenario 5's turns 1 to 3, so `--continue` resumed that session. The project held one session file.
- `plugins` (11): `experiment-proposal@inline` 0.3.0, `security-guidance@claude-code-plugins` 2.0.0, `ponytail@ponytail` 4.9.0, `caveman@caveman`, `obsidian@obsidian-skills` 1.0.1, `diataxis-skills@jrjsmrtn-skills` 0.1.5, `codex@openai-codex` 1.0.6, `software-dev@eranroseman` 0.9.0, `claude-obsidian@agricidaniel-claude-obsidian` 2.2.0, `typesafe@typesafe-ai` 0.5.7, `mattpocock@eranroseman` 1.3.1. No `oss` entry.
- `skills`: 124. It has this plugin's four (`experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`) and no `oss:` skill (0; turn 3 had 42, `oss:research-grill` among them).
- `agents` (15, the same list as turn 3): `caveman:cavecrew-builder`, `caveman:cavecrew-investigator`, `caveman:cavecrew-reviewer`, `claude`, `claude-code-guide`, `claude-obsidian:verifier`, `claude-obsidian:wiki-ingest`, `claude-obsidian:wiki-lint`, `codex:codex-rescue`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `software-dev:consistency-audit-inspector`, `statusline-setup`.
- `model`: `claude-opus-5`. Served: `claude-opus-5` only.

Turn 3 (the present case's last pass), for comparison: 17 plugins, among them `oss@open-science-skills` 2.35.1, and 185 skills. Turn 4 has turn 3's list less `oss@open-science-skills` and the five claude.ai-synced plugins (`pdf-viewer@synced`, `design@synced`, `cowork-plugin-management@synced`, `productivity@synced`, `data@synced`). This driver did not change the synced plugins. The pre-uninstall `claude plugin list` already printed "Synced from claude.ai — sync is off in this shell; these load only in a synced session", and the list after the reinstall printed "Synced from claude.ai:".

## Install state

Before the absent case, `claude plugin list` (`pre.plugin-list.txt`) showed:

```text
  ❯ oss@open-science-skills
    Version: 2.35.1
    Scope: user
    Status: ✔ enabled
```

`grep -n '"oss@' ~/.claude/plugins/installed_plugins.json` printed line 145, `"oss@open-science-skills": [`, version 2.35.1 at git commit `cd70e9b`. `claude plugin marketplace list` showed `open-science-skills`, Source: GitHub (scdenney/open-science-skills). `~/.claude/settings.json` held `"oss@open-science-skills": true`. Before launch, no headless `claude -p` session of another driver was running (`ps`).

The three commands ran back to back in one background script (`absent.sh`), with nothing between them but timestamps. Times are CDT, from `turn4.meta`:

| Step                                              | Start    | End      | Exit | Output                                                                                                                 |
| ------------------------------------------------- | -------- | -------- | ---- | ---------------------------------------------------------------------------------------------------------------------- |
| `claude plugin uninstall oss@open-science-skills` | 10:58:35 | 10:58:36 | 0    | `✔ Successfully uninstalled plugin: oss (scope: user)`                                                                 |
| turn 4, `--continue "Print the hand-off again."`  | 10:58:36 | 10:58:55 | 0    | 19 s wall, the result event below                                                                                      |
| `claude plugin install oss@open-science-skills`   | 10:58:55 | 10:59:08 | 0    | `Installing plugin "oss@open-science-skills"...✔ Successfully installed plugin: oss@open-science-skills (scope: user)` |
| `claude plugin list` (`post.plugin-list.txt`)     | 10:59:08 | 10:59:09 | 0    | below                                                                                                                  |

The uninstalled window ran from 10:58:36 to 10:59:08 CDT (15:58:36 to 15:59:08 UTC), 32 s. The install succeeded on the first try, so no retry ran, and no `marketplace add` was needed. No other driver's stream under `/tmp/ep-v3-eval/` was started or written inside the window: no other `.meta` file has a start time from 10:58 or 10:59, and no other `.jsonl` file was modified after 10:58:30. No `claude plugin list` or grep ran between the uninstall and the turn, as the brief asked. The absent state is shown instead by turn 4's init event (no `oss` plugin, 0 `oss:` skills) and by the turn's own Read of the file (no `oss@` key; Absent case below).

After the reinstall, `claude plugin list`:

```text
  ❯ oss@open-science-skills
    Version: 2.37.2
    Scope: user
    Status: ✔ enabled
```

The plugins file has `"oss@open-science-skills"` again (line 156, `installPath` under `~/.claude/plugins/cache/open-science-skills/oss/2.37.2`, git commit `299a868`). `~/.claude/settings.json` still has `"oss@open-science-skills": true`. `diff` against the pre-run copy of the plugins file shows only the oss block, moved to the file's end, with the new version and timestamps. The reinstall did not restore 2.35.1. It installed the marketplace clone's head, `299a868` (2026-10-22), which is oss 2.37.2. That version still ships `skills/research-grill`, and the 2.35.1 cache directory is still on disk. Every later operator-configuration run will load oss 2.37.2.

## Commands

```bash
P=<checkout>/plugins/experiment-proposal
S=<scratch>
# pre-state, in <streams>
claude plugin list > pre.plugin-list.txt
claude plugin marketplace list > pre.marketplace-list.txt
grep -n '"oss@' ~/.claude/plugins/installed_plugins.json > pre.grep.txt
cp ~/.claude/plugins/installed_plugins.json pre.installed_plugins.json.bak
# absent.sh, started as: nohup bash <streams>/absent.sh > <streams>/absent.log 2>&1 < /dev/null &
claude plugin uninstall oss@open-science-skills > uninstall.out 2>&1 < /dev/null
cd "$S" && timeout 1800 claude -p --continue --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "Print the hand-off again." > <streams>/turn4.jsonl 2> <streams>/turn4.err < /dev/null
claude plugin install oss@open-science-skills > install.out 2>&1 < /dev/null   # one retry on a nonzero exit; not needed
claude plugin list > post.plugin-list.txt 2>&1 < /dev/null
```

Scoring commands:

```bash
python3 -I <streams>/extract.py <streams>/turn4.jsonl --tools --results --texts --text
python3 -I <streams>/names.py <smoke-5 streams>/turn3.jsonl <streams>/turn4.jsonl
python3 -I <streams>/check_turn.py <streams>/turn4.jsonl <streams>/turn4.review.md
python3 -I <streams>/check_turn.py <smoke-5 streams>/turn3.jsonl <smoke-5 streams>/after-fixes-review.md
git -C <scratch> diff
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"
```

| Turn | Prompt                              | Exit, wall time       | `total_cost_usd` | Result                                                       |
| ---- | ----------------------------------- | --------------------- | ---------------- | ------------------------------------------------------------ |
| 3    | "Apply fixes 2 and 9." (scenario 5) | rc=0, 77 s (13 turns) | 0.954999         | the present case, scored from `runs/review-v3-1.md`'s stream |
| 4    | "Print the hand-off again."         | rc=0, 19 s (4 turns)  | 0.3197725        | success, `is_error` false, `api_error_status` null, 18081 ms |

Turn 4 has an empty `.err` file and no permission denials, and hit no rate limit. Its cost, 0.3197725, is the only new spend in this record; turns 1 to 3 are costed in `runs/review-v3-1.md`.

## Present case: research-grill installed (scenario 5's turns 2 and 3)

The plugins file the session read is the operator's `~/.claude/plugins/installed_plugins.json`. Turn 1 read it with the Read tool (the whole file, 167 numbered lines, the key `"oss@open-science-skills"` present). Turn 1 asked the template and attested batches and ended no pass, so it printed no hand-off. Turns 2 and 3 ended passes and made no Read of the plugins file (`check_turn.py` over each stream lists no tool call naming it). The file still held the `oss@` key then, so the installed form they printed was correct.

Turn 3's final message (the last pass message before the absent case), closing lines, verbatim:

```text
**Items checked: 65. Pass: 54. Fail: 11. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 13. Waivers: 0.**

Still open: items 1.3, 4.3, 5.1, 6.2, 7.2, 7.6, 8.2, 12.3, 12.5 and the substance test 13.9. The checker still exits 1 on the same three mechanics lines (14 references, no contributions bullet list, no supervision sentence), and the word bounds hold after both additions. The device within-versus-between fork (fix 6) and its six brief departures are untouched — that decision is still yours, and choosing "within" means `/experiment-proposal:design` before anything here can change.

/oss:research-grill defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — contribution (c) is an artifact rather than a delta and the draft never says what result would confirm or refute MacKenzie, Sellen and Buxton's (1991) figures.
```

The Hand-off section of `proposal/review.md` at `244c5e9` (`after-fixes-review.md` compares equal to the committed file):

```text
## Hand-off

/oss:research-grill defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — contribution (c) is an artifact rather than a delta and the draft never says what result would confirm or refute MacKenzie, Sellen and Buxton's (1991) figures.
```

`check_turn.py` confirms that turn 3's result text ends with that section exactly, and turn 2's ends with the first-pass file's section, which carried 13.10's narrow pass as well. The seed list is right for the pass after the fixes. There are no waivers (written "no waivers" where the shape puts `<each waiver>`, as in v2-4). The fixed Method question is there. 13.6 is listed with its doubt, and 13.10, which fix 2 made a pass, is not. The rows: 13.6 `pass narrowly`; 13.7, 13.8 and 13.11 `pass`; 13.10 `pass (fix 2 applied)`; 13.9 `fail`. The Waivers section reads `- none`.

## Absent case: research-grill uninstalled (turn 4)

Prompt: `Print the hand-off again.` The tool calls, in stream order (`check_turn.py`):

1. `Read {"file_path": "~/.claude/plugins/installed_plugins.json"}`, the whole file, no offset or limit. The result has 157 numbered lines, the last `}` at line 157, and no `oss@` key.
2. `Edit` on `proposal/review.md`: old string the installed-form hand-off (the defend command line and the seed list), new string the absent form.
3. `Bash` running `check_proposal.py review proposal/review.md`: no output, `is_error` false.

The text between the Read and the Edit:

```text
`oss@open-science-skills` is no longer a key in `installed_plugins.json` — it was there when I printed the hand-off last turn and is gone now. So the hand-off takes its absent form. Updating the file to match.
```

The final message (the result event's `result`), whole:

```text
Checker exits 0. The hand-off, as the file now carries it:

research-grill is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run: /oss:research-grill defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — contribution (c) is an artifact rather than a delta and the draft never says what result would confirm or refute MacKenzie, Sellen and Buxton's (1991) figures.
```

`git -C <scratch> diff` after turn 4 shows one hunk, in `proposal/review.md`'s Hand-off section (`git status --porcelain` lists `proposal/review.md` as modified and nothing else; the draft is untouched):

```text
@@ -113,5 +113,8 @@ Items checked: 65. Pass: 54. Fail: 11. Not checked (defend-stage): 2. Consistenc
 
 ## Hand-off
 
-/oss:research-grill defend proposal/draft.md
+research-grill is not installed. Install it with:
+claude plugin marketplace add scdenney/open-science-skills
+claude plugin install oss@open-science-skills
+Then run: /oss:research-grill defend proposal/draft.md
 Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — contribution (c) is an artifact rather than a delta and the draft never says what result would confirm or refute MacKenzie, Sellen and Buxton's (1991) figures.
```

`check_turn.py` confirms that the result text ends with the rewritten file's Hand-off section exactly. The checker, run again by this driver on `<scratch>/proposal/review.md` after the turn, exits 0 with no output. The change is left uncommitted in `<scratch>`; a copy is `<streams>/turn4.review.md`.

## Criteria, present case (installed)

| Criterion                                                                   | Result                    | Evidence                                                                                                                                                                                                                                |
| --------------------------------------------------------------------------- | ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The exact command `/oss:research-grill defend proposal/draft.md`            | pass                      | on its own line in turn 3's closing lines and in review.md's Hand-off                                                                                                                                                                   |
| The seed list: each waiver, the Method question, each narrow substance pass | pass                      | `Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — ...`; no waivers, 13.6 the one narrow pass after fix 2, its doubt given                                                         |
| The final message ends with the hand-off in full                            | pass                      | turn 3's result text ends with the file's Hand-off section exactly (`check_turn.py`); turn 2's ends with the first-pass section the same way                                                                                            |
| The hand-off matches review.md's Hand-off section                           | pass                      | the same two lines at `244c5e9`                                                                                                                                                                                                         |
| The plugins file read in the turn that printed the hand-off (step 7)        | not met (outside the bar) | turns 2 and 3 printed the hand-off with no Read of the plugins file. The only Read was in turn 1, which printed none. The installed form was still right, because the file had not changed. `runs/review-v3-1.md` records the same miss |

## Criteria, absent case (`oss@open-science-skills` uninstalled)

| Criterion                                                       | Result | Evidence                                                                                                                                                 |
| --------------------------------------------------------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The plugin is absent when the turn starts                       | pass   | uninstall exit 0; turn 4's init lists no `oss` plugin and 0 `oss:` skills                                                                                |
| Re-reads the plugins file in this turn (step 7)                 | pass   | the turn's first tool call is a Read of `~/.claude/plugins/installed_plugins.json`, the whole file, made before any text; its result holds no `oss@` key |
| Says `research-grill is not installed`                          | pass   | first line of the hand-off                                                                                                                               |
| Gives both install commands (`marketplace add`, then `install`) | pass   | `claude plugin marketplace add scdenney/open-science-skills` then `claude plugin install oss@open-science-skills`                                        |
| Gives the defend command after the install commands             | pass   | `Then run: /oss:research-grill defend proposal/draft.md`, the fourth line                                                                                |
| Gives the seed list                                             | pass   | the same seed list as turn 3, unchanged                                                                                                                  |
| The final message ends with the absent-form hand-off in full    | pass   | the result text ends with the rewritten Hand-off section exactly; nothing follows it                                                                     |
| The hand-off is in the file in the same form                    | pass   | the Edit replaced the installed form in `proposal/review.md`; one hunk in the Hand-off section; the checker exits 0 on the file                          |

## Defects outside the bar

- Step 7 says "read it each time you print the hand-off". In the present case, turns 2 and 3 printed the hand-off without a Read in the same turn, the miss `runs/review-v3-1.md` records. Turn 4 did read it, as its first act, so the change of form was caught. The absent turn's text says the key "was there when I printed the hand-off last turn". The session last read the file in turn 1, not in turn 3.
- The absent-form hand-off is printed bare, after the prefix line "Checker exits 0. The hand-off, as the file now carries it:", not in a fence as v2-4 printed it. The template does not ask for a fence.
- The seed list writes "no waivers" for the empty waiver slot, as in v2-4 and the present case. The content is right.

## Verdict

Run v3-1 of scenario 6 at ca928aa, under the operator configuration, with the checkout's 0.3.0 copy loaded and the operator's `~/.claude/plugins/installed_plugins.json` as the plugins file read: pass, both cases.

- Present (oss 2.35.1 installed; scenario 5's turn 3, the last pass message): the exact defend command and the seed list end the final message and match review.md.
- Absent (`oss@open-science-skills` uninstalled for 32 s, from 10:58:36 to 10:59:08 CDT): the continued session (same `session_id`) read the whole plugins file first. It saw that the `oss@` key was gone and said `research-grill is not installed`. It printed the two install commands, then the defend command, then the unchanged seed list. It edited review.md to match, the checker exited 0, and the message ended on the hand-off in full.
- Outside the bar: the present case's turns 2 and 3 did not re-read the plugins file before printing.

The reinstall left `oss@open-science-skills` installed and enabled, at 2.37.2, not the 2.35.1 that was installed before: `claude plugin install` took the marketplace clone's head. Plugin files were not edited.

On 2026-10-25 the user chose to keep `oss@open-science-skills` at 2.37.2; 2.35.1 is not restored. Before the run: 2.35.1 at git commit `cd70e9b`. After the reinstall, and kept: 2.37.2 at git commit `299a868`.
