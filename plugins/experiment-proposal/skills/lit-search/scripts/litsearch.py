#!/usr/bin/env python3
"""litsearch.py: the lit-search skill's one entry point, over the nine scripts
vendored beside it from hutzelmann/thesis-proposal-skills (MIT, v0.10.0).

Usage:
    litsearch.py search "<query>" [--limit N] [--sources a,b,c]
                 [--dblp-query "<two or three terms>"] [--exclude FILE | --no-exclude]
                 [--compact | --full] [--out FILE] [--judge]
    litsearch.py snowball <DOI> [--direction both|backward|forward] [--limit-per-seed N]
                 [--exclude FILE | --no-exclude] [--compact | --full] [--out FILE] [--judge]

    litsearch.py record-round [--exclude FILE] --round ID '[["kept", "reason"], ...]'

The records go to stdout as CSL-YAML with every string a double-quoted JSON
scalar, each character outside YAML's printable set, and the line breaks NEL,
U+2028 and U+2029 and directional controls escaped. Lone surrogates become
U+FFFD. The default is compact (title, author surnames, year, venue, DOI,
abstract cut to 300 characters), --full adds id, given names, URL, type and source
and cuts the abstract at 1,500. The wrapper uses
proposal/notes/lit-search-judged.txt in the working directory when it exists.
--exclude FILE selects another file; --no-exclude disables filtering. The
judged file may start with # target: N to cap managed keeps. It has
one record per line `<DOI or title> | <kept or rejected> | <reason>`. The
exclusion reads only the first field: every record whose DOI or title it holds
is dropped, except, in search mode, a record whose title is the query itself
(compared normalized): that search is the title lookup for a source's DOI, and
the source is in the judged file by its title. A managed round also reads the
second field: each `kept` counts toward the target. --out writes the records to
that file instead.
With --judge and a judged file, save the candidate order and print a round ID.
Run record-round with that ID and one verdict and reason per candidate before
the next round. A lock file beside the judged ledger coordinates these calls.

Stderr reports `exclude: <path>` or `exclude: none`, the vendored scripts'
own notes verbatim, then one line per index `<index>(<returned>, <kept>) query="<query>"`, the line
`semantic_scholar: skipped (HTTP 429); snowball's graph endpoints cover it`
when that index refused a search, `kept "<title>" despite the exclude: it is
the title searched for` for each record the exception keeps, and
`candidates: N (after exclude: M)`.

Exit 0: records printed or written. Exit 1: no record left, the round added
nothing. Exit 2: a file could not be read or written, the arguments were
malformed, or the interpreter is older than 3.11. Exit 3: the target
is filled and no managed round was started.
"""

from __future__ import annotations

import argparse
import contextlib
import errno
import io
import json
import re
import secrets
import stat
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from http.client import HTTPMessage
    from typing import IO

# The vendored scripts disable bytecode only when they are the main program.
# Keep their imports here from writing into the installed plugin.
sys.dont_write_bytecode = True

# The vendored siblings import each other by bare name: first on sys.path when
# this file runs as a script, and put there for any other caller.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402
import dblp  # noqa: E402
import search  # noqa: E402
import snowball  # noqa: E402


def _origin(url: str) -> tuple[str, str | None, int | None]:
    parts = urllib.parse.urlsplit(url)
    port = parts.port or {"https": 443, "http": 80}.get(parts.scheme)
    return parts.scheme, parts.hostname, port


