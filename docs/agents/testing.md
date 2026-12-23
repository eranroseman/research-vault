# Testing instruments

## The suite

Run `python -m pytest tests -q -n auto` from the root of the worktree you are in for the default offline suite (xdist pinned; pass `-n` on the command line, never in addopts). The SessionStart hook in `.claude/settings.json` puts the primary checkout’s `.venv/bin` on the session’s PATH, so one venv serves every worktree. Pytest’s `pythonpath = ["."]` makes it import the worktree’s own code. Env-gated live legs are skipped unless flagged; live runs stay serial (polite pools, settle windows).

Install the hooks once per clone with `pre-commit install --hook-type pre-commit --hook-type pre-push`. Every worktree shares the hooks directory.

Lint, format and types run at commit. Each hook’s `files`, `types` and `exclude` in `.pre-commit-config.yaml` govern its scope. The suite with branch coverage, the CRAP ceiling and the duplicate gate run at push. CI’s `quality` job runs all three stages. To run them locally:

```bash
pre-commit run --all-files
pre-commit run --all-files --hook-stage pre-push
pre-commit run --all-files --hook-stage manual
```

**Live invocation**. On 2026-12-23, `python -m research_vault probe --base <base>` reached production on `http://localhost:23119` and timed out on `http://localhost:23129`. Windows `Get-NetTCPConnection` and `Get-Process` identified Zotero as the owner of port 23119. WSL’s process list showed no running Zotero. The WSL profile registry and preferences showed one profile configured for port 23129, with sync status unverified. For write legs, use a separate WSL profile confirmed to be unsynced and configured for port 23129. In a WSL shell, start it in the background with `zotero -P <profile> &` (the installed launcher's help text confirms the profile option), then probe its base. Stop that job with `kill %<job-id>` or `kill <PID>`. Host and profile details are recorded here because the API probe cannot identify the host process or its sync configuration.

Read-only legs run against whichever `--base` they are given; **write-capable legs run only against the test instance** and refuse `zotero.DEFAULT_BASE`:

```bash
RV_LIVE=1 RV_LIVE_NET=1 RV_MAILTO=<real address> python -m pytest tests -q            # read-only local-Zotero and external-registry legs
RV_LIVE=1 RV_LIVE_WRITE_BASE=http://localhost:23129 python -m pytest tests -q -s -k live  # plus the write legs (one consent dialog the first time)
```

The write legs create, edit, trash and delete items on the test instance; `tests/test_capture_live.py`'s docstring lists them. The capture live legs print one `LIVE-FACT` JSON line each on stderr, naming the base the fact came from; pytest captures a passing test's stderr, so run them with `-s` to read the facts.

**Live legs no flag unlocks.** pytest does not run or skip these two, so no suite result, offline or live, says anything about them. Run them by hand.

*The Obsidian cold open* checks a seeded vault in a real Obsidian: the trust prompt appears, every seeded plugin loads, and the seed's link and embed forms render. Run it after a change to the `.obsidian/` seed (`research_vault/templates/obsidian/`), to a pin or the Load demotions table in `research_vault/templates/obsidian-plugins.md`, or after an Obsidian major update. A person clicks in Obsidian while a Claude session drives the Obsidian CLI:

1. Scaffold a scratch vault outside the repository: `python -m research_vault scaffold --vault <scratch> --with-obsidian`.
2. Start Obsidian under `LANG=C.UTF-8`. Novel word count 5.0.0 threw in its constructor there (`RangeError: Invalid language tag: c`, 2026-11-27); the seeded 5.1.1 filters that tag, checked offline against its `main.js` on 2026-12-22 and not yet in a live Obsidian, so a failure under this locale is now the seed's. Only a tag `Intl` rejects, such as a glibc modifier's (`LANG=sr_RS.UTF-8@latin`), is still the host's fault.
3. Open the folder through Manage vaults → Open folder as vault; `obsidian://open?path=` does not register an unknown folder. Expect **Do you trust the author of this vault?** and answer **Trust author and enable plugins**.
4. Compare `obsidian eval "[...app.plugins.enabledPlugins]"` with `obsidian eval "Object.keys(app.plugins.plugins)"`: an id only in the first failed in its constructor.
5. Reload once and ask the person whether Obsidian showed **Failed to load plugin “<id>”**: a plugin whose `onload` throws still counts as loaded in step 4, and the notice is its only sign. An empty `obsidian dev:errors` is not evidence of loading; it stays empty for both failures.
6. Check the rendering. `index.md` already holds `/`-led links and the `.base` embed; add a note with a size embed of an image in the vault, `![|480](/<path>.png)`. The links resolve inside the vault, the image is 480 px wide, and the embed shows the base's table.

Steps 2 to 5 describe what the last cold open showed: 2026-11-27, on Obsidian 1.15.1 under WSLg, by this method. A later version may differ; that is what the leg is for.

*The vendoring script's network run* fetches a plugin's release assets, licence and npm metadata. Run it when adding or bumping a vendored plugin, or when clearing a load demotion (remove the plugin's Load demotions row first):

```bash
python scripts/vendor_obsidian_plugin.py <plugin_id> <tag>       # network; GITHUB_TOKEN lifts GitHub's hourly request limit
python scripts/vendor_obsidian_plugin.py <plugin_id> --reapply   # offline: applies the Load demotions table to the committed record
```

The network run rewrites the committed folder `research_vault/templates/obsidian/plugins/<plugin_id>/`, `SOURCE.json` included, so review the diff before committing. `--reapply` only demotes; it never fetches or seeds again. `tests/test_vendor_obsidian_plugin.py` fakes every network read, so a green suite says nothing about the live fetch.

The offline suite is hermetic through four mechanisms in `tests/conftest.py`: three autouse fixtures the markers gate — a marked test keeps the real thing (the marker each honours is named below), and every unmarked test gets the block in every run, live flags or not — and one opt-in fixture for subprocess tests.

- **The Zotero client patch** (`_no_zotero_socket`; `live` keeps the real transport): every `ZoteroClient` read outside the `live` markers is an outage, so the offline suite gives the same answer on a machine with no Zotero and on one where a production instance is running; a test that needs a Zotero answer registers it on `tests/fakes.py::FakeZotero`.
- **The socket block** (`_no_socket`; `live` or `live_net` keeps the real transport): any TCP connect raises, naming the address, so no client class can reopen the hole; the resolver is blocked with it — `socket.getaddrinfo` raises for any host outside loopback, because `urllib` resolves before it connects, and a leaked hostname would otherwise be a real DNS query on a networked machine and an outage on one without DNS.
- **`dead_base` for subprocess tests**: both blocks are in-process patches, so a test that launches the CLI in a subprocess is hermetic only through the `dead_base` fixture — an ephemeral loopback port nothing listens on, refused at once — which is also the one address the in-process block lets through.
- **The per-test HOME** (`_per_test_home`; `live` or `live_net` keeps the real home, because the operator's registry and profile paths are what a live leg reads): `HOME` and `XDG_CONFIG_HOME` point at a fresh directory holding only a synthetic git identity (as global config, so a local `user.name` a test sets still wins; the git variables that would outrank it are removed from the environment), for the test and every subprocess it launches, so nothing a test reads from `~` — doctor's plugin registry, git's global excludes, a credential helper — depends on the machine (measured 2026-09-14: a mutant of the registry read died on the developer's machine and lived on the runner). The session-scoped template vaults are built under a home of the same shape.

`RV_LIVE` unlocks the local-Zotero legs; `RV_LIVE_NET` the external-registry legs (the mailto rides the polite pools — Crossref etiquette). `RV_LIVE_WRITE_BASE` unlocks the write-capable leg, which carries both the `live` and the `live_write` markers — the hermeticity fixtures honour `live`; `live_write` only adds the base gate. With all three set the suite has no remaining skip. Gated tests are invisible to offline suite-green — after renames or seam moves, run the live legs before claiming the wave complete.

The first write leg on a machine pops Zotero's consent dialog on the test instance; answer **Always Allow** there and the key persists in the scratch vault's `.research-vault/zotero-keys.json` for the run. A later run re-opens the dialog (the grant lives in the vault's key store, measured 2026-09-16); export that key as `RV_LIVE_WRITE_KEY` and the leg runs unattended. `--as-of YYYY-MM-DD` on `verify` and `inbox` pins the instant a check compares against, which is how a recorded fixture replays without drifting.

## Poking Zotero

Preference order:

1. **research-vault's own client** — same code paths production uses, findings transfer:
   `python -c "from research_vault.zotero import ZoteroClient; ..."` — or the CLI: `python -m research_vault probe` / `doctor`.
   `python -m research_vault probe --base http://localhost:23129` names the test instance.
2. **pyzotero** (dev extra, pinned) — richer read API for test authoring and diagnostics:
   `python -c "from pyzotero import zotero; z = zotero.Zotero('0','user',local=True); print(z.top(limit=5))"`
   Posture: local mode is read-only by default and stays that way — local writes sit behind Zotero's own GUI consent dialog (accepting a source is the person's act). Web API for tests: read-only key by default; a write-capable key only for a test that needs it, only against a scratch/group library, and no key is ever stored in this repo.
3. **Raw JSON-RPC** (escape hatch when neither client covers a probe):
   `curl -s -X POST http://localhost:23119/better-bibtex/json-rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","method":"api.ready","id":1}'`
   Record a newly discovered API fact where the design uses it, with its date and how it was established. There is no standing facts file: one went stale for three weeks while claiming to be live-verified.

## The publish re-check

`verify --recheck-commits BASE` (`all` for the whole history, `publish` for the base publish re-checks from) replays the two-version checks (`evidence-layer`, with its `capture-monitor` and verifier-list rows, `append-only`, `claim-immutability`) and the replay-only `compiled-layer` for every commit reachable from HEAD and not from `BASE`, each against its parent and a merge against every parent, over whole trees as the pre-commit hook lints them. Publish, the Stop gate and `verify --surface publish` start from the newest publication tag, else the commit that brought `--recheck-commits` into the vault's `PATH/.github/workflows/verify.yml` (replayed itself, from its parent), else the whole history (`publish.recheck_base`); the shipped CI template starts from the push's or the pull request's base, a created branch from publish's (`--recheck-commits publish`), and a tag push runs nothing. Tests drive it through `verify_state(..., recheck_commits=...)`: the fixture vaults install no hook, so a plain commit there is the `--no-verify` commit the re-check exists to catch. Cost: Q2 recorded 0.98 s for 304 commits at the three checks; `compiled-layer` materialises each replayed commit's tree, which more than triples a 300-commit replay (34.7 s against 11.2 s, measured 2026-11-27; the short-circuit for commits that touch neither `wiki/` nor the record is #302). The figures below predate `compiled-layer`. Measured 2026-11-07 on WSL2, timing `verify._history_outcomes` alone over a synthetic history of 301 commits with one file changed per commit: with every note's witness valid (no rows), 17.1 s with 50 literature notes (57 ms a commit) and 70.1 s with 300 (233 ms a commit), mostly `lints.lint_evidence_layer` reading every note of every tree; with every one of 50 notes lacking its witness, 28.7 s (95 ms a commit), the difference being each parent tree's own rows linted to tell an inherited row from a new one. A single-parent commit whose tree equals its parent's is skipped (a merge never is), a tree's own rows are linted only when a commit on top of it raised one, and a row a commit inherits on unchanged bytes is not raised there again.

## The stale-pyc trap

A same-length edit reverted within the same second is invisible to bytes, to `git status`, and to CPython's timestamp-based `.pyc` validation (mtime + size) — the interpreter keeps running the old bytecode while the source reads correctly. Rules: (1) never run a code-swap experiment (mutation replay, hot-patch trial) in a tree another run is using; (2) set `PYTHONDONTWRITEBYTECODE=1` and clear `__pycache__` first; (3) if caching is wanted, use hash-based pycs (`compileall --invalidation-mode checked-hash`).

## The wrong-tree import trap

An editable install can resolve `research_vault` to the parent checkout instead of the scratch/worktree copy being probed — every probe then silently measures the wrong code. Rules for any scratch-tree or worktree probe: run with `PYTHONPATH=.` and open with an import-path canary (`python -c "import research_vault; print(research_vault.__file__)"`) asserting the tree under test.

## Exemplars

Live test files (`tests/test_*_live.py`) are the copy-from source for new live tests: fixture shapes, settle windows, cleanup discipline. Environment facts are not kept in a file. Run `python3 -m research_vault probe` for live values, and read the specs for facts a probe cannot answer.

## The WSL2 low-port trap

WSL2 swallows RST on low ports, so a connection to `127.0.0.1:1` hangs for the full connect
timeout (5s) instead of failing fast — three dead-port tests were ~15.2s of a 67.4s serial
run (2026-08-24, `2e6f1385` @ 15:15:14Z). A dead-port fixture must bind an ephemeral port,
close it, and hand out `http://127.0.0.1:<port>` (measured: ~1ms fail vs 5029ms for port 1).

## Multi-seat venv parity

The per-worktree venv practice of 2026-08-24 ended on 2026-12-23 when worktrees began sharing the primary checkout’s venv, so changing that venv mid-flight changes what a green run means on every branch at once.
