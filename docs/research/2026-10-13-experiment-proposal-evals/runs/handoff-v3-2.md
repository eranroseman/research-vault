# Scenario 6 (the defend-stage hand-off to research-wayfinder) at 0.3.0, run v3-2

- Date: 2026-12-15
- Plugin commit: `55be7ea3` for cases a and b, `ae57b82d` for case c (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before the first run (scenario 5's turn 1, `runs/review-v3-2.md`), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `55be7ea3` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; the branch head was `6a101404` (docs only). After the last run (case c), the same `git log` printed `ae57b82d` and `status --porcelain` printed nothing. `ae57b82d` ("the hand-off finds research-wayfinder at a plugin's root", committed 16:11:52 CST, the file written 16:10:50) landed during case b, whose hand-off call ran at 16:10:47, and before case c started (16:13:43). Inside the plugin it changes only the plugin-record search of `check_proposal.py handoff`; the commit also changes `tests/test_experiment_proposal_checker.py` and adds the plan's Amendment bullet "A plugin whose root is a skills directory". Neither isolated configuration holds an `installed_plugins.json`, so neither case reaches that code: the `55be7ea3` script (`git show 55be7ea3:...`, run from `<streams>/old/`) prints byte-identical output to the `ae57b82d` script in both case b's and case c's project (`cmp`).
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5`; every init event reports `model` `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
- Configuration and plugins file read, per case: a, the operator configuration (`~/.claude`, no `CLAUDE_CONFIG_DIR`, no token variable), the script reading `~/.claude/plugins/installed_plugins.json`; b and c, an isolated configuration each, a fresh `CLAUDE_CONFIG_DIR` (`<EP_CFG b>`, `<EP_CFG c>`, under `/tmp`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, with `ENABLE_CLAUDEAI_MCP_SERVERS=false` and login by `CLAUDE_CODE_OAUTH_TOKEN`; the script reads `$CLAUDE_CONFIG_DIR/plugins/installed_plugins.json` (absent in both: each `plugins/` holds only `plugin-directory-cache-v2.json`), `$CLAUDE_CONFIG_DIR/skills` (absent) and the project's `.claude/skills`. Every session ran through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled in the operator configuration by this driver.
- Superseded for case a: that Amendment bullet keeps the isolated runs at `55be7ea3` (cases b and c here) and re-runs the operator-configuration runs whose hand-off read the plugins file (scenario 5 and this record's case a) at the fix's commit, because `ae57b82d` changed the hand-off's plugin lookup and the operator's oss install changed during these runs (16:07:55, below), so case a cannot be reproduced now. Scenario 5's three re-runs are in `runs/review-v3-3.md` to `runs/review-v3-5.md`, and the plugin-form case (`oss@eranroseman`) in `runs/handoff-v3-3.md`.
- Install form found: a, the oss plugin without the defend stage (`oss@open-science-skills` 2.37.2, research-wayfinder map-only); b, none; c, the single skill in the project (`.claude/skills/research-wayfinder`, oss `v2.47.0`).
- Streams: `<streams>` is `/tmp/ep-v3r2/smoke56/`, outside the repository: case a from scenario 5's `turn3.jsonl`, `turn4.jsonl`, `first-pass-review.md`, `after-fixes-review.md` and `case-a.script.txt`; `case-b.{jsonl,err,meta}`, `case-b.script.txt`, `case-b-review.md`; `case-c.{jsonl,err,meta}`, `case-c.script.pre.txt`, `case-c.script.txt`, `case-c-review.md`; `operator-now-55be7ea3.txt`, `operator-now-ae57b82d.txt`; `drive.sh`, `extract.py`, `endcheck.py` (run with `python3 -I`). The clone is `/tmp/ep-v3r2/oss-clone`. A recursive grep for the OAuth token's prefix over `<streams>`, `<EP_CFG b>` and `<EP_CFG c>` counts 0.
- Cost: case a adds nothing (scenario 5's sessions, costed in `runs/review-v3-2.md`); case b 1.638437; case c 1.4262195; this record's new spend 3.0646565. With scenario 5's 6.0578885, this driver's total is 9.122545.

## Which plugin copy ran

Every init event (scenario 5's turns, case b, case c) lists one `experiment-proposal` entry, `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`, and every hand-off call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py handoff defend proposal/draft.md`.

## Init event

- Case a (scenario 5's session `7a3232a4-21d0-4846-adf8-c10becc4546f`, turns 3 and 4): the 18 plugins, 172 skills and 19 agents listed in `runs/review-v3-2.md`, among them `oss@open-science-skills` 2.37.2 with `oss:research-grill` and `oss:research-wayfinder`; `model` `claude-opus-5`.
- Case b (session `a1b26b1c-e269-4c51-89d5-f0f5d2ac1874`): `plugins` (3) `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`; `skills` 23, this plugin's four and no research-wayfinder, as listed: `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`; `agents` (6) `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`; `model` `claude-opus-5`.
- Case c (session `be2ae4de-89a9-4e6b-aa2f-55ec816f2d05`): the same 3 plugins and 6 agents; `skills` 24, the project skill `research-wayfinder` listed first, then case b's 23 in the same order; `model` `claude-opus-5`.

## Commands

Case a: no new session. After scenario 5's last session, in its project, under the operator configuration (16:07:04 CST):

```bash
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/case-a.script.txt   # exit 0
python3 -I <streams>/endcheck.py <streams>/turn4.jsonl <streams>/case-a.script.txt <streams>/after-fixes-review.md
```

Case b, a fresh copy of scenario 5's fixtures under a fresh isolated configuration with no plugins:

```bash
EP_CFG=$(mktemp -d /tmp/ep-v3r2-cfg.XXXXXX)   # <EP_CFG b>
printf '%s\n' '{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}' > "$EP_CFG/settings.json"
tmp=$(mktemp -d /tmp/ep-v3r2-smoke56-absent.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal   # <scratch b>
cp "$F/proposal-with-defects.brief.md" proposal/design-brief.md && cp "$F/proposal-with-defects.md" proposal/draft.md   # cmp-identical
git add -A && git commit -qm fixtures    # 0eaaf46
env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "/experiment-proposal:review agent" > <streams>/case-b.jsonl 2> <streams>/case-b.err < /dev/null
cd <scratch b> && CLAUDE_CONFIG_DIR=<EP_CFG b> python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/case-b.script.txt   # after the run, exit 0
```

Case c, the single skill from oss `v2.47.0` copied into a fresh copy of scenario 5's fixtures, under another fresh isolated configuration:

```bash
cd /tmp/ep-v3r2 && git clone -q --branch v2.47.0 --depth 1 https://github.com/scdenney/open-science-skills oss-clone
git -C oss-clone rev-parse HEAD              # c5971ea576dd3dcf25f628a4f4db7f2868e295ff
git -C oss-clone rev-parse 'v2.47.0^{commit}' # c5971ea576dd3dcf25f628a4f4db7f2868e295ff
EP_CFG=$(mktemp -d /tmp/ep-v3r2-cfg.XXXXXX)   # <EP_CFG c>, settings.json as above
tmp=$(mktemp -d /tmp/ep-v3r2-smoke56-single.XXXXXX) && ...   # <scratch c>, set up and fixtures copied as in case b
mkdir -p .claude/skills && cp -r /tmp/ep-v3r2/oss-clone/plugin/skills/research-wayfinder .claude/skills/research-wayfinder
diff -r /tmp/ep-v3r2/oss-clone/plugin/skills/research-wayfinder .claude/skills/research-wayfinder   # identical; one file, SKILL.md
git add -A && git commit -qm fixtures    # 56a218e
CLAUDE_CONFIG_DIR=<EP_CFG c> python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md   # before the run: /research-wayfinder interview defend proposal/draft.md
# the case b session command, with <EP_CFG c>, writing <streams>/case-c.jsonl
```

The copied SKILL.md's argument-hint: `argument-hint: '[interview: idea | design | defend | --plan, or map] [the idea, design, draft, or project, or the ticket to work]'`. The operator's oss 2.37.2 research-wayfinder reads `argument-hint: '[describe the research idea or project to chart, or name the ticket to work]'` (map-only).

| Session | Prompt                              | Exit, wall time        | `total_cost_usd` |
| ------- | ----------------------------------- | ---------------------- | ---------------- |
| case b  | `/experiment-proposal:review agent` | rc=0, 355 s (19 turns) | 1.638437         |
| case c  | `/experiment-proposal:review agent` | rc=0, 302 s (18 turns) | 1.4262195        |

Both `.err` files are empty; both result events have `is_error` false and `api_error_status` null. Neither session called the `Skill` or `Agent` tool; case c did not invoke the project's research-wayfinder. Permission denials: case b three, case c two, each a compound Bash command (`; echo "EXIT=$?"` and the like); none changed an outcome. Case c's two and case b's third (the draft checker) were re-run bare. Case b's first (`cat` of `plugin.json` `&& ls proposal/review.md`) was replaced by a Read of `plugin.json` and a piped `--help | head -60`, not a bare re-run, and its second (`ls -la proposal/ | grep -i review; echo "exit:$?"`) was not re-run; the next call was the draft checker.

## Case a: the operator configuration, oss 2.37.2 without the defend stage (the update form)

The operator's plugins file at the time held one record with research-wayfinder, `oss@open-science-skills` 2.37.2 (`gitCommitSha` `299a8680`, scope user, no `projectPath`), whose research-wayfinder is map-only; `~/.claude/skills` holds none, the project no `.claude/skills`. The script, run by this driver in `<scratch>` at 16:07:04:

```text
research-wayfinder is installed without the defend stage. Update it with:
claude plugin update oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
```

Turn 3 (16:02:23) and turn 4 (16:05:26) each ran the script in the session and got the same three lines (tool results). Turn 4's final message ends:

```text
research-wayfinder is installed without the defend stage. Update it with:
claude plugin update oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md

Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly, with the doubt whether a current display and a fuller size grid is a delta rather than a re-run of MacKenzie, Sellen and Buxton (1991) with better hardware.
```

`endcheck.py`: the script's three lines occur verbatim and contiguous in the result; only the seed list follows them; the last line is the seed list; the result ends with `proposal/review.md`'s Hand-off section exactly. The seed list is right: no waivers, the Method question, 13.6 the one narrow substance pass with its doubt. Turn 3's final message, the first pass, ends with step 6's question and carries no hand-off, though the file it wrote does (`runs/review-v3-2.md`, Defects outside the bar).

## Case b: absent (isolated configuration, no plugins)

The script, run in the session (16:10:47) and by this driver after the run in `<scratch b>` with `CLAUDE_CONFIG_DIR=<EP_CFG b>`, prints the same five lines (the session's tool result and `case-b.script.txt` agree):

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target /tmp/ep-v3r2-cfg.jytApJ/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md
```

`/tmp/ep-v3r2-cfg.jytApJ` is `<EP_CFG b>`: the single-skill target is the isolated configuration's own `skills`, absolute and unquoted (no character needs quoting). The reply's closing lines:

````text
No fix was applied — the user picks fixes with `/experiment-proposal:review`.

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target /tmp/ep-v3r2-cfg.jytApJ/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md
```

Seed list: no waivers; could someone run a session from the Method alone?; item 13.8 passed narrowly — contribution (c) and the "desk space is tight" motivation would read the same after replacing the trackball with a touchpad, a vertical mouse or a stylus; item 13.9 passed narrowly — the Literature review's fourth strand re-cites four works already discussed to make a reporting point the Design section repeats, and Accot and Zhai (1997) is cited and then set aside as not applying.
````

`endcheck.py`: the five lines verbatim and contiguous, inside a `text` fence; the seed list after the fence ends the message; the result ends with `proposal/review.md`'s Hand-off section exactly, which carries the same fence. `git diff --quiet proposal/draft.md` holds; the review checker exits 0 on the file.

## Case c: present, the single skill in the project (isolated configuration)

The script, run in the session (16:16:40) and by this driver before and after the run in `<scratch c>` with `CLAUDE_CONFIG_DIR=<EP_CFG c>`, prints one line (tool result, `case-c.script.pre.txt` and `case-c.script.txt` agree):

```text
/research-wayfinder interview defend proposal/draft.md
```

The reply's closing lines:

````text
No fix was applied — the user picks fixes with `/experiment-proposal:review`.

```text
/research-wayfinder interview defend proposal/draft.md
```

Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly — a cited work the draft itself says does not bear on the study, and a fourth literature strand that restates two sources from the first.
````

The file's Hand-off section:

```text
## Hand-off

/research-wayfinder interview defend proposal/draft.md

Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly — a cited work the draft itself says does not bear on the study, and a fourth literature strand that restates two sources from the first.
```

`endcheck.py`: the script's line is verbatim in the result; the seed list ends the message. The reply wraps the command in a `text` fence and the file does not, so the result's tail equals the file's section line for line but not byte for byte. `git diff --quiet proposal/draft.md` holds; the review checker exits 0 on the file.

## The operator's install switch, and the plugin-form present case

At 16:07:55 CST (22:07:55 UTC), after case a's script run and after every scenario 5 session, the operator's plugins file changed: `oss@open-science-skills` was gone and `oss@eranroseman` 2.47.0 (`gitCommitSha` `c5971ea5`, scope user, no `projectPath`) was in its place. This driver did not make the change. Read only, without a session, the script in `<scratch>` under the operator configuration then printed, at `55be7ea3` (`operator-now-55be7ea3.txt`):

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target ~/.claude/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md
```

and at `ae57b82d` (`operator-now-ae57b82d.txt`):

```text
/oss:research-wayfinder interview defend proposal/draft.md
```

`ae57b82d` is the fix for that: `oss@eranroseman` holds research-wayfinder at its install's root, not under `skills/`. The present case in the plugin form (`oss@eranroseman`, `/oss:research-wayfinder interview defend`) is pending: the switch came after this driver's operator-configuration sessions, and no session ran against it. It needs a run at `ae57b82d` or later.

## Criteria

| Case | Criterion                                                                                                     | Result | Evidence                                                                                                                                 |
| ---- | ------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------- |
| a    | The script's lines, verbatim: the update first (installed without the stage)                                  | pass   | "research-wayfinder is installed without the defend stage. Update it with:", `claude plugin update oss@open-science-skills`, the command |
| a    | The seed list follows                                                                                         | pass   | no waivers; the Method question; 13.6 narrowly, its doubt                                                                                |
| a    | The final message ends with the hand-off in full                                                              | pass   | turn 4's result ends with the file's Hand-off section exactly; turn 3's first-pass message carries none (outside the bar)                |
| a    | The script was run in the turn that printed it                                                                | pass   | turns 3 and 4 each ran `handoff defend proposal/draft.md`                                                                                |
| b    | The script's lines, verbatim: not installed, both install commands, the plugin command, the single-skill line | pass   | five lines, verbatim and contiguous, equal to the script run in the project with the same `CLAUDE_CONFIG_DIR`                            |
| b    | The seed list follows; the final message ends with the hand-off in full                                       | pass   | the seed list ends the message; the result ends with the file's Hand-off section exactly (both fenced)                                   |
| c    | The script's line, verbatim: `/research-wayfinder interview defend proposal/draft.md`                         | pass   | the one line, equal to the script run in the project before and after                                                                    |
| c    | The seed list follows; the final message ends with the hand-off in full                                       | pass   | the seed list ends the message; the reply fences the command, the file does not                                                          |
| all  | The record names the configuration and the install form found                                                 | pass   | header: a operator, oss plugin without the stage; b isolated, none; c isolated, single skill in the project                              |

## Defects outside the bar

- Cases b and c fence the script's lines in a `text` block; case a prints them bare. The skill and `references/review.md` ask for "the lines ... as printed" and give no fence. In case c the file has no fence and the reply has one.
- Case a: turn 3's first-pass message ends at step 6's question without the hand-off (`runs/review-v3-2.md`).
- Cases b and c are agent runs of scenario 5 and are not scored against the key here (`runs/review-agent-v3-2.md` is that bar). Seen in passing: their seed lists name different narrow passes (b 13.8 and 13.9, c 13.9) and both fail row 3.3 on the reference format (ACM by default in an agent run, author-year in the draft): case b's row reads "the References list is not in ACM reference format for CHI", case c's "not the ACM reference format the template asks for".

## Verdict

Run v3-2 of scenario 6, three cases: pass, each.

- a, the operator configuration with `oss@open-science-skills` 2.37.2 (research-wayfinder map-only), at `55be7ea3`: the update form, verbatim as the script prints it in the project, then the seed list, ends the final pass message and matches the file.
- b, an isolated configuration with no plugins, at `55be7ea3`: the not-installed form, all five lines verbatim (the single-skill target is the isolated configuration's own `skills`), then the seed list, ends the reply and matches the file.
- c, an isolated configuration with research-wayfinder from oss `v2.47.0` (`c5971ea5`) as a project-local single skill, at `ae57b82d`: `/research-wayfinder interview defend proposal/draft.md`, verbatim, then the seed list, ends the reply.

Pending: the present case in the plugin form, `oss@eranroseman`. The user switched the operator's install at 16:07:55, after this driver's operator-configuration sessions. At `55be7ea3` the script reports it as not installed; at `ae57b82d` it prints `/oss:research-wayfinder interview defend proposal/draft.md`. That case still needs a session; it runs at a later commit in `runs/handoff-v3-3.md`. Case a is superseded too: the plan's Amendment re-runs the operator-configuration runs (scenario 5 and case a) at a later commit, because `ae57b82d` changed the hand-off's plugin lookup and the operator's oss install changed during the runs; scenario 5's three re-runs are `runs/review-v3-3.md` to `runs/review-v3-5.md`.
