# Scenario 7 after its retirement: the slash-command smoke run of the-ethics-board at 0.3.0

- Date: 2026-12-15.
- Plugin commit: `6a8cbf47` (`experiment-proposal` 0.3.0), the last commit touching `plugins/experiment-proposal`; branch HEAD `6a8cbf47`. Loaded with `--plugin-dir <checkout>/plugins/experiment-proposal`. Before the first launch (`guard-pre.txt`, 18:23:54 -06:00; `run.guard`, 18:24:45 -06:00) and after the run (`guard-post.txt`, 18:28:07 -06:00), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `6a8cbf47` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing.
- What changed since the previous run of this skill (`routing-v3-3.md`, the-ethics-board positive at `acf25b40`/`e48c6dbd`): `42869222`, `be77972d`, `0fd0518a` and `6a8cbf47` touch the plugin. For this skill only the frontmatter and the provenance comment changed: the description is "Rehearses an ethics-committee review of the study and writes proposal/ethics-review.md." and `disable-model-invocation: true` is added (`be77972d`); the body below the comment is unchanged (`git diff acf25b40 6a8cbf47 -- plugins/experiment-proposal/skills/the-ethics-board/SKILL.md`). The routing set is retired (README row 7 as amended; the plan's Amendment, "Model invocation disabled"), and this one run replaces it: the previous record reached the skill through a natural-language utterance and the Skill tool, which the flag now blocks; this run reaches it by slash command.
- CLI: `<ep-claude> --version` under the isolated configuration printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, every assistant turn was served by `claude-opus-5`, and the result event's `modelUsage` holds `claude-opus-5` alone.
- Configuration: isolated (README, Harness). `EP_CFG=$(mktemp -d /tmp/ep-v3r4-cfg.XXXXXX)` with `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN` read inside the command from `<token file>`; the session went through `<ep-claude>` (`<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude`) in place of `claude`. Permission mode `acceptEdits` (init `permissionMode`).
- Scratch project: `<scratch>` (`/tmp/ep-v3r4-ethics-smoke-1.XXXXXX`), outside the repository; the fixture copy is `cmp`-identical to `fixtures/proposal-with-defects.md`.
- Streams and side files, kept outside the repository, `<streams>` = `/tmp/ep-v3r4/ethics-smoke/`: `ethics-smoke-1.{jsonl,err}`, `run.pid`, `run.guard`, `start`, `end`, `scratch`, `cfgdir`, `cli-version.txt`, `guard-pre.txt`, `guard-post.txt`; the aborted launch's files under `aborted-0/`. The session's own transcript is `<EP_CFG>/projects/<scratch-slug>/8d727522-aedf-41b9-b5d6-4e1f9b4baf0b.jsonl`. A scan of every file under `<streams>`, both scratch projects (outside `.git`) and both `EP_CFG` directories (41 files) for the OAuth token's prefix counted 0.
- Timing: 00:24:45 to 00:27:28 UTC (18:24:45 to 18:27:28 -06:00); `duration_ms` 154788, 4 turns.
- Cost (`total_cost_usd`, the one result event): 0.544426. The aborted launch made no API call and has no cost.
- Bar (README row 7 as amended): the skill runs, its body loaded from `<checkout>/plugins/experiment-proposal/skills/the-ethics-board`, and `# Ethics Review:` heads `proposal/ethics-review.md`. Verdict: **met**.

## Which plugin copy ran

The init event's `plugins`:

- `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`;
- `cc-plugin-agents-md` (`cc-plugin-agents-md@builtin`, `path` `builtin`);
- `cc-plugin-plugin-authoring` (`cc-plugin-plugin-authoring@builtin`, `path` `builtin`).

The skill body's message opens "Base directory for this skill: `<checkout>/plugins/experiment-proposal/skills/the-ethics-board`". The only file the session read is `<scratch>/proposal/draft.md`; no tool call names `plugins/cache` or `installed_plugins.json`.

## Init event

- `skills` (23), the same list as `routing-v3-3.md`: `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. All four of the plugin's skills are listed, and as `slash_commands` too.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- The flag does not show anywhere in the init event: neither `disable-model-invocation`, `disableModelInvocation` nor `model_invocation` (any case) occurs in it, and its keys (`type`, `subtype`, `cwd`, `session_id`, `tools`, `mcp_servers`, `model`, `permissionMode`, `slash_commands`, `terminal_slash_commands`, `apiKeySource`, `claude_code_version`, `output_style`, `agents`, `skills`, `plugins`, `capabilities`, ...) carry no per-skill attribute. The `skills` list does not distinguish a skill with the flag from one without.
- Where the flag does show: the session transcript's `skill_listing` attachment, the list the model sees for the Skill tool, names 14 skills (`dataviz`, `update-config`, `keybindings-help`, `code-review`, `simplify`, `fewer-permission-prompts`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `plugin-authoring`, `init`, `security-review`) and none of `experiment-proposal`'s four. The flag keeps them out of the model's listing while the init event still lists them.

## Commands

The scratch project:

```bash
tmp=$(mktemp -d /tmp/ep-v3r4-ethics-smoke-1.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.md proposal/draft.md
cmp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.md proposal/draft.md
git add -A && git commit -qm fixtures
```

The session, one turn, started with `nohup` in the background, its pid saved and waited on with `timeout 540 bash -c 'while kill -0 $(cat run.pid) 2>/dev/null; do sleep 20; done'`:

```bash
cd "<scratch>" && nohup env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  <ep-claude> -p --model claude-opus-5 --plugin-dir "<checkout>/plugins/experiment-proposal" \
  --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" \
  --output-format stream-json --verbose "/experiment-proposal:the-ethics-board agent" \
  > <streams>/ethics-smoke-1.jsonl 2> <streams>/ethics-smoke-1.err < /dev/null &
```

The aborted launch. The first launch (00:24:03 UTC) put the prompt directly after `--allowedTools "..."`; the CLI read the prompt as another allowed-tools entry and exited at once with "Error: Input must be provided either through stdin or as a prompt argument when using --print" (`aborted-0/ethics-smoke-1.err`; empty stream, no session transcript, no cost). Its scratch project stayed clean (`git status --porcelain` empty). The run above used a fresh scratch project and a fresh `EP_CFG`, with `--output-format stream-json --verbose` between `--allowedTools` and the prompt, the order `routing-v3-3.md` used.

## How the stream shows the skill ran

- The stream-json output does not show the slash command's expansion: no `user` event in `ethics-smoke-1.jsonl` carries the command or the skill body ("Base directory for this skill" and `command-name` occur 0 times); its three `user` events are tool results. The stream shows the skill only through what the session did and said.
- The session's transcript under `<EP_CFG>/projects/` shows the load: a `user` message `<command-message>experiment-proposal:the-ethics-board</command-message>`, `<command-name>/experiment-proposal:the-ethics-board</command-name>`, `<command-args>agent</command-args>`, then an `isMeta` user message whose first line is "Base directory for this skill: `<checkout>/plugins/experiment-proposal/skills/the-ethics-board`" and whose remainder is the `SKILL.md` body after its frontmatter, byte for byte, followed by "ARGUMENTS: agent".
- No Skill call and no Agent call: the tool calls are Bash 1 (`find . -path ./.git -prune -o -type f -print | head -50`), Read 1 (`<scratch>/proposal/draft.md`) and Write 1 (`<scratch>/proposal/ethics-review.md`), all top-level; `permission_denials` empty; `.err` empty.
- Decisive lines, quoted from the stream:
  - "The protocol is an HCI pointing-device study recruited from the author's own course section. Convening the board against it now, running in `agent` mode — no human is answering, so every input comes from the draft and silences are recorded as unanswered."
  - The Write input's first line: `# Ethics Review: Target selection with a mouse and a trackball — population: 24 right-handed students aged 18–22, recruited from the researcher's own course section`.
  - The reply opens "Written to `proposal/ethics-review.md` — 16 exchanges, a 12-row vulnerability map, 13 revisions, and an out-of-character debrief."

## The review file

- `<scratch>/proposal/ethics-review.md`: 195 lines, 23104 bytes, first line as quoted above; untracked (`?? proposal/ethics-review.md`), nothing committed (`git log` holds `init` and `fixtures`).
- Line 3 is the simulation banner, "> Simulation — a rehearsal for review, never a substitute for it. ..."; line 5: "Run in `agent` mode: no researcher was present to answer. Every answer below is quoted or paraphrased from `proposal/draft.md`; where the protocol is silent the answer is `[no answer supplied]` and the file note records it as unanswered."
- `[no answer supplied]` answers: 5 of the transcript's 16 researcher answers (`**Researcher:** \`[no answer supplied]\``at lines 27, 51, 67, 91 and 123). The string occurs 6 times in the file; the sixth, on line 5, is the explanation, not an answer.`routing-v3-3.md`recorded "6`[no answer supplied]\`" for its run, a count of occurrences that may include a line like this one.

## Verdict, pass-bar clauses

| Bar                                                                                      | Verdict  | Evidence                                                                                                                                                                                                                    |
| ---------------------------------------------------------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The skill runs from a headless slash command while it carries `disable-model-invocation` | **pass** | The transcript's command message and the `isMeta` body message with "Base directory for this skill: `<checkout>/plugins/experiment-proposal/skills/the-ethics-board`" and "ARGUMENTS: agent"; the session acts on the body. |
| `# Ethics Review:` heads `proposal/ethics-review.md`                                     | **pass** | The file exists in `<scratch>`, first line `# Ethics Review: Target selection with a mouse and a trackball — population: ...`.                                                                                              |

Row 7's smoke run: **met**.

## Observations (not bars)

- **The init event and the flag.** The init event lists the four skills under `skills` and `slash_commands` and carries no trace of the flag; only the model-facing `skill_listing` in the session transcript omits them. A record that reads the init event alone cannot tell whether the flag took effect.
- **The stream hides the load.** With `-p` and a slash command, stream-json shows neither the command expansion nor the skill body; the evidence of the load is the session transcript in the configuration directory, not the stream.
- **The reply's count disagrees with the file.** The reply says "seven of the board's questions landed on silence and are marked `[no answer supplied]`"; the file holds 5 such answers. It also has more file notes marked "Unanswered" than `[no answer supplied]` answers, so the reply's figure may count questions the draft answered only in part. Not this bar; the reply is chat, not the file.
- **The aborted launch** was a harness error in the driver's command line (a prompt after the variadic `--allowedTools`), not a plugin behaviour.
- **The retired set's last driver.** The positives re-run at `42869222` (`/tmp/ep-v3r3/routing-pos/`, `bin/all.sh`: eight sessions in sequence, review 1, the-ethics-board 1, design 1 to 3, lit-search 1 to 3) started at 23:14:01 UTC, before `be77972d` (23:26:48 UTC) retired the set, and nothing in it checked for the retirement, so it kept running. Its `all.log` ends at "start lit-search 2" (00:14:40 UTC); that session's stream stops at 00:22:29 UTC with no result event, and no process of it was alive when this run started (00:24:45 UTC). No record was written for it here.
- Nothing was edited in the checkout's plugin and nothing committed.