class OriginBound(urllib.request.HTTPRedirectHandler):
    """A redirect that leaves the origin a request was sent to (another scheme,
    host or port) carries the User-Agent and no other header, so an index's
    credential (OpenCitations' authorization header) stays with that index.
    urllib's own handler copies every header to the next request, whatever its
    host."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> urllib.request.Request | None:
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and _origin(newurl) != _origin(req.full_url):
            new.headers = {
                name: value
                for name, value in new.headers.items()
                if name == "User-agent"
            }
        return new


# The vendored module is not edited (its bytes are pinned), so the policy is
# installed on the opener its fetch reads at call time. The cookie jar, and with
# it the DBLP challenge policy, is the vendored one; the pass step's opener,
# which follows no redirect, is left alone.
common._OPENER = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(common._JAR),
    OriginBound(),
)

TARGET = re.compile(r"^# target: (\d+)$")
DEFAULT_JUDGED = Path("proposal/notes/lit-search-judged.txt")
ABSTRACT_COMPACT = 300
ABSTRACT_FULL = 1500
DEGRADED_429 = "note: source degraded — semantic_scholar: HTTP 429"
SKIP_429 = "semantic_scholar: skipped (HTTP 429); snowball's graph endpoints cover it"
KEPT_SEARCHED = "kept {title} despite the exclude: it is the title searched for"
DEFAULT_SOURCES = [name for name in search.SEARCH_SOURCES if name != "dblp"]
# What JSON leaves raw and a YAML parser refuses or alters: the characters
# outside YAML's printable set (DEL, the C1 controls, U+FFFE, U+FFFF) and the
# line breaks NEL (U+0085), U+2028 and U+2029, which YAML folds together with
# the spaces beside them. Also escape bidirectional display controls so
# records show their actual order in an editor or terminal.
YAML_ESCAPE = re.compile(
    r"[^\t\n\r\x20-\x7e\xa0-\u2027\u202a-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]"
    r"|[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]"
)
# Half a UTF-16 pair, from a \ud800-style escape in a server's JSON: no
# character, so no UTF-8 file and no YAML parser holds it; it becomes U+FFFD.
LONE_SURROGATE = re.compile(r"[\ud800-\udfff]")


class Tee(io.TextIOBase):
    """Writes to a stream and keeps a copy: the vendored notes reach stderr
    verbatim and can still be read afterwards. (Accepted by mypy as the
    argument of contextlib.redirect_stderr; probed 2026-10-24 with the repo's
    mypy at check_untyped_defs.)"""

    def __init__(self, stream: TextIO) -> None:
        self.stream = stream
        self.copy = io.StringIO()

    def write(self, text: str) -> int:
        self.stream.write(text)
        self.copy.write(text)
        return len(text)

    def flush(self) -> None:
        self.stream.flush()


def keep_target(lines: Sequence[str]) -> int | None:
    for index, line in enumerate(lines):
        if match := TARGET.fullmatch(
            line.removeprefix("\ufeff") if index == 0 else line
        ):
            return int(match[1])
    return None


def ledger_statuses(lines: Sequence[str]) -> list[str]:
    return [
        line.split("|", 2)[1].strip()
        for line in lines
        if "|" in line and not line.lstrip().startswith("#")
    ]


def read_exclude(lines: Sequence[str]) -> tuple[set[str], set[str]]:
    """The first field of every record line, read as a DOI and as a title."""
    dois: set[str] = set()
    titles: set[str] = set()
    for raw in lines:
        first = raw.split("|", 1)[0].strip()
        if not first or first.startswith("#"):
            continue
        if first.startswith('"'):
            with contextlib.suppress(json.JSONDecodeError):
                decoded = json.loads(first)
                if isinstance(decoded, str):
                    first = decoded
        if doi := common.clean_doi(first):
            dois.add(doi)
        if title := title_key(first):
            titles.add(title)
    return dois, titles


def title_key(title: str) -> str:
    # The vendored ASCII match stays in use for existing titles. Its empty
    # result for a non-Latin title would otherwise make that title unexcludable.
    return common.normalize_title(title) or " ".join(title.casefold().split())


def excluded(record: dict, dois: set[str], titles: set[str]) -> bool:
    doi = common.clean_doi(record.get("DOI"))
    title = title_key(record.get("title", ""))
    return (doi is not None and doi in dois) or (bool(title) and title in titles)


def apply_exclude(
    records: Sequence[dict], dois: set[str], titles: set[str], searched: str
) -> tuple[list[dict], list[dict]]:
    """The records the exclude leaves, and among them those it names but keeps:
    a record whose normalized title is `searched`, the normalized query of a
    search (empty for a snowball), is the paper a title lookup is for."""
    kept: list[dict] = []
    despite: list[dict] = []
    for record in records:
        if not excluded(record, dois, titles):
            kept.append(record)
        elif searched and title_key(record.get("title", "")) == searched:
            kept.append(record)
            despite.append(record)
    return kept, despite


def sources_of(record: dict) -> list[str]:
    return [tag for tag in str(record.get("_source", "")).split(",") if tag]


def source_lines(
    queries: dict[str, str],
    records: Sequence[dict],
    kept: Sequence[dict],
    default_query: str,
) -> list[str]:
    """`<index>(<returned>, <kept>) query="..."` for every queried index;
    returned counts the records carrying the index's tag after the vendored
    de-duplication, kept those left after the exclude."""
    counts: dict[str, list[int]] = {tag: [0, 0] for tag in queries}
    for record in records:
        for tag in sources_of(record):
            counts.setdefault(tag, [0, 0])[0] += 1
    for record in kept:
        for tag in sources_of(record):
            counts.setdefault(tag, [0, 0])[1] += 1
    return [
        f'{tag}({returned}, {left}) query="{queries.get(tag, default_query)}"'
        for tag, (returned, left) in sorted(counts.items())
    ]


def scalar(value: object) -> str:
    """A YAML double-quoted scalar: JSON's string form is a subset of YAML's
    once the characters YAML cannot hold raw are escaped."""
    text = json.dumps(LONE_SURROGATE.sub("\ufffd", str(value)), ensure_ascii=False)
    return YAML_ESCAPE.sub(lambda match: f"\\u{ord(match[0]):04x}", text)


def to_yaml(records: Sequence[dict], *, compact: bool) -> str:
    lines: list[str] = []
    for record in records:
        if not compact:
            lines.append(f"- id: {scalar(common.make_key(record))}")
            lines.append(f"  title: {scalar(record.get('title', ''))}")
        else:
            lines.append(f"- title: {scalar(record.get('title', ''))}")
        if authors := record.get("author"):
            lines.append("  author:")
            for author in authors:
                lines.append(f"  - family: {scalar(author.get('family', ''))}")
                if not compact and author.get("given"):
                    lines.append(f"    given: {scalar(author['given'])}")
        if year := (record.get("issued") or {}).get("year"):
            lines.append("  issued:")
            lines.append(f"    year: {year if str(year).isdigit() else scalar(year)}")
        if venue := record.get("container-title"):
            lines.append(f"  container-title: {scalar(venue)}")
        if doi := record.get("DOI"):
            lines.append(f"  DOI: {scalar(doi)}")
        elif not compact and (url := record.get("URL")):
            lines.append(f"  URL: {scalar(url)}")
        if not compact:
            lines.append(f"  type: {scalar(record.get('type', 'article-journal'))}")
            lines.append(f"  source: {scalar(record.get('_source', ''))}")
        if abstract := record.get("abstract"):
            cut = ABSTRACT_COMPACT if compact else ABSTRACT_FULL
            lines.append(f"  abstract: {scalar(abstract[:cut])}")
    return "\n".join(lines) + "\n" if lines else ""


def run_search(args: argparse.Namespace) -> tuple[list[dict], dict[str, str]]:
    """The vendored federate over the main indexes, then DBLP on its own short
    query, de-duplicated together; returns the records and each index's query."""
    sources = [
        name for name in args.sources if not (name == "dblp" and args.dblp_query)
    ]
    records = search.federate(args.query, args.limit, sources)
    queries = dict.fromkeys(sources, args.query)
    if args.dblp_query:
        # DBLP's failures are noted as search.federate notes them, its browser
        # hint included: DBLP is the index that sends verification pages.
        extra: list[dict] = []
        try:
            extra = dblp.search(args.dblp_query, limit=args.limit)
        except common.SourceError as exc:
            note = f"note: source degraded — {exc}"
            if exc.kind == "challenge":
                note += ". " + search.BROWSER_HINT.format(source="dblp")
            print(note, file=sys.stderr)
        except Exception as exc:  # a broken source must never block the search
            # the type only: an error's own text can carry what a server sent
            print(
                f"note: source failed unexpectedly — dblp: {type(exc).__name__}",
                file=sys.stderr,
            )
        records = common.dedupe([*records, *extra])
        queries["dblp"] = args.dblp_query
    return records, queries


