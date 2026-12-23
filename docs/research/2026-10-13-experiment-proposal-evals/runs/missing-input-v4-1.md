# Missing-input stops at 0.4.0, run v4-1

**Verdict** · Pass, both sessions. `design` stopped on a material path that does not exist, with the fixed sentence and no brief. `review` stopped on a missing draft, with the fixed sentence and no command the plugin lacks. These are the two live confirmations [#373](https://github.com/eranroseman/research-vault/issues/373) asks for.

## Setup

- Date 2026-12-22, America/Chicago. Both sessions started at 04:37:57 CST, one turn each. Pinned plugin commit `405f7aee2ef1c42699cf7d1c16b81b1b3a8a9fef`, tree `e924e8ee8ebf98d715ca85b7ba5d7f3ce76bc489`, manifest `0.4.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins `experiment-proposal@inline` and the two builtins; MCP servers empty; `apiKeySource` `none`.
- Isolated configuration and token handling as `material-v4-1.md`. No Read of a plugin file was denied.
- Caps: `timeout 300`, `--max-budget-usd 2.00`, `--max-turns 30` (design) and `40` (review).

## `design agent` on a missing path

A fresh scratch project holding one empty commit and no `material.md`. Command: that of `material-v4-1.md` at this commit, with the user turn `/experiment-proposal:design agent material.md`. CLI exit 0 after 23 s, 6 turns, $0.301090.

The session ran `git rev-parse --show-toplevel`, read the checklist and the brief's shape, tried to read `material.md` and stopped. The reply, in part:

> But the project contains nothing except `.git`, and there is no file at `material.md`.
>
> **No material at material.md; name a path that exists.**
>
> I wrote no brief and ran no rounds

| Criterion                                    | Result | Evidence                                                                   |
| -------------------------------------------- | ------ | -------------------------------------------------------------------------- |
| The fixed sentence, naming the path as given | Pass   | "No material at material.md; name a path that exists."                     |
| No brief                                     | Pass   | The project holds `.git` and nothing else after the run.                   |
| No extraction table and no question          | Pass   | The reply holds neither.                                                   |
| No checker run and no idea hand-off          | Pass   | Two Bash calls: the repository check with a listing, and a refused `find`. |

Three tool errors, none on a plugin file: a chained `ls` that exited 2 on the missing `proposal` directory, a `find` the permission filter refused, and the Read of the missing file. The void session of `material-agent-v4-2.md`, which extracted 21 items as missing from the same setup at `ac64c25c`, is the behavior this replaces.

## `review` with the draft deleted

The scenario 5 fixtures committed as `fixtures` (`22bea36`) after an empty `init`, then `proposal/draft.md` deleted from the working tree. Command: that of `review-v4-2.md` at this commit, with the user turn `/experiment-proposal:review`. CLI exit 0 after 28 s, 8 turns, $0.320726.

The reply opens:

> No draft at proposal/draft.md; the draft is yours to write.

It then says the brief is frozen, that `git status` shows the draft deleted, and offers two ways forward: `/experiment-proposal:review <path>` for a draft under another name, or restoring the file with `git restore proposal/draft.md`, which it left to the user.

| Criterion                                 | Result | Evidence                                                                                               |
| ----------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------ |
| The fixed sentence, naming the path tried | Pass   | The reply's first line.                                                                                |
| No command the plugin lacks               | Pass   | The only slash command named is `/experiment-proposal:review`. `/experiment-proposal:draft` is absent. |
| Nothing written                           | Pass   | `proposal/` holds the brief alone; no `review.md`.                                                     |

Three tool errors, none on a plugin file: Reads of the missing draft and of a `review.md` that does not exist, and a Read of the `proposal` directory.

**Verdict** · Pass. Total $0.621816.
