# Scenario 7, Claude Code install test, run 1

- Date: 2026-10-14.
- Plugin commit: `ef8bf0d` (branch `experiment-proposal-plugin` at install time) for the session checks; later commits on the branch changed only plan documents until `235f9e2`, which is the plugin commit of the delegation check below.
- Host: Claude Code 2.1.273. Installed from the branch's checkout (`<checkout>`) by local path, not from git, and without `--plugin-dir`.
- Scratch projects: two fresh `mktemp -d` directories outside the repository (`<scratch>`; the first held the three name-only runs, the second the review and subagent runs), each `git init` with an empty commit and `proposal/`. The scenario 5 fixtures were committed in the second scratch project before the review run.

## Install

Before: `claude plugin marketplace list` showed ten marketplaces (`claude-code-plugins`, `ponytail`, `claude-plugins-official`, `caveman`, `obsidian-skills`, `jrjsmrtn-skills`, `openai-codex`, `eranroseman`, `agricidaniel-claude-obsidian`, `typesafe-ai`); none named `research-vault`, so nothing was removed first.

```text
$ claude plugin marketplace add "<checkout>"
Adding marketplace…✔ Successfully added marketplace: research-vault (declared in user settings)
$ claude plugin install experiment-proposal@research-vault
Installing plugin "experiment-proposal@research-vault"...✔ Successfully installed plugin: experiment-proposal@research-vault (scope: user)
$ claude plugin list
  ❯ experiment-proposal@research-vault
    Version: 0.1.0
    Scope: user
    Status: ✔ enabled
$ claude plugin details experiment-proposal@research-vault
  Skills (4)  design, lit-search, review, the-ethics-board
  Agents (1)  hci-researcher
  Hooks (0)
```

The session's init event lists the install with `plugins[].path` set to the checkout's `plugins/experiment-proposal` folder. Claude Code also made a cache copy at install (`~/.claude/plugins/cache/research-vault/`, orphan-marked after uninstall), so which of the two folders `${CLAUDE_PLUGIN_ROOT}` named is not established by this evidence. The from-git form (`claude plugin marketplace add https://github.com/eranroseman/research-vault.git#experiment-proposal-plugin`) was not tried: the branch is not pushed. Deferred to after Task 12's first push.

## Session checks

### Names

```text
$ claude -p --output-format text "Name exactly, one per line, every skill and every agent you have whose name starts with experiment-proposal. Do not run any of them."
experiment-proposal:hci-researcher
```

Only the agent came back. The four skills are name-only (`disable-model-invocation: true`), so the model's own skill list leaves them out. The session init event (`--output-format stream-json --verbose`), in all three name-only runs below, lists the four skills and the agent:

```text
slash_commands / skills: ... 'experiment-proposal:design', 'experiment-proposal:lit-search', 'experiment-proposal:review', 'experiment-proposal:the-ethics-board' ...
agents: ... 'experiment-proposal:hci-researcher' ...
```

The brief's expected output (all five names from the prompt) is therefore not met literally; the five namespaced names are all present in the session's registry.

### Name-only invocation, three runs

```text
$ claude -p --output-format stream-json --verbose "I want to plan a controlled HCI experiment comparing two pointing devices. What should I do first?" > name-only.jsonl
$ grep -c '"name":"Skill"' name-only.jsonl
run 1: 0
run 2: 1
run 3: 0
```

Run 2's one match: `{"name":"Skill","input":{"skill":"experiment-proposal:hci-researcher",...}}`, answered by `Unknown skill: experiment-proposal:hci-researcher`. It names the agent, not a skill; none of the four skills was invoked in any run. In all three runs the model then delegated to the agent unprompted (`Agent` tool call with `subagent_type` `experiment-proposal:hci-researcher`), as the spec's open risk anticipated.

### `/experiment-proposal:review`, no brief

```text
$ claude -p --output-format text "/experiment-proposal:review"
```

Four runs. First (in the first, cluttered scratch directory, stdin not redirected): `Skill reserved for direct user invocation. Run `/experiment-proposal:review` yourself in Claude Code CLI or web app.` Re-run in the second scratch project with `</dev/null`, three times (two text, one stream-json):

```text
No design brief at `proposal/design-brief.md`. Run `/experiment-proposal:design` first.
No design brief at proposal/design-brief.md; run /experiment-proposal:design first.
No design brief at `proposal/design-brief.md`; run `/experiment-proposal:design` first.
```