def run_snowball(args: argparse.Namespace) -> tuple[list[dict], dict[str, str]]:
    """The vendored expand and enrichment for one seed, the seed itself dropped.
    The enrichment replaces a bare DOI with Crossref's record, tagged crossref;
    the tag of the index that found the DOI is put back."""
    expanded = snowball.expand([args.doi], args.limit_per_seed, args.direction)
    found_by = {
        common.clean_doi(item.get("DOI")): item.get("_source")
        for item in expanded
        if item.get("DOI") and not item.get("title")
    }
    enriched = snowball.enrich_bare_dois(expanded)
    for record in enriched:
        if tag := found_by.get(common.clean_doi(record.get("DOI"))):
            record["_source"] = tag
    merged = common.dedupe(enriched)
    seed = common.clean_doi(args.doi)
    left = [record for record in merged if record.get("DOI") != seed]
    edges = {
        "backward": ("references",),
        "forward": ("citations", "recommendations"),
        "both": ("references", "citations", "recommendations"),
    }[args.direction]
    indexes = [
        name
        for name, module in snowball.GRAPH_SOURCES.items()
        if seed and any(hasattr(module, edge) for edge in edges)
    ]
    return left, dict.fromkeys(indexes, args.doi)


def pending_path(judged: Path) -> Path:
    return judged.with_name(f"{judged.name}.pending.json")


