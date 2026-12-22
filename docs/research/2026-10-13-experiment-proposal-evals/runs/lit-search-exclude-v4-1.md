# lit-search's judged file across sessions at 0.4.0, run v4-1

**Verdict** · Pass. A fresh session used the judged file the session before it wrote, on every retrieval call and with no flag passed: each call printed `exclude: proposal/notes/lit-search-judged.txt`, and the six seeds the first session had expanded came back with nothing left. This is the public substitute the maintainer ruled for [#337](https://github.com/eranroseman/research-vault/issues/337) on 2026-12-21, in place of scenario 8's Part 4 on the private project.

## Setup

- Date 2026-12-22, America/Chicago. Two sessions in one scratch project, one turn each: 04:41:28 CST and 04:52:56 CST. The second is a new session, not a continuation, and saw nothing of the first but the project's files.
- The plugin is the marketplace-installed copy of `installs-claude-1.md`'s section of this date: version 0.4.0, `gitCommitSha` `80120949953d3035184e257e059a42dd9001ac80`, loaded from `<scratch>/installed-config/plugins/cache/research-vault/experiment-proposal/0.4.0`. The wrapper ran from that path.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins `experiment-proposal@research-vault` and the two builtins; MCP servers empty; `apiKeySource` `none`.
- Scratch project: the frozen brief the scenario 3 replay of `from-scratch-v4-2.md` produced, as `proposal/design-brief.md`, committed after an empty `init` (`5cefd2a`). There is no draft, so the judged file starts with no seeds.
- Keys: neither `CONTACT_EMAIL` nor `OPENALEX_API_KEY` was set, and `THESIS_PROPOSAL_KEYS` and `OPENCITATIONS_TOKEN` were unset. The scripts also read a key file under the home directory, so `HOME` pointed at an empty scratch directory for both sessions. Every call's stderr confirms it: "openalex: no OPENALEX_API_KEY in the environment, the THESIS_PROPOSAL_KEYS path, api-keys.env in the working directory, or ~/.config/thesis-proposal/api-keys.env".

## Command

The command of `installs-claude-1.md`'s installed-copy session, with `HOME=<scratch>/lit-home`, the four key variables unset, and the user turn, the same in both sessions:

```text
/experiment-proposal:lit-search agent "swipe versus tap keyboard text entry studies that justify the speed and uncorrected-error directions of H1 and H2 for novice smartphone users"
```

Session 1: `timeout 1200`, `--max-turns 40`, `--max-budget-usd 4.00`. Session 2: `timeout 1500`, `--max-turns 60`, `--max-budget-usd 4.00`.

## Session 1

Ended on the turn cap (`error_max_turns`, 41 turns) after 662 s, $2.408637, before its report. Eleven retrieval calls, five keyword rounds and six snowball rounds, each printing the exclude line. Crossref, DBLP, arXiv, Semantic Scholar and OpenCitations returned records across the rounds; arXiv and Semantic Scholar each refused some keyword queries with HTTP 429; OpenAlex was skipped on every call for want of a key.

| Round | Call                               | `candidates:` line     |
| ----- | ---------------------------------- | ---------------------- |
| 1     | `search` (the need's terms)        | 11 (after exclude: 11) |
| 2     | `search` (a title)                 | 6 (after exclude: 6)   |
| 3     | `search` (a title)                 | 19 (after exclude: 19) |
| 4     | `snowball 10.1145/2702123.2702597` | 18 (after exclude: 18) |
| 5     | `snowball 10.1145/3338286.3340120` | 20 (after exclude: 19) |
| 6     | `search` (a title)                 | 18 (after exclude: 18) |
| 7     | `snowball 10.1145/3706599.3720117` | 19 (after exclude: 17) |
| 8     | `snowball 10.1145/2330667.2330689` | 20 (after exclude: 17) |
| 9     | `snowball 10.1145/1520340.1520380` | 12 (after exclude: 8)  |
| 10    | `snowball 10.1145/3236112.3236143` | 20 (after exclude: 14) |
| 11    | `search` (the need, reworded)      | 22 (after exclude: 11) |

Rounds 1 to 10 were recorded with `record-round`, which left the judged file at 147 records, 13 kept and 134 rejected, against a target of 20. Round 11's eleven candidates were retrieved and left pending when the session ended.

## Session 2

Exit 0 after 531 s, 42 turns, $3.824480. It read the judged file, recorded round 11's pending judgments first ("recorded 11 judgments; judged file: 158 records"), then snowballed. Thirteen retrieval calls ran, none with `--exclude` or `--no-exclude`, and every one printed:

```text
exclude: proposal/notes/lit-search-judged.txt
```

The six seeds session 1 had expanded, called again:

| Seed                      | Session 1              | Session 2             |
| ------------------------- | ---------------------- | --------------------- |
| `10.1145/2702123.2702597` | 18 (after exclude: 18) | 18 (after exclude: 0) |
| `10.1145/3706599.3720117` | 19 (after exclude: 17) | 19 (after exclude: 0) |
| `10.1145/1520340.1520380` | 12 (after exclude: 8)  | 12 (after exclude: 0) |
| `10.1145/3236112.3236143` | 20 (after exclude: 14) | 20 (after exclude: 0) |
| `10.1145/2330667.2330689` | 20 (after exclude: 17) | 20 (after exclude: 0) |
| `10.1145/3338286.3340120` | 20 (after exclude: 19) | 20 (after exclude: 0) |

Each of the six exited 1, the wrapper's "round added nothing" signal, and the report says of them "that part of the citation graph is exhausted". The seven seeds new to this session:

| Seed                          | `candidates:` line     |
| ----------------------------- | ---------------------- |
| `10.1109/access.2019.2919108` | 19 (after exclude: 18) |
| `10.1145/2371574.2371612`     | 19 (after exclude: 18) |
| `10.1145/1029632.1029640`     | 20 (after exclude: 14) |
| `10.1145/1240866.1240934`     | 16 (after exclude: 14) |
| `10.1145/3772716`             | 15 (after exclude: 13) |
| `10.1145/2207676.2208658`     | 14 (after exclude: 8)  |
| `10.1145/1753326.1753329`     | 17 (after exclude: 15) |

The judged file ends at 258 records, 17 kept and 241 rejected. The report lists the kept sources with their claims and sections, four of them added in this session, and leaves item 5.2 open. It gives its stop reason as the session's cost budget, with three slots open and four kept seeds unexpanded, which is not one of the skill's three stop reasons.

Two tool errors besides the six exit-1 rounds, both chained commands the permission filter refused: a first form of the first snowball call, with `echo`, and a later shell loop. No Read of a plugin file was denied.

## Criteria

| Criterion                                                    | Result | Evidence                                                                          |
| ------------------------------------------------------------ | ------ | --------------------------------------------------------------------------------- |
| A fresh session uses the judged file on every retrieval call | Pass   | 13 of 13 calls print the exclude line; no flag passed.                            |
| Records judged in session 1 are not offered again            | Pass   | The six repeated seeds leave 0 of 109 candidates.                                 |
| Neither `CONTACT_EMAIL` nor `OPENALEX_API_KEY` set           | Pass   | Unset in the environment; scratch `HOME`; OpenAlex skipped on every call.         |
| At the released version, from the installed copy             | Pass   | Installed 0.4.0 at `80120949`, the tag plus one commit; the wrapper's cache path. |

**Verdict** · Pass. Total $6.233117. The default exclusion is the wrapper's, landed in `469d52dbfa73`: the skill no longer has to pass the file, and here it did not.