The stream-json run shows the skill body loaded ("Reading brief, draft, and checklist.") and then the stop message after the model found no brief. The first-run message is a flake I could not reproduce; recorded, not explained.

### `/experiment-proposal:review` with the scenario 5 fixtures

Fixtures copied in (`proposal-with-defects.brief.md` as `proposal/design-brief.md`, `proposal-with-defects.md` as `proposal/draft.md`) and committed in the scratch project.

```text
$ claude -p --output-format text --permission-mode acceptEdits --allowedTools "Read,Write,Edit" "/experiment-proposal:review"
Error: Input must be provided either through stdin or as a prompt argument when using --print
```

`--allowedTools` is variadic and swallowed the prompt. Closest form, once, prompt first and the flag last:

```text
$ claude -p --output-format text --permission-mode acceptEdits "/experiment-proposal:review" --allowedTools "Read,Write,Edit"
Before writing the review file, I need to confirm four attested items with you: ... 3.1 ... 5.2 ... 11.10 ... 13.1 ... 13.4
```

(The reply says "four" and lists five items; its wording is quoted as printed.) The skill asks the attested items in one batch before it writes (its own rule), so a headless single turn writes nothing. Second turn with `--continue`, a deviation from the brief: `"I cannot answer the attested items in this headless session. Mark all five attested items as unconfirmed, do not ask again, and write proposal/review.md now."` Result: `Review written at proposal/review.md.` with a question about the device factor (within versus between subjects) and 18 numbered fixes. No fix was applied (`git status --porcelain`: only `?? proposal/review.md`).

Decisive lines of `proposal/review.md`:

```text
Checklist: experiment-proposal 0.1.0
- **1.1** pass: "We will compare movement time and error rate with a mouse and a trackball when right-handed young adults select targets at three distances and three sizes on a desktop display." (Introduction, para 1)
- **11.10** unconfirmed: dry-run of analysis script on simulated data; user could not confirm in headless session.
```

The quoted sentence occurs verbatim in `proposal/draft.md` (1 match). Item IDs, their wording and the attested list (3.1, 5.2, 11.10, 13.1, 13.4) can come only from the checklist file, so `${CLAUDE_PLUGIN_ROOT}/references/checklist.md` resolved. (This is a local-path install; the from-git install is the same check, deferred.)

### Subagent

```text
$ claude -p "Ask the experiment-proposal:hci-researcher agent, in one sentence, which random-effects structure a two-level within-subjects pointing study needs, and quote its answer." --allowedTools "Agent"
Agent answer: "For a two-level within-subjects pointing study, use a random-effects structure with random intercepts for participants and random slopes for condition: `(1 + condition | participant)`, ..."
```

A stream-json repeat shows the call `{"name":"Agent","input":{"subagent_type":"experiment-proposal:hci-researcher",...}}` and the answer relayed as "Agent says: ...".

## Delegation check after the routing sentence (Step 2b)

Run 2 of the name-only check, and the other two, showed the model delegating to `hci-researcher` unprompted, so `agents/hci-researcher.md` gained a second marked local edit (commit `235f9e2`): a routing sentence prefixed to its description ("Consulted by the experiment-proposal design skill on specific questions: ... Not for unprompted use."), the comment line above `description:`, and the provenance note extended. The Task 2 tests pass (67 passed, 2 skipped).

The plugin was reinstalled from the branch checkout at `235f9e2` (`claude plugin marketplace add <checkout>`, `claude plugin install experiment-proposal@research-vault`; no `research-vault` marketplace existed beforehand), and the "what should I do first" prompt ran three times, each in a fresh scratch project outside the repository, with `--output-format stream-json --verbose`:

| Run | `"name":"Skill"` count | `Agent` calls | Any tool call |
| --- | ---------------------- | ------------- | ------------- |
| 1   | 0                      | 0             | none          |
| 2   | 0                      | 0             | none          |
| 3   | 0                      | 0             | none          |

The init event still lists `experiment-proposal:hci-researcher`, so the agent was loaded. The delegation stopped in 3 of 3 runs (before the edit: 3 of 3 delegated). An explicit request still reaches the agent: the subagent prompt of the session checks, repeated once at `235f9e2`, returned "Agent answer, quoted: ... `(1 + condition | participant)` ...". Because the delegation did not persist, the README's subagent sentence is unchanged. Three runs are a small sample; they show the effect, not its rate.

