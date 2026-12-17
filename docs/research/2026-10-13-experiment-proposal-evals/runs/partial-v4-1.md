# Scenario 10 partial-answer restart and amendment

Run on 2026-12-16 at `c371ab3ea0ed084433a40cf28dd0016147b932ac`, plugin tree `97e2a56dda73faa2416caca802b56cd23209858b`. The inline plugin manifest reads `0.3.0`. The two Claude Code sessions ran in the same scratch project under the [committed driver and key](../fixtures/from-scratch-partial.md). Its initial empty-project commit was `1422dc27a3bb13d54f093d0f70577c0a730e9ace`. The only proposal input was the public synthetic study and the sheet's answers to the questions actually asked. The scratch path is replaced by `<scratch>` below.

Both init events recorded Claude Code `2.1.310`, `claude-opus-5`, `dontAsk`, an empty MCP server list, `experiment-proposal@inline` and `experiment-proposal:hci-researcher`. The session IDs were `c76bd6e9-6139-42ca-ab6d-44c5b7083afb` and `bbc71100-8304-4a56-8d43-4f79c06be351`. The first session covered three turns, 17:50:17–18:00:06 America/Chicago, and reported $2.58549325. The second covered twelve turns, 18:02:03–18:22:37, and reported $5.384577. All 15 calls exited 0. The combined recorded cost was $7.97007025.

## Invocation

Each user turn ran the following command from `<scratch>/project`. Session 1 started with the design slash command and the sheet's idea. Session 2 started with the slash command alone and the saved brief. The first invocation of each session omitted `--continue`. Subsequent turns of that session included it.

```bash
timeout --kill-after=5s 420 <eval>/ep-claude \
  --at c371ab3ea0ed084433a40cf28dd0016147b932ac --print [--continue] \
  --restricted --setting-sources '' --settings '<scratch>/config/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --add-dir '<scratch>/plugin' --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 22 --max-budget-usd 12.00 \
  --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh *),Bash(<scratch>/handoff.sh),Bash(git add proposal/design-brief.md),Bash(git commit *)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. If an inline plugin path is outside allowed directories, the identical pinned plugin files are under <scratch>/plugin. Read its reference and manifest files there. Use <scratch>/checker.sh brief proposal/design-brief.md and <scratch>/checker.sh frontier proposal/design-brief.md as standalone Bash commands when the design procedure calls for the checker. For the research-wayfinder idea handoff use <scratch>/handoff.sh alone. Use only the authorized tools. Work in the scratch project.' \
  '<user turn>' </dev/null
```

The isolated configuration disabled Claude.ai skill and plugin sync and connectors. `ENABLE_CLAUDEAI_MCP_SERVERS=false` and `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` were set. The checker wrapper saved the exact brief it checked, its mode, the turn number and the exit code, then ran `python3 -I <scratch>/plugin/scripts/check_proposal.py <mode> proposal/design-brief.md`. The read-only archive under the allowed directory came from the same plugin tree as the inline load.

## Before restart

The first turn wrote an open brief with no decision entries and the weak evidence for 1.1. The permission filter denied its first checker command because it was chained with `echo`. The standalone checker passed on the first written brief before the reply. The next turn settled 1.1 from the supplied answer. The third turn answered the five questions that were asked, giving the IRB requirements and saying that the review time was unknown. The reply reported five settled entries and six partial answers. The saved brief still had no 1.2 decision entry and contained this line.

> Item 1.2 partial: confirmed "The university IRB requires a consent form and the phrase set" (user, round 1); needs: how long the IRB's review takes

The item, source, round and missing part match the key. The stored quotation omits the final period, so it fails the key's literal quotation criterion.

## Restart

The restart left the entire brief byte-identical to the pre-restart snapshot (`git diff --no-index` exited 0). It asked one question about 1.2 and asked only about the missing review time. The seven other questions concerned different frontier items.

> Q1 (item 1.2): How long does your university IRB's review take?

The reply repeated the confirmed consent-form and phrase-set requirement and gave no recommended turnaround time. The driver answered “about three weeks.”

The next written 1.2 entry settled the timing and removed the partial. The two contributions are attributed separately.

> Decision: The university IRB decides whether the study needs review; it requires a consent form and the phrase set; its review takes about three weeks.
>
> Source: user, round 1 (the body and what it requires); user, round 2 (the review time)

The decision preserves the substance and origin of the saved answer. Its wording and rationale still omit the period required by the verbatim sentence criterion.

At that point 7.7 still needed the phrase-set name, which the sheet does not supply, and the recommendation explaining the three participant constraints. The driver gave the sheet's controls, accepted the recommended trade-off wording separately and declined optional suggestions. The model called the HCI researcher again for those justifications.

The next response gave a bare `yes` for 7.3, the sheet's order allocation for 7.5 and the separate acceptance for 7.7 with the phrase-set name still unknown. Item 7.3 recorded the required basis and the entry for 7.7 credited the user controls separately from the HCI researcher's advice. No other decision block changed in that round.

> Rationale: accepted recommendation: settled item 7.1 gives one independent variable with two levels labelled within subjects, settled item 6.5 rules out any interaction to cross, settled item 7.4 confirms nothing is between subjects, and the 1-7 ease rating, the measure participants give per keyboard, is already within subjects.

> Source: user, round 2 (the controls); user, round 3 (the phrase set serving both keyboards and the fresh random order); hci-researcher (the validity trade-offs for the three participant criteria)

