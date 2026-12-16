# Security review of experiment-proposal 0.3.0

## Reviewed

OpenAI Codex reviewed the shipped source on 2026-12-16 at tag `experiment-proposal--v0.3.0`, commit `61be2e0eeb6bcac12721385c3ada5c4d1e87ba71`. The literature clients carry upstream revision `c70113328b7862bba4e18cf3a29e4e6ab6fd50a4`. Later fixes appear in the dispositions below.

## Surfaces

| Shipped literature scripts         | Outbound HTTPS GET data and destination                                                                                                                                                   |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `search.py`, `dblp.py`, `arxiv.py` | The dispatcher sends a query to selected indexes. DBLP receives query, format and hit count at dblp.org. The arXiv Atom endpoint at export.arxiv.org receives terms and result limit.     |
| `crossref.py`, `snowball.py`       | api.crossref.org receives search terms or DOIs for works, references and metadata enrichment. Graph expansion shares seed DOIs with its providers and can send returned DOIs to Crossref. |
| `openalex.py`                      | api.openalex.org receives queries, DOI lookups or graph filters using returned work identifiers. The API key travels in the URL query.                                                    |
| `semantic_scholar.py`              | api.semanticscholar.org receives terms, or a DOI in a graph or recommendation path, requested fields and limits.                                                                          |
| `opencitations.py`                 | api.opencitations.net receives a DOI in a references or citations path and the optional environment token in the authorization header.                                                    |
| `common.py`                        | Builds query strings, supplies the User-Agent, processes redirects and retains challenge cookies in memory. Responses are size-limited.                                                   |

Search text can disclose an unpublished study topic. Each initial URL starts from a client-defined origin. Record URLs are bibliography fields. The clients do not fetch arbitrary publisher links. Every index receives the upstream product/version and repository URL in the User-Agent, plus a mailto address when CONTACT_EMAIL is set.

## Checks performed

Searched the shipped Python for `subprocess`, `eval`, `exec`, `os.system`, `pickle` and `shell=True`. No execution or deserialization through those interfaces was found. Traced calls that open, read and write data, including these boundaries.

- Credential lookup resolves OPENALEX_API_KEY and CONTACT_EMAIL independently from the environment, then THESIS_PROPOSAL_KEYS, then the working directory's api-keys.env, then ~/.config/thesis-proposal/api-keys.env. The parser reads UTF-8 assignments, ignores comments and extracts the requested name without executing the file. OPENCITATIONS_TOKEN comes directly from the environment.
- Ordinary requests use the default urllib redirect policy. DBLP's challenge flow accepts one bounded-delay refresh to the same scheme, host and port at the verifier path. It rejects userinfo and already-redirected challenge responses. Its separate opener collects the cookie without following the verifier redirect, then retries the original request.
- The wrapper reads the caller's optional `--exclude` file locally. The file's contents do not travel with the query. A nonempty result goes to stdout or replaces the caller's `--out` path with UTF-8 records, subject to host permissions and ordinary symlink resolution. Stderr includes the query or seed, source counts and diagnostics. Remote strings become double-quoted YAML scalars with JSON escaping and additional control handling. Numeric year fields may be bare. The tagged escaping gap is recorded below.
- The checker reads its bundled checklist and the caller's UTF-8 brief, review or draft. Draft switches supply section names, word and reference bounds, supervisor and reporting options. Handoff examines the Claude config directory's installed plugin registry, recorded installation paths and user/project wayfinder skill files. It renders suggested commands and optional target paths as text. Its output is stdout or stderr, with no file write, network request or command execution.
- The HCI agent grants Read, Grep and Glob. Neither hooks/hooks.json nor scripts/guard_hci_scope.py exists in the release tree. The ethics board's marked edits disable model invocation, direct the host to write proposal/ethics-review.md, permit an unattended review with missing inputs identified, and require answers grounded in supplied material. Its Codex YAML supplies the display text and explicit invocation prompt and disables implicit invocation. Sensitive study or consent details can therefore appear in the host transcript and review file.

## Verified statically only

For Claude Code, effective delegation, tool permissions and access to unrelated files depend on the installed host. Issue #240 records a later Claude hook check. For Codex, explicit invocation, agent availability and permission enforcement need separate host observations. On both hosts, confirming which paths actually enter a model transcript, how credentials are redacted from host logs, and where an ethics review is written requires a run with synthetic inputs. The source review contacted no indexes and used no credentials. Redirect behavior below is based on the installed Python 3.12.3 standard-library source. Provider behavior, other interpreter versions and proxy policies were not exercised.

## Findings

| Finding at the tag                                                                                                                                            | Severity | Disposition                                                                                                                             |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| A remote title can visually reorder displayed records with bidirectional controls or emit terminal controls in the kept-title diagnostic.                     | Medium   | [#325](https://github.com/eranroseman/research-vault/issues/325), fixed after release in `bc9e766b` by escaping the output.             |
| Asking the agent to announce available indexes before the first search encourages it to inspect credential sources.                                           | Medium   | [#238](https://github.com/eranroseman/research-vault/issues/238), fixed in `bc9e766b` by using first-round stderr.                      |
| The HCI agent's read and search tools can bring unrelated project files into a consultation.                                                                  | Medium   | [#240](https://github.com/eranroseman/research-vault/issues/240), Claude mitigation in `d3388f91`. Codex delegation is tracked in #339. |
| An ordinary cross-origin redirect can forward the optional OpenCitations token. The reviewed Python handler copies authorization into the redirected request. | High     | [#358](https://github.com/eranroseman/research-vault/issues/358). Restrict authenticated redirects to the original HTTPS origin.        |

## Verdict

blocking findings: 1

The authenticated redirect can disclose a reusable credential outside the service the user authorized. This is a static finding about the tagged implementation. No token disclosure was observed.