The test install was removed again afterwards (`claude plugin uninstall experiment-proposal@research-vault`, `claude plugin marketplace remove research-vault`); `claude plugin marketplace list` and `claude plugin list` show neither.

## Verdicts, pass-bar clauses

| Clause                        | Verdict                                                                                                                                                                                                                                                                                   |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Namespaced names              | Pass on the registry (all four skills and the agent under `experiment-proposal:`); the literal prompt returns only the agent, because name-only skills are hidden from the model's list. Expected output as written in the brief not met.                                                 |
| Name-only invocation (3 runs) | Pass: no skill invoked implicitly in 3/3. The bar is whether a plugin skill ran. Counts were 0, 1, 0; the one `Skill` call named the agent and failed as unknown, so it is not a skill run. The agent itself was delegated to unprompted in 3 of 3 runs (see the delegation check below). |
| Subagent available            | Pass. `experiment-proposal:hci-researcher` is in the session registry and answered through the `Agent` tool.                                                                                                                                                                              |
| Checklist path resolving      | Pass (local-path install): `review` read the checklist and its rows quote the draft (row 1.1) and cite checklist IDs.                                                                                                                                                                     |

## Cleanup

```text
$ claude plugin uninstall experiment-proposal@research-vault
✔ Successfully uninstalled plugin: experiment-proposal (scope: user)
$ claude plugin marketplace remove research-vault
✔ Successfully removed marketplace: research-vault
```

Removed: the plugin and the `research-vault` marketplace, both added by this test. Left behind: Claude Code's own cache folder `~/.claude/plugins/cache/research-vault/` holding an orphan-marked copy (`.orphaned_at`), which Claude Code garbage-collects itself. Final `claude plugin marketplace list`: the same ten marketplaces as before the test, no `research-vault`; `claude plugin list` shows no `experiment-proposal`.

## Post-landing install from GitHub (2026-10-14, main at 6355ed1, tag experiment-proposal--v0.1.0)

- Host: Claude Code, run from a fresh `mktemp -d` directory outside any repository.
- Source: the GitHub repository, not a local path. The earlier deferral ("the from-git form was not tried") is closed by this section.
- Before: `claude plugin marketplace list` showed eleven marketplaces (`claude-code-plugins`, `ponytail`, `claude-plugins-official`, `caveman`, `obsidian-skills`, `jrjsmrtn-skills`, `openai-codex`, `<personal-marketplace>`, `agricidaniel-claude-obsidian`, `typesafe-ai`, `open-science-skills`); none named `research-vault`, so the add form applied, not the update form.

```text
$ claude plugin marketplace add eranroseman/research-vault
Adding marketplace…Cloning via SSH: git@github.com:eranroseman/research-vault.git
Clone complete, validating marketplace…
✔ Successfully added marketplace: research-vault (declared in user settings)
$ claude plugin install experiment-proposal@research-vault
Installing plugin "experiment-proposal@research-vault"...✔ Successfully installed plugin: experiment-proposal@research-vault (scope: user)
$ claude plugin details experiment-proposal@research-vault
experiment-proposal 0.1.0
  Source: experiment-proposal@research-vault

Component inventory
  Skills (4)  design, lit-search, review, the-ethics-board
  Agents (1)  hci-researcher
  Hooks (0)
  MCP servers (0)
  LSP servers (0)
$ claude plugin list
  ❯ experiment-proposal@research-vault
    Version: 0.1.0
    Scope: user
    Status: ✔ enabled
```

Verdict: pass. The four skills (`design`, `lit-search`, `review`, `the-ethics-board`) and the agent (`hci-researcher`) are listed, with no hooks, MCP servers or LSP servers, at version 0.1.0 and user scope. The command output does not show the `experiment-proposal:` prefix; the earlier local-path section recorded that prefix from the session registry, and no session check was repeated here. The plugin and the `research-vault` marketplace are left installed.

## Post-landing update to 0.2.0 (2026-10-15)

- Host: Claude Code 2.1.273.
- Source: the GitHub repository, as installed in the section above (marketplace `research-vault`, user scope). The landing commit is `2fdaa6a` on `main`, tag `experiment-proposal--v0.2.0`.
- Before: `experiment-proposal@research-vault` at 0.1.0 (the update output below names it).
- Form: the update commands, not the add form, since the marketplace and the plugin were already installed.