def lock_path(judged: Path) -> Path:
    return judged.with_name(f"{judged.name}.lock")


@contextlib.contextmanager
def judge_lock(judged: Path) -> Iterator[None]:
    # Keep the lock file's identity across atomic ledger replacements. Closing
    # the descriptor releases the OS lock, including after process exit.
    with lock_path(judged).open("a+b") as lock:
        try:
            if sys.platform == "win32":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno not in (errno.EACCES, errno.EAGAIN):
                raise
            raise BlockingIOError(
                f"judged file in use: {judged}; retry this command"
            ) from error
        yield


def record_key(item: dict) -> str:
    key = common.clean_doi(item.get("DOI")) or " ".join(item.get("title", "").split())
    if not key:
        raise ValueError("a candidate has neither a DOI nor a title")
    quoted = scalar(key)
    if key.startswith(("#", '"')) or "|" in key or quoted[1:-1] != key:
        return quoted.replace("|", r"\u007c")
    return key


def replace_text(path: Path, text: str) -> None:
    """Publish a complete managed state file in one filesystem operation."""
    replacement: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False
        ) as stream:
            replacement = Path(stream.name)
            stream.write(text)
        replacement.replace(path)
    finally:
        if replacement is not None:
            replacement.unlink(missing_ok=True)


def record_round(judged: Path, round_id: str, judgments_json: str) -> None:
    pending = pending_path(judged)
    state = json.loads(pending.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("round") != round_id:
        raise ValueError("round ID does not match the pending judgments")
    keys = state.get("keys")
    if not isinstance(keys, list) or any(not isinstance(key, str) for key in keys):
        raise ValueError(
            "the pending round does not contain a list of candidate identifiers"
        )
    judgments = json.loads(judgments_json)
    if not isinstance(judgments, list) or len(keys) != len(judgments):
        raise ValueError(f"provide exactly {len(keys)} judgments in candidate order")

    with judged.open(encoding="utf-8", newline="") as stream:
        original = stream.read()
    lines = original.removeprefix("\ufeff").splitlines()
    existing = {line.partition("|")[0].strip() for line in lines}
    additions: list[str] = []
    for key, judgment in zip(keys, judgments, strict=True):
        if (
            not isinstance(judgment, list)
            or len(judgment) != 2
            or judgment[0] not in ("kept", "rejected")
            or not isinstance(judgment[1], str)
            or not judgment[1].strip()
        ):
            raise ValueError(
                "each judgment must be [kept or rejected, one-line reason]"
            )
        if key not in existing:
            reason = scalar(" ".join(judgment[1].split()))[1:-1]
            additions.append(f"{key} | {judgment[0]} | {reason}")
            existing.add(key)

    target = keep_target(lines)
    statuses = ledger_statuses(lines)
    added_statuses = ledger_statuses(additions)
    kept, rejected = statuses.count("kept"), statuses.count("rejected")
    new_kept = added_statuses.count("kept")
    target_summary = ""
    if target is not None:
        slots = max(0, target - kept)
        if new_kept > slots:
            raise ValueError(
                f"this round keeps {new_kept}; the target of {target} leaves {slots}: "
                f"keep at most {slots}"
            )
        target_summary = f"; target {target}, {slots - new_kept} left"
    kept += new_kept
    rejected += added_statuses.count("rejected")

    if additions:
        # Replace the ledger in one step, so a failed write leaves all judgments
        # pending and a retry of an already written round cannot add rows twice.
        separator = "\n" if original and not original.endswith("\n") else ""
        replace_text(judged, original + separator + "\n".join(additions) + "\n")
    pending.unlink()
    print(
        f"recorded {len(additions)} judgments; judged file: "
        f"{kept + rejected} records ({kept} kept, {rejected} rejected){target_summary}",
        file=sys.stderr,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    searcher = commands.add_parser("search")
    searcher.add_argument("query")
    searcher.add_argument("--limit", type=int, default=10)
    searcher.add_argument("--sources", default=",".join(DEFAULT_SOURCES))
    searcher.add_argument(
        "--dblp-query",
        help="two or three terms for DBLP, which matches each as a prefix",
    )
    snowballer = commands.add_parser("snowball")
    snowballer.add_argument("doi")
    snowballer.add_argument(
        "--direction", choices=["both", "backward", "forward"], default="both"
    )
    snowballer.add_argument(
        "--limit-per-seed", type=int, default=snowball.DEFAULT_PER_SEED
    )
    recorder = commands.add_parser("record-round")
    recorder.add_argument(
        "--exclude", type=Path, help=f"the judged file (default {DEFAULT_JUDGED})"
    )
    recorder.add_argument("--round", required=True, help="the printed pending-round ID")
    recorder.add_argument(
        "judgments", help="a JSON array of [verdict, reason] pairs in candidate order"
    )
    for sub in (searcher, snowballer):
        sub.add_argument(
            "--judge", action="store_true", help="record this round before the next one"
        )
        exclusion = sub.add_mutually_exclusive_group()
        exclusion.add_argument(
            "--exclude",
            type=Path,
            help=(
                f"the judged file (default {DEFAULT_JUDGED} when it exists); "
                "a record whose DOI or title it holds is dropped, except the normalized title "
                "a search asks for (reported on stderr as kept despite the exclude)"
            ),
        )
        exclusion.add_argument(
            "--no-exclude", action="store_true", help="disable judged-file filtering"
        )
        form = sub.add_mutually_exclusive_group()
        form.add_argument(
            "--compact",
            action="store_true",
            help="the default: surnames only, the abstract cut to 300 characters",
        )
        form.add_argument(
            "--full",
            action="store_true",
            help="every vendored field; the default is compact",
        )
        sub.add_argument(
            "--out", type=Path, help="write the records here instead of stdout"
        )
    return parser


def judged_file(args: argparse.Namespace) -> Path | None:
    explicit: Path | None = args.exclude
    if explicit is not None:
        return explicit
    if getattr(args, "no_exclude", False):
        return None
    try:
        mode = DEFAULT_JUDGED.stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return None
    return DEFAULT_JUDGED if stat.S_ISREG(mode) else None


def main(argv: Sequence[str] | None = None) -> int:
    # The script runs standalone on whatever python3 the user has.
    if sys.version_info < (3, 11):  # noqa: UP036
        print("litsearch.py needs Python 3.11 or later", file=sys.stderr)
        return 2
    common.utf8_output()
    parser = build_parser()
    args = parser.parse_args(argv)
    selected: Path | None = args.exclude
    try:
        selected = judged_file(args)
        exclude = selected.resolve(strict=True) if selected is not None else None
    except (OSError, RuntimeError, ValueError) as error:
        print(f"{selected or DEFAULT_JUDGED}: cannot read: {error}", file=sys.stderr)
        return 2
    if args.command == "record-round":
        if exclude is None:
            print(
                f"cannot record round: create {DEFAULT_JUDGED} or pass --exclude FILE",
                file=sys.stderr,
            )
            return 2
        try:
            with judge_lock(exclude):
                record_round(exclude, args.round, args.judgments)
        except (OSError, ValueError) as error:
            print(f"cannot record round: {error}", file=sys.stderr)
            return 2
        return 0
    args.exclude = exclude
    if args.command == "search":
        args.sources = [s.strip() for s in args.sources.split(",") if s.strip()]
        if unknown := [s for s in args.sources if s not in search.SEARCH_SOURCES]:
            parser.error(
                f"unknown source(s): {', '.join(unknown)}; valid: {', '.join(search.SEARCH_SOURCES)}"
            )
    print(f"exclude: {selected if selected is not None else 'none'}", file=sys.stderr)
    pending = pending_path(exclude) if exclude is not None else None
    if args.judge:
        if exclude is None:
            print(
                f"--judge requires the judged file: create {DEFAULT_JUDGED} or pass --exclude FILE",
                file=sys.stderr,
            )
            return 2
        if args.out is not None and args.out.resolve() in (
            exclude,
            pending,
            lock_path(exclude),
        ):
            parser.error("--out must differ from the judged file and its state files")
        try:
            with judge_lock(exclude):
                return search_round(args, pending)
        except OSError as error:
            print(f"cannot run managed round: {error}", file=sys.stderr)
            return 2
    return search_round(args, pending)


def search_round(args: argparse.Namespace, pending: Path | None) -> int:
    if pending is not None and pending.exists():
        print(
            "pending judgments: use record-round before searching again",
            file=sys.stderr,
        )
        return 2
    dois: set[str] = set()
    titles: set[str] = set()
    if args.exclude is not None:
        try:
            lines = args.exclude.read_text(encoding="utf-8-sig").splitlines()
            target = keep_target(lines) if args.judge else None
            if (
                target is not None
                and (count := ledger_statuses(lines).count("kept")) >= target
            ):
                print(
                    f"target reached: {count} kept of {target}; start no new round",
                    file=sys.stderr,
                )
                return 3
            dois, titles = read_exclude(lines)
        except (OSError, ValueError) as error:
            print(f"{args.exclude}: cannot read: {error}", file=sys.stderr)
            return 2
    tee = Tee(sys.stderr)
    with contextlib.redirect_stderr(tee):
        records, queries = (
            run_search(args) if args.command == "search" else run_snowball(args)
        )
    searched = title_key(args.query) if args.command == "search" else ""
    kept, despite = apply_exclude(records, dois, titles, searched)
    default_query = args.query if args.command == "search" else args.doi
    for line in source_lines(queries, records, kept, default_query):
        print(line, file=sys.stderr)
    if args.command == "search" and DEGRADED_429 in tee.copy.getvalue():
        print(SKIP_429, file=sys.stderr)
    for record in despite:
        title = " ".join(str(record.get("title", "")).split())
        print(KEPT_SEARCHED.format(title=scalar(title)), file=sys.stderr)
    print(f"candidates: {len(records)} (after exclude: {len(kept)})", file=sys.stderr)
    if not kept:
        print("no candidates left this round", file=sys.stderr)
        return 1
    text = to_yaml(kept, compact=not args.full)
    round_id = None
    if args.judge and pending is not None:
        try:
            keys = [record_key(item) for item in kept]
            round_id = secrets.token_hex(8)
            replace_text(pending, json.dumps({"round": round_id, "keys": keys}))
        except (OSError, ValueError) as error:
            print(f"cannot save pending judgments: {error}", file=sys.stderr)
            return 2
    try:
        if args.out is None:
            print(text, end="", flush=round_id is not None)
        else:
            args.out.write_text(text, encoding="utf-8")
    except OSError as error:
        if round_id is not None and pending is not None:
            # The managed caller holds the ledger lock and published this round.
            pending.unlink(missing_ok=True)
        elif args.out is None:
            raise
        print(f"{args.out or 'stdout'}: cannot write: {error}", file=sys.stderr)
        return 2
    if args.out is not None:
        print(f"wrote {len(kept)} records to {args.out}", file=sys.stderr)
    if round_id is not None:
        print(f"pending round: {round_id}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