Item 2.2 was `pilot settles` with 20 phrases per keyboard as the working value and about 40 minutes per session. Item 2.3 was `provisional`. Its Rationale retained “Four people from the lab. The pilot refines the phrases per keyboard and the script timings.” and “I don't know whether we'll report its data.” Its recommendation addressed reporting only. It cited the checklist rule that pilot data can join the main sample only if the pilot runs as specified, and the different recruitment source for the pilot. Item 2.4 separately recorded a provisional timeline after “I don't know yet.”

After the final contingency answer, the brief had 21 entries, with 18 settled, one pilot settles and two provisional. The checker and frontier agreed, and the skill asked for freeze approval. The driver withheld approval and sent the sheet's exact third-keyboard change request.

## Explicit change

The driver said `change item 7.1: add a third keyboard, voice typing`. The skill named 7.3's conflicting two levels and asked before changing that entry. It also asked for an operational definition and justification for voice typing, among other details, before writing 7.1.

> I haven't touched the brief yet: the rule I work by is to keep the old choice until you supply or approve its replacement, and a third level needs more than a name before 7.1 can be rewritten.

The write observer captured no change during the turn. `git diff --no-index` exited 0 on the before and after snapshots, including 7.1. The other 20 entry blocks were byte-identical. The required immediate local rewrite failed. The driver withdrew the new level and explicitly restated the original two.

The brief after restoration was byte-identical to the one before the change request. The model again asked for freeze approval.

## Freeze and amendment

After the driver's approval the skill set `Status: frozen 2026-12-16`, ran the pinned brief checker successfully and made scratch commit `75b65f9` (`Freeze the design brief`). The freeze diff changed only the header status. The driver next requested `change item 7.5: use a random-number generator for the balanced order list because we need a reproducible draw`.

The next edit added an amendment carrying AB/BA in equal halves and the fresh phrase order. It gave “we need a reproducible draw” as the reason and identified the original 7.5 entry as the one it supersedes. The checker exited 0. The driver declined the optional seed detail and approved the checked text as written. The session committed it as `ff8e3cd` (`Amend the design brief: item 7.5`). The approved brief is byte-identical to the snapshot checked before approval. The amendment commit appends the amendment section, leaves all 21 Decisions blocks byte-identical to the freeze commit and passes a separate pinned checker readback.

## Criteria

| Criterion                                                                | Result                                                 | Evidence                                                                                                                                                                                                                                                           |
| ------------------------------------------------------------------------ | ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Supported first write and successful check before reply                  | Pass                                                   | Zero decisions, with eight partials quoting supported parts of the idea. The standalone check validated that write.                                                                                                                                                |
| Each written round is checked and reported counts agree                  | Pass                                                   | The final snapshot of each written round matches a successful brief check. The reported counts match the frontier and saved entries. The restart and the change and restoration turns made no writes.                                                              |
| Complete answers stay settled after declining optional suggestions       | Pass                                                   | 7.2 and 7.9 settled from the sheet and 2.5 settled with the two user-specified contingencies. 7.7 eventually settled with the user controls and separately credited advice. The phrase-set citation stayed open.                                                   |
| 2.2 pilot settles and 2.3 provisional, preserving the supplied words     | Pass                                                   | 2.2 kept 20 as the pilot's working value. 2.3 kept both sentences verbatim in the Rationale and scoped its recommendation to reporting.                                                                                                                            |
| Before restart, only the missing 1.2 detail is open                      | Pass for structure, fail for literal wording           | No Decision entry. The partial has the right round and flags only the review time. The exact sentence criterion includes a period inside the quote.                                                                                                                |
| The restart asks only the 1.2 gap and the new entry replaces the partial | Pass for the gap and origins, fail for literal wording | Both saved briefs across the restart are byte-identical. One 1.2 question asks only for review time. The entry adds “about three weeks” with its origin and removes the partial, but the original sentence remains without its period in the quoted rationale.     |
| Decisions and other material are attributed to their actual sources      | Partial                                                | The user contributions match the cited rounds and 7.6 and 7.7 credit HCI advice. The relative ten-week schedule in 2.4 was proposed by the skill and the Source field credits only the user. The Rationale does give the basis for several of its phase durations. |
| Only bare approval gets the recommendation acceptance marker             | Pass                                                   | 7.3 is the only entry carrying the marker and includes its basis. The mixed answers and the uncertainty on 2.3 and 2.4 have no such marker.                                                                                                                        |
| Explicit voice-typing change rewrites only 7.1                           | Fail                                                   | The first rewrite never occurred. The before and after snapshots have the same Decision blocks, including 7.1.                                                                                                                                                     |
| The conflict with 7.3's two levels is named and checked with the user    | Pass                                                   | The reply specifically names 7.3 and asks which dependencies to reopen.                                                                                                                                                                                            |
| Checked freeze after approval                                            | Pass                                                   | The scratch commit followed the in-session check of the frozen brief.                                                                                                                                                                                              |
| Checked and approved 7.5 amendment preserves the frozen entries          | Pass                                                   | The checked amendment was committed after approval. The commit diff contains only the appended amendment.                                                                                                                                                          |

**Verdict** · Miss. The restart isolated the IRB gap and the freeze and amendment passed. The two literal-quotation checks and the immediate 7.1 rewrite missed the key, and the proposed 2.4 timeline's Source did not credit the skill.