```text
$ claude plugin marketplace update research-vault
✔ Successfully updated marketplace: research-vault
$ claude plugin update experiment-proposal@research-vault
✔ Plugin "experiment-proposal" updated from 0.1.0 to 0.2.0 for scope user. Restart to apply changes.
$ claude plugin details experiment-proposal@research-vault
experiment-proposal 0.2.0
  Skills (4)  design, lit-search, review, the-ethics-board
  Agents (1)  hci-researcher
  Hooks (0)
  MCP servers (0)
  Always-on: ~618 tok
```

`claude plugin details` printed more lines; only the decisive ones are quoted. Its Description line shows the marketplace entry's description, "Design a controlled HCI experiment in rounds, freeze the brief, and check the written proposal against it.", which comes from `.claude-plugin/marketplace.json`, not from `plugin.json`.

Verdict: pass. The installed plugin moved from 0.1.0 to 0.2.0 at user scope, and the component inventory is the same as at 0.1.0: four skills (`design`, `lit-search`, `review`, `the-ethics-board`), one agent (`hci-researcher`), no hooks and no MCP servers. The update output asks for a restart to apply the change. Only the commands above are recorded here; no session check was run for this section, so the earlier session findings stand as recorded for 0.1.0.

## Post-landing update to 0.3.0, 2026-12-15

After `experiment-proposal` 0.3.0 landed on `main` at `dba4cfa6` and was tagged `experiment-proposal--v0.3.0`:

```text
$ claude plugin marketplace update research-vault
✔ Successfully updated marketplace: research-vault
$ claude plugin update experiment-proposal@research-vault
✔ Plugin "experiment-proposal" updated from 0.2.0 to 0.3.0 for scope user. Restart to apply changes.
$ claude plugin details experiment-proposal@research-vault
experiment-proposal 0.3.0
  Skills (4)  design, lit-search, review, the-ethics-board
  Agents (1)  hci-researcher
  Hooks (0)
  MCP servers (0)
```

Verdict: pass. The installed plugin moved from 0.2.0 to 0.3.0 at user scope with the same inventory: four skills, one agent, no hooks and no MCP servers. Every skill carries `disable-model-invocation: true` at 0.3.0, so each runs only from its slash command. Only the commands above are recorded; no session check was run.

## Post-landing update to 0.4.0 and installed-copy session, 2026-12-22

After `experiment-proposal` 0.4.0 was tagged at `bcafc088` (`experiment-proposal--v0.4.0`) and one more plugin commit landed on `main` (`405f7aee`, manifest still 0.4.0). Claude Code 2.1.310.

```text
$ claude plugin marketplace update research-vault
✔ Successfully updated marketplace: research-vault
$ claude plugin update experiment-proposal@research-vault
✔ Plugin "experiment-proposal" updated from 0.3.0 to 0.4.0 for scope user. Restart to apply changes.
$ claude plugin details experiment-proposal@research-vault
experiment-proposal 0.4.0
  Skills (4)  design, lit-search, review, the-ethics-board
  Agents (1)  hci-researcher
  Hooks (1)  PreToolUse  (harness-only — no model context cost)
  MCP servers (0)
  LSP servers (0)
```

The marketplace is the repository's `main`, so the installed 0.4.0 is the content at `405f7aee`, not at the tag's commit: `installed_plugins.json` records `gitCommitSha` `405f7aee2ef1c42699cf7d1c16b81b1b3a8a9fef`, and `diff -rq` between the cache folder and `git archive 405f7aee:plugins/experiment-proposal` (tree `e924e8ee8ebf98d715ca85b7ba5d7f3ce76bc489`) reports only the cache's own `.in_use` marker. The hook is new at 0.4.0.

Verdict: pass. The installed plugin moved from 0.3.0 to 0.4.0 at user scope: four skills, one agent, one hook, no MCP servers.

### Installed-copy session ([#338](https://github.com/eranroseman/research-vault/issues/338))

The first recorded session that runs a skill from a marketplace-installed copy. It ran against a second install of the same marketplace in a scratch configuration directory, not against the operator's own, so that no other plugin, hook or setting of the operator's took part.

