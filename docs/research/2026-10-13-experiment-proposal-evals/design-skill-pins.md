# Rules of `design` left without a contract test

Issue [#403](https://github.com/eranroseman/research-vault/issues/403) splits `plugins/experiment-proposal/skills/design/SKILL.md` by branch, and asks first that every rule in it has a test or is listed here with a reason. The tests are in `tests/test_experiment_proposal_plugin.py`; `test_designs_unpinned_rules_are_pinned` holds the rules this measure found. On 2026-12-22 the split moved the agent run's own rules to `agent-run.md` and the amendment step to `amend.md`, both beside `SKILL.md`; each moved rule keeps its test, read from its new file. The sentence that stops an agent run on a frozen brief stays in `SKILL.md`, so a run that misses the pointer still stops.

## Measure

Each fragment of the skill is deleted, one at a time, in a scratch copy of the `skills` folder, and the plugin tests that read the skill run with `SKILLS_DIR` set to that copy. A deletion that leaves them green marks an untested fragment. A fragment is a non-empty frontmatter line or a piece of a body line. A body line, a heading or a whole numbered step, is cut in two places:

- After a `.`, `!` or `?` and any run of `"`, `` ` ``, `)` or `*` behind it, where a space follows and then a capital letter, `` ` ``, `"`, `“`, `(`, `*` or `$`. The full stop of a step's number is no cut, so the number stays with the step's first sentence.
- After `; ` where the number of backticks before it on the line is even, which is outside a code span.

The tests to run are the ones that fail when the skill file is absent, and the unmodified copy must pass. Since the split the fragments are those of all three files, and the tests are the ones that fail when any of them is absent.

| Date       | Commit                              | Deletions left green |
| ---------- | ----------------------------------- | -------------------- |
| 2026-12-22 | `b86db84f`, as triaged on the issue | 48 of 117            |
| 2026-12-22 | `54f45f61`, before the new test     | 57 of 178            |
| 2026-12-22 | `54f45f61` with the new test        | 6 of 178             |
| 2026-12-22 | `ea614131`, split into three files  | 7 of 254             |

The script that ran the rows after the first is not tracked; the rule above is all of its splitting. The triage's script was not kept, so its fragments may be cut differently and the first row is not comparable with the others.

## Fragments still untested

| Fragment                                                                                                                                              | Where                 | Reason                                                                                                                  |
| ----------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `# design`                                                                                                                                            | title                 | A heading, with no rule in it.                                                                                          |
| `# Agent run`                                                                                                                                         | `agent-run.md`, title | A heading, with no rule in it.                                                                                          |
| `# Amend`                                                                                                                                             | `amend.md`, title     | A heading, with no rule in it.                                                                                          |
| "You help one researcher settle the design decisions of a controlled experiment with human participants and freeze them in the study's design brief." | opening               | A description of the skill; steps 3, 6 and 7 hold the rules.                                                            |
| "The subagent `hci-researcher`, listed to the Agent tool as `experiment-proposal:hci-researcher`."                                                    | Files                 | A restatement: step 4 names the subagent by both names, and its pins hold them.                                         |
| "the script reads which research-wayfinder is installed."                                                                                             | Files                 | A description of what `check_proposal.py handoff idea` does; the rule beside it, print its lines as printed, is pinned. |
| "`review` reads them."                                                                                                                                | closing paragraph     | The reason for the pinned rule before it, say the status words exactly.                                                 |

"Steps 3, 7 and 8 wait for the user and say so." was in this table until the split, as a restatement of those steps' notes. It is for an interactive run, which never opens `agent-run.md`, so it stays in the main file and `test_designs_two_branches_are_their_own_files` now holds it there.

## What the measure does not show

A fragment counts as tested when deleting all of it fails a test. A pin may hold only part of a long sentence, so a rewording of the rest can pass. A move that keeps sentences whole is covered; one that rewords them is not, and needs its old and new sentences compared.

The "Done when" sentences showed a second gap: a test counts them, so deleting one failed although nothing read what it said. The new test pins what each one says, except step 4's, which had a pin of its own.