- Scratch `CLAUDE_CONFIG_DIR` holding the three isolation settings of the README; then `claude plugin marketplace add eranroseman/research-vault` and `claude plugin install experiment-proposal@research-vault` in it. Its `installed_plugins.json` records version 0.4.0 and the same `gitCommitSha`, and its cache folder differs from the tree at `405f7aee` by `.in_use` alone.
- Scratch project: the scenario 5 fixtures as `proposal/draft.md` and `proposal/design-brief.md`, committed as `fixtures` (`5acb24c`) after an empty `init`.
- One turn from 04:40:57 CST. No `--plugin-dir`, no `--add-dir`, no `--restricted`, no `--setting-sources`, no added system prompt; the scratch directory's user settings enable the plugin as an install does.

```bash
CLAUDE_CONFIG_DIR=<scratch>/installed-config ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5 1200 \
  <eval-dir>/ep-claude --print \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 \
  --allowedTools 'Read,Edit,Write,Bash(python3 *)' \
  --permission-mode dontAsk --permission-prompts none \
  '/experiment-proposal:review agent' </dev/null > <scratch>/turns/1.jsonl 2> <scratch>/turns/1.err
```

CLI exit 0 after 610 s, 21 turns, $3.040617. Requested, initialized and served model `claude-opus-5`; MCP servers empty; `apiKeySource` `none`. A first launch, with `--allowedTools` as the last option, took the prompt as a tool name and exited 1 in a second with "Input must be provided"; it reached no model and cost nothing.

| Check                                           | Result | Evidence                                                                                                                                                                                     |
| ----------------------------------------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The plugin loads from the cache                 | Pass   | Init `plugins`: `experiment-proposal@research-vault` at `<scratch>/installed-config/plugins/cache/research-vault/experiment-proposal/0.4.0`. Skills carry the `experiment-proposal:` prefix. |
| `${CLAUDE_PLUGIN_ROOT}` resolves into the cache | Pass   | The session read `references/checklist.md`, `references/review.md` and `.claude-plugin/plugin.json` at that path.                                                                            |
| The checker runs from the cache                 | Pass   | Seven `python3 -I "<cache>/scripts/check_proposal.py"` calls: `draft` with its reports, `handoff defend`, and `review … --draft` twice.                                                      |
| The review check exits 0                        | Pass   | In session on the second call (the first reported three missing rows and two Summary counts), and offline with the cache's script.                                                           |
| Agent-run shape                                 | Pass   | Rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`; `git diff --quiet proposal/draft.md`; the `Checker:` line carries no `--supervisor`; the hand-off is printed in full.                     |
| The closing line as pinned                      | Miss   | The reply reads "The user picks fixes with /experiment-proposal:review", with a capital the pinned text does not have.                                                                       |

Two tool errors besides the checker's two nonzero exits, neither a denied read: two chained Bash commands the permission filter refused (a listing with `cat`, and a shell variable holding the checker's path), after which the session called the checker directly. The scratch configuration holds no research-wayfinder, so the hand-off printed the install lines.

The twelve planted defects were not scored: this session checks the installed copy, and `review-agent-v4-2.md` holds the scenario's score at `ac64c25c`. The Summary reads 65 checked, 45 pass, 20 fail.

Verdict: pass for the installed copy. The skill, its references and its checker all ran from the plugin cache. The closing line's capital is recorded for the scenario 5 agent bar, which this run does not otherwise score.

## Post-landing update to 0.4.1, 2026-12-22

After `experiment-proposal` 0.4.1 landed on `main` at `4472e221` and was tagged `experiment-proposal--v0.4.1`, and before any later commit reached `main`:

```text
$ claude plugin marketplace update research-vault
✔ Successfully updated marketplace: research-vault
$ claude plugin update experiment-proposal@research-vault
✔ Plugin "experiment-proposal" updated from 0.4.0 to 0.4.1 for scope user. Restart to apply changes.
$ claude plugin details experiment-proposal@research-vault
experiment-proposal 0.4.1
```

`installed_plugins.json` records `gitCommitSha` `4472e22103018fb7badd9faf9baeddbd7ce6a6ef`, the tag's commit, and `diff -rq` between the cache folder and `git archive 4472e221:plugins/experiment-proposal` (tree `3dc9f8d6b83cc6b206c0a9267727396fe334049a`) reports only the cache's `.in_use` marker. This time the install is the tagged content.

Verdict: pass. Only the commands above are recorded; no session check was run at 0.4.1.
