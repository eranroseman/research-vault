#!/usr/bin/env python3
"""Check the shapes of the experiment-proposal plugin's files.

Usage:
    check_proposal.py [--json] locate [<named brief token>] [--new]
    check_proposal.py locate --shell [<named brief token>] [--new]
    check_proposal.py [--json] frontier proposal/design-brief.md
    check_proposal.py [--json] brief proposal/design-brief.md
    check_proposal.py [--json] brief proposal/design-brief.md --current
    check_proposal.py [--json] review proposal/review.md [--draft proposal/draft.md]
    check_proposal.py [--json] review-options proposal/review.md
    check_proposal.py [--json] draft proposal/draft.md [--sections "A, B, ..."]
        [--words 3000-6000|off] [--abstract-words 150|off] [--references LOW-HIGH]
        [--review-section "<heading>"] [--supervisor "<name>"] [--emit-checker]
        [--from-review proposal/review.md [--no-supervisor] [--no-references]]
    check_proposal.py [--json] draft proposal/draft.md --numbers
        [--scope all|body|appendices|"<Section>, <Section>"]
    check_proposal.py [--json] draft proposal/draft.md --word-count
    check_proposal.py [--json] draft proposal/draft.md --placeholders
        [--placeholder-list "<heading>"]
    check_proposal.py [--json] handoff {idea,defend} [proposal/draft.md] [--host {claude,codex}]
        [--style "<citation style>"]

Exit 0: clean. Exit 1: defects, one per line as `<file>:<line>: <message>`
(a JSON list with --json). Exit 2: a file could not be read, the arguments
were malformed, a draft is a complete HTML document (Markdown is required),
no brief exists at the path locate was given, or the interpreter is older than
3.11. Exit 3: several design briefs and none named.

locate prints the paths of one study's files, relative to the working
directory, as `<key>: <path>`: brief, review, ethics-review, notes and draft.
They share the folder of the study's design-brief.md, except a draft that the
brief's `Draft:` line puts elsewhere. With no path it takes the only file of
that name in the project whose header has the `Checklist:` line, committed or
not; git-ignored files are not searched, and stderr names each file of that name
it skips for want of the line. The project is the git repository or,
outside one, the working directory, without its dot-directories and
node_modules. With no such file it gives proposal/, the working directory's when
that folder exists and otherwise the project's, and with several it lists them.
The `Draft:` line is relative to the top of the project; when no file is there,
it is tried from each folder between the brief's own and the top, nearest first.
The brief line ends ` (new)` when the file does not exist; for a path
given, that takes --new. With --json it gives the mapping, or {"several": [...]}.
Use --shell instead for one POSIX shell token per path, including judged
(the notes folder's lit-search-judged.txt). Copy each token without extra
quotes, omitting the (new) marker. Paths starting with - get a ./ prefix.
LF, CR and NUL are input errors in this one-line format.

The frontier report lists open questions, their gaps and unchanged items.

brief --current prints each item's current decision, in checklist order, with
where it was set: the entry, or the last amendment in the file that names the
item, then the earlier ones. An entry or amendment it cannot place in full is
listed with its line. The value of an amendment's Data line is printed beside
it, and an entry's Status unless it is settled. The report reads a brief under
any checklist version and skips the brief check. It exits 0 for a recognizable
brief or one with reportable entries or amendments. If both lists are empty,
the text report prints "No current decisions." With --json it gives
{"current": [...], "unplaced": [...]}. An empty file or unrelated input exits 2
with a "not a design brief" diagnostic on stderr and empty stdout.

The draft reports judge nothing, skip the mechanics and exit 0. Explicitly
supplied mechanics options are named in a warning on stderr, leaving report
output (including JSON) independent of those options. The number report groups
repeated numbers and every stated count and duration. The placeholder report
lists open tokens and can compare them with the draft's own list. With --json,
--numbers gives {"numbers": [...], "coverage": {...}}, --word-count gives
{"word_count": N}, and --placeholders gives {"placeholders": [...],
"unlisted": [...], "unused": [...]}.

--scope limits the number report to the body as the word count reads it, the
appendices or the named sections (default all: the whole draft except
References and any appendix nested under it, which `appendices` or its name
reads); a scope that matches no section is an argument error. A scope with a
comma is tried as one whole heading before it is read as a list. The first line of a non-empty number report names
the sections covered, each with its number of listed occurrences, and those
left out.

A brief's `Material:` header lines list the files design read, or say none.
From checklist 0.5.0 on they are required, and each file an entry or a partial
answer is extracted from must be on the list. Names are compared, nothing else:
that does not prove a file was read or that a quote is accurate.

A frozen brief and a review are held to the checklist items that their
`Checklist:` version had, and may hold later ones. An open brief answers for
every item, so one under another version than this checker's is a defect. A
review checked with --draft is a current pass, so another version is a defect
there too.

A review with --draft verifies current-pass evidence against the supplied draft,
retaining the shape-only check for earlier reviews when no draft is supplied.

handoff prints the hand-off to research-wayfinder's interview stage, judges
nothing and exits 0 ({"handoff": [...]} with --json). It reads local files
only, never the network, and writes none: every plugin install that ships
research-wayfinder (~/.claude/plugins/installed_plugins.json, any key, such as
oss@open-science-skills or a marketplace's one-skill subset of oss, in key sort
order; a user install or one for this directory; its skills/ or its root), then ~/.claude/skills and
./.claude/skills for the single skill; $CLAUDE_CONFIG_DIR, when set,
stands for ~/.claude. Under Codex it reads enabled plugins from user settings and trusted project layers,
the active cached version as Codex orders it and the user and project .agents/skills directories.
The first install whose SKILL.md
argument-hint offers `interview: ... <stage>` gets the command, namespaced by the
plugin's name for a plugin; an install without the stage gets the update first
(the first one in search order); none, both install forms first.
The defend hand-off ends with one line for the citation-check skill when the
same search finds it: its command, the draft's path and the citation style
--style names (default: ACM reference format, numbered [n] citations). When
it finds none, nothing is printed about it.

Without values the default template applies: Abstract, Introduction, Related
Work, Method, References and Appendix, 3000 to 6000 body words and an abstract
of 150 words or fewer; stderr names each default applied. --words off turns the
length check off and still prints the count. The abstract limit is a default
only when the section list names Abstract; --abstract-words off drops it. HTML
comments and a paragraph of keywords are no abstract words. The word count leaves out
references, appendices and captions. A draft whose first 15 lines mark it as
generated is named on stderr.

--references, which has no default, bounds the citations in the section
--review-section names (default "Related Work"): a [n] list by the numbers
cited there, any other list by each entry's first surname and year; the list's
total, and its rate beside the typical one, are stderr lines. A Pandoc citeproc
list is read one entry per csl-entry block.
Text outside those blocks, or inside another HTML block, is not counted, and a
stderr line says so; outside those blocks, only when that text has a year or a
[n] marker.

--supervisor names the person the consent form must say supervises the study;
without it the checker looks for no supervision sentence.

review-options reads a review's optional Checker: draft <options> header as
data and reports its effective values or no carried line. With --json it gives
{"options": {...}} or {"options": null}. For draft mechanics, --from-review
applies them before explicit changes. --no-supervisor and --no-references
clear carried values. --emit-checker writes the applied line to stderr.
These four flags cannot be combined with draft reports.

The review header can also carry a Sources: line naming the files
a built draft is made from, which is not checked; an optional ## Judged section
follows Items; not confirmed is a result of the attested items only
and counts under Fail.

Each defect line ends ` [<rule>; item <ID>]`, the rule a short slug and the
ID the checklist item that owns it (`none` for a shape rule); --json carries
them as the keys rule and item. Informational lines go to stderr and never
into --json.

This script is the single source of truth for the three shapes. The files
references/brief.md and references/review.md describe the same shapes in
prose for the skills that write them. The item set comes from the checklist
beside this script, so no item is duplicated here.
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import shlex
import stat
import subprocess
import sys
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date
from functools import cmp_to_key
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple, NoReturn, Protocol

if TYPE_CHECKING:
    from collections.abc import Container, Iterable, Sequence

CHECKLIST = Path(__file__).resolve().parents[1] / "references" / "checklist.md"
MANIFEST = Path(__file__).resolve().parents[1] / ".claude-plugin" / "plugin.json"

CHECKLIST_STEP = re.compile(r"^## Step (\d+):")
# A version anywhere but in its field is no item line: read as text, it would
# hold every earlier file to the item.
ITEM = re.compile(
    r"^- \*\*(\d{1,2}\.\d{1,2})\*\* "
    r"\((draft-checked|attested|defend-stage); (design-tree|review-only); "
    r"depends on (none|\d{1,2}\.\d{1,2}(?:, *\d{1,2}\.\d{1,2})*)"
    r"(?:; since (\d+)\.(\d+)\.(\d+))?\) (?!\W*since\b)(.+)$"
)
# the first plugin version whose brief shape this checker checks; bump when the shape changes
SHAPE_VERSION = (0, 2)
# the first version whose checker holds the Looked up line; a brief frozen earlier keeps its lines
LOOKED_UP_VERSION = (0, 3)
# The first version that checks accepted recommendations in frozen briefs.
ACCEPTED_VERSION = (0, 4)
# The first version that checks a `pilot settles` entry's Source in frozen briefs.
PILOT_SOURCE_VERSION = (0, 4, 2)
# The first version whose amendments must say what data had been seen.
DATA_LINE_VERSION = (0, 5)
# The first version whose header lists the material read.
MATERIAL_VERSION = (0, 5)
CONFOUND_REFERENCE_VERSION = (0, 6)
LOOKED_UP = re.compile(
    r"^- \S.*?: \S.* \((?!recalled,)\S.*, (\d{4}-\d{2}-\d{2})\)$", re.IGNORECASE
)
RECALLED = re.compile(r"^- \S.*?: \S.* \(recalled, unverified\)$")
STATUSES = ("settled", "pilot settles", "provisional")
ENTRY_LINES = ("Decision", "Rationale", "Would change if", "Status", "Source")
AMENDMENT_LINES = ("New decision", "Reason", "Replaces")
DATA_LABEL = re.compile(r"- data\s*:", re.IGNORECASE)
# What data had been seen when an amendment was made, in order: the latest applies.
DATA_VALUES = (
    "none collected",
    "pilot data seen",
    "study data collected, not seen",
    "study data seen",
)
DECISION_MAX = 400
BRIEF_SECTIONS = ("Decisions", "Looked up", "Open items")
BRIEF_NAME = "design-brief.md"
DEFAULT_FOLDER = "proposal"
HEADER_DRAFT = re.compile(r"^Draft: \S")
HEADER_STATUS = re.compile(r"^Status: (open|frozen (\d{4}-\d{2}-\d{2}))$")
HEADER_VERSION = re.compile(r"^Checklist: experiment-proposal \d+\.\d+\.\d+$")
MATERIAL = re.compile(r"^Material: (.+)$")
NO_MATERIAL = "none"
# A quoted passage in a Source. A `"` after a digit is an inch mark unless the
# location, the next part or the end follows it, or the next `"` opens a passage.
PASSAGE = re.compile(
    r"""(?<![^\s(])(?:"(?:[^"]|(?<=\d)"(?!\s*(?:[(;,]|$)|[^"]*[\s(]"))*"|“[^”]*”)"""
)
# A location, or a note on who supplied what.
NOTE = re.compile(r"\((?:[^()]|\([^()]*\))*\)")
# Where a Source, its passages and notes blanked, names a file: `extracted from `
# opening a part, or before a name with an extension anywhere, and `<name>.<ext>, "`
# alone opening a later part (the short form).
FILE_EXTENSION = r"(?:\.[a-z]\w*)+"
LOCATION_BOUNDARY = r"\s+\((?![^)]*\)\.[a-z]\w*)|:\s|\.\s*$"
FILE_NAMED = re.compile(
    rf"""(?:^|;|["”)](?:[.,]|\s+and\b))\s*(?:and\s+)?extracted\ from[ ]
    |\bextracted\ from\ (?=[^;"“]*\.[a-z]\w*,\ ["“]
      |[^;,"“]*{FILE_EXTENSION}(?:[,;]|\s+and\b|\s*$)
      |(?:(?!\bextracted\ from\ )[^"“])*{FILE_EXTENSION}(?:{LOCATION_BOUNDARY}))
    |(?:;|["”)](?:,|[.,]?\s+and\b))\s*(?:(?:and|also|from)\s+){{0,3}}
     (?![^;"“”]*\bextracted\ from\ |user,\ |hci-researcher[ ,]|design,\ |agent\ run,\ )
     (?=[^\s;"“”][^;"“”]*\.[a-z]\w*,\ ["“])""",
    re.IGNORECASE | re.VERBOSE,
)
# Candidate name ends, including the start of off-form locations and a final
# full stop. A shorter listed path cannot match inside a chain of extensions,
# or before a literal `and` in a filename. An explicit next source can follow
# a conjunction without a location.
AND_EXTRACTION = r"\s+and\s+(?=(?:also\s+)?extracted from )"
FILE_BOUNDARY = re.compile(
    rf"[,;]|{AND_EXTRACTION}|{LOCATION_BOUNDARY}|$", re.IGNORECASE
)
FILE_LOCATION = re.compile(
    rf"{FILE_EXTENSION}(?=,|{LOCATION_BOUNDARY}|{AND_EXTRACTION})", re.IGNORECASE
)
QUOTED_FILE = re.compile(rf'^[^"“]*{FILE_EXTENSION}(?=, ["“])', re.IGNORECASE)
NEXT_EXTRACTION = re.compile(r"\bextracted from ", re.IGNORECASE)
NEXT_AFTER_ORIGIN = re.compile(r"(?:[.,]\s*|\s+and\s+)extracted from ", re.IGNORECASE)
# The words given to the run, in the arguments or a message.
NOT_A_FILE = re.compile(
    r"(?:\S.* )?arguments"
    r'|the (?:\S+ )?(?:arguments|conversation|message)(?=\s*(?:[(:,"“]|$|before\b))(?!.*\.[a-z]\w*$).*',
    re.IGNORECASE,
)
ENTRY = re.compile(r"^### (\d{1,2}\.\d{1,2}) (.+)$")
ITEM_ID = r"\d{1,2}\.\d{1,2}"
CONFOUND_REFERENCE = re.compile(
    rf"\b(?:(not|never|\w+n['\u2019]t)\s+(?:yet\s+)?)?covered\s+by\s+item\s+({ITEM_ID})\b(?!\.\d)",
    re.IGNORECASE,
)
# In the older list form an ID counts only when it stands alone between commas:
# `item 7.1, 8.3, <title>` names two items, `item 7.1, 8.3 GHz band` one.
AMENDMENT = re.compile(
    rf"^(\d{{4}}-\d{{2}}-\d{{2}}), item ({ITEM_ID}(?:, {ITEM_ID}(?=, .))*), (.+)$"
)
# A title that goes on with the item list, to a comma, a colon or its end:
# `8.3 and 8.5, <title>`, but not `1.5 and 2.0 m distances`.
LIST_GOES_ON = re.compile(
    rf"(?:and )?{ITEM_ID}(?:(?:, and |, | and | & ){ITEM_ID})*(?:[,:;]|$)"
)
# A title that may go on with it: the report lists `1.5 and 2.0 m distances` too.
LIST_MAY_GO_ON = re.compile(rf"(?:and )?{ITEM_ID}(?:[,:;]|$| (?:and|&) {ITEM_ID})")
# A title that does go on is refused here, or its items would be lost.
AMENDMENT_SEVERAL = re.compile(
    rf"^(\d{{4}}-\d{{2}}-\d{{2}}), items ({ITEM_ID}(?:, {ITEM_ID})* and {ITEM_ID}), "
    rf"(?!{LIST_GOES_ON.pattern})(.+)$"
)
# How an entry's or an amendment's heading opens.
BLOCK_HEADING = re.compile(rf"(?:\d{{4}}-\d{{2}}-\d{{2}}|{ITEM_ID})\b")
OPEN_LINE = re.compile(r"^\d+\. (.+)$")
OPEN_PARTIAL = re.compile(
    r'^Item (\d{1,2}\.\d{1,2}) partial: confirmed (".+") '
    r"\(((?:[^()]|\([^()]*\))+)\); needs: (\S.*)$"
)
USER_ROUND = re.compile(r"\buser, round [1-9]\d*\b")
# A file name may hold parentheses; the location after its comma may not.
PARTIAL_SOURCE = re.compile(
    r"user, round [1-9]\d*"
    r"|extracted from (?=\S)(?:[^()]|\([^()]*\))+, \S[^()]*"
)
OPEN_REF = re.compile(r"\bItems? (\d{1,2}\.\d{1,2})\b")
COMMAND = "/experiment-proposal:"
REVIEW_HEADER = ("Brief:", "Draft:", "Date:", "Checklist:")
CHECKER_LINE = "Checker:"
JUDGED = "Judged"
ATTESTED_RESULT = "not confirmed"
REVIEW_SECTIONS = (
    "Items",
    "Cross-section consistency",
    "Brief against draft",
    "Substance tests",
    "Summary",
    "Waivers",
    "Hand-off",
)
SUBSTANCE = ("13.6", "13.7", "13.8", "13.9", "13.10", "13.11")
RESULTS = (
    "pass narrowly",
    "pass",
    "fail (waived)",
    "fail",
    "not confirmed",
    "not checked",
)
PASSES = ("pass", "pass narrowly")
FAILING = ("fail", "fail (waived)", "not confirmed")
DRAFT_CHECKER_PAUSED = re.compile(r"\bDraft checker not run: \S")
ABSENCE = re.compile(
    # "missing data" is a subject, item 11.15's, and no claim of absence
    r"\b(?:not found|never|no mention|absent|missing(?![ -]data\b))\b",
    re.IGNORECASE,
)
SEARCHED = re.compile(r"\(searched [^()]+\)")
DRAFT_CHECKER_STATUS = re.compile(r"\bDraft checker exit status: [01](?:\.|$)")
PENDING_ITEMS = re.compile(r"\bPending items in steps 1-12: (\d+)(?:\.|$)")
ROW = re.compile(
    r"^- \*\*(\d{1,2}\.\d{1,2})\*\* ("
    + "|".join(re.escape(r) for r in RESULTS)
    + r")(?: \((?i:fix (-?\d+) applied)\))?(?::\s*(.*))?$"
)
FIX = re.compile(r"\bfix (-?\d+)\b", re.IGNORECASE)
APPLIED = re.compile(r"\(fix (-?\d+) applied\)", re.IGNORECASE)
QUOTE = re.compile(r'(?<!\w)"((?:[^"]|(?<=\d)")+?)"\s*(?P<location>\([^)]+\))')
FINDING = re.compile(r"^- (pass|fail)(?: \(fix -?\d+ applied\))?:\s*\S", re.IGNORECASE)
CONFIRMED = re.compile(r"confirmed by the user, (\d{4}-\d{2}-\d{2})\b")
SUMMARY = re.compile(
    r"^Items checked: (\d+)\. Pass: (\d+)\. Fail: (\d+)\. Not checked \(defend-stage\): (\d+)\. "
    r"Consistency and brief findings: (\d+)\. Fixes proposed: (\d+)\. Waivers: (\d+)\.$"
)
SUMMARY_LABELS = (
    "Items checked",
    "Pass",
    "Fail",
    "Not checked (defend-stage)",
    "Consistency and brief findings",
    "Fixes proposed",
    "Waivers",
)
# research-grill retired into research-wayfinder's interview mode at oss 2.47.0 (72a3eb16)
WAYFINDER = "research-wayfinder"
DEFENDS = (
    f"/oss:{WAYFINDER} interview defend",  # the oss plugin
    f"/{WAYFINDER} interview defend",  # the single skill, oss's install.sh --skill
)
# any plugin that ships research-wayfinder namespaces it by its own name
DEFEND = re.compile(rf"[/$](?:[\w.-]+:)?{WAYFINDER} interview defend")
STAGES = ("idea", "defend")
CITATION_CHECK = "citation-check"
# the default template's; citation-check assumes APA 7 unless told otherwise (#418)
DEFAULT_STYLE = "ACM reference format, numbered [n] citations"
PLUGIN_KEY = "oss@open-science-skills"
INSTALL = (
    "claude plugin marketplace add scdenney/open-science-skills",
    f"claude plugin install {PLUGIN_KEY}",
)
CODEX_INSTALL = (
    "codex plugin marketplace add scdenney/open-science-skills",
    f"codex plugin add {PLUGIN_KEY}",
)
UPDATE = "claude plugin update"  # followed by the installed plugin's key
SINGLE_INSTALL = f"bash plugin/scripts/install.sh --skill {WAYFINDER} --target "
# a clone not pulled since 2.47.0 would install the map-only skill again
CLONE = (
    "from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first)"
)
HEADING = re.compile(r"^(#{1,6}) (.+)$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
THEMATIC_BREAK = re.compile(
    r"^ {0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$"
)
BULLET = re.compile(r"^ {0,3}[-*+][ \t]+")
LIST_ITEM = re.compile(r"^(?:[-*+] |\d+[.)] |\[\d+\] )")
NUMBERED_ENTRY = re.compile(r"^\[(\d+)\] ")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
ENTITY = r"&#?\w+;"
# what follows a tag's name, over any number of lines
TAG_TAIL = r"""(?=[\s/>])(?:"[^"]*"|'[^']*'|[^<>"'])*>"""
HTML_TAG = re.compile(rf"(?<!\\)</?[a-z][\w-]*{TAG_TAIL}", re.IGNORECASE)
# lines with no text, only tags that wrap or part the entries, or a spacer's `&nbsp;`
WRAPPER_LINE = re.compile(
    rf"^(?:</?(?:div|section|p|ul|ol|li|br){TAG_TAIL}|{ENTITY}|[^\S\n])+$",
    re.IGNORECASE | re.MULTILINE,
)
# a line that begins with a block-level tag, whatever follows it
BLOCK_LINE = re.compile(
    r"^[ \t]*</?(?:div|section|p|ul|ol|li|dl|dt|dd|table|thead|tbody|tfoot|tr|th|td)"
    + TAG_TAIL,
    re.IGNORECASE | re.MULTILINE,
)
# a table or definition list with its cells, blank lines between them or not
TABLE = re.compile(
    rf"<(table|dl){TAG_TAIL}.*?(?:</\1\s*>|\Z)", re.IGNORECASE | re.DOTALL
)
FENCED_CODE = re.compile(
    r"^ {0,3}(`{3,}|~{3,}).*?^ {0,3}\1[`~]*[ \t]*$", re.DOTALL | re.MULTILINE
)
# the edges of a div: an HTML tag, or a line that opens or closes a Pandoc fenced div
DIV_EDGE = re.compile(
    rf"(?P<close></div\s*>|^[ \t]*:{{3,}}[ \t]*$)|<div{TAG_TAIL}|^[ \t]*:{{3,}}.*$",
    re.IGNORECASE | re.MULTILINE,
)
CLASS_ATTRIBUTE = re.compile(
    r"""[\s{]class\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>}]+))""", re.IGNORECASE
)
# a citeproc entry's label: an HTML span, or a Pandoc bracketed span
CSL_LABEL = re.compile(
    r"""<span\s[^>]*\bcsl-left-margin\b[^>]*>(.*?)</span>"""
    r"""|\A\s*\[(.*?)\]\{[^{}]*\.csl-left-margin\b[^{}]*\}""",
    re.DOTALL,
)
LABEL_NUMBER = re.compile(r"\W*(\d+)\W*")
LEADING_NUMBER = re.compile(r"\A\[(\d+)\](?!\()\s*")
BRACKETED_SPAN = re.compile(r"\[([^\[\]]*)\]\{[^{}]*\}")
CSL_SPAN = re.compile(r"\[(.*?)\]\{\.csl-[^{}]*\}", re.DOTALL)
ESCAPE = re.compile(r"\\([^\w\s])")
# Pandoc writes an en dash as `--` in Markdown without the smart extension
CITATION = re.compile(r"\[(\d+(?:\s*(?:--|[,\u2013-])\s*\d+)*)\]")
RANGE = re.compile(r"^(\d+)\s*(?:--|[\u2013-])\s*(\d+)$")
RANGE_MAX = 200  # `[1-999]` is a typo, not nine hundred entries
YEAR = re.compile(r"\b(?:19|20)\d{2}[a-rt-z]?\b")
# median of 84 method papers, docs/research/ACM_structure_templates.md; not a CHI rule
TYPICAL_REFERENCE_RATE = 8.4
SUPERVISION = re.compile(r"under\s+the\s+supervision\s+of\s+", re.IGNORECASE)
SENTENCE_END = re.compile(
    r"(?:(?<!\bDr)(?<!\bProf)(?<!\bMr)(?<!\bMrs)(?<!\bMs)(?<!\b[A-Z])\.|[!?])"
    r"(?=[\"'\u201d\u2019)]*(?:\s|$))"
)
NUMBERING = re.compile(r"^\d+(?:\.\d+)*\.?\s*")
PLACEHOLDER = re.compile(r"\[[A-Z][A-Z0-9 _-]*\](?![(\[])|\bTODO\b|\bTBD\b")
IMAGE = re.compile(
    r" {0,3}!\[(?:[^\[\]]|\[[^\[\]]*\])*\]"
    r"\([^()]*(?:\([^()]*\)[^()]*)*\)(?:\{[^{}]*\})?"
)
# a label and its stop, so prose such as `Figure 1 shows` opens no caption
CAPTION = re.compile(
    r" {0,3}(?:[*_]{0,3}(?:figure|fig\.?|table) [a-z]?\d+(?:\.\d+)*[a-z]?[*_]{0,3}[.:](?=[\s*_]|$)|table:)",
    re.IGNORECASE,
)
HEADING_ATTRIBUTE = re.compile(r"\s*\{[^{}]*\}\s*$")
KEYWORDS = re.compile(r" {0,3}[*_]{0,3}key ?words[*_]{0,3}\s*:", re.IGNORECASE)
GENERATED_WITHIN = 15  # the lines a generator's mark is looked for in
GENERATED_KEY = re.compile(r"(?:generated|generator)\s*:(?P<value>.*)")
NOT_GENERATED = ("", "false", "no", "null", "~")
GENERATED_NOTE = re.compile(r"(?i)do not edit|auto-?generated|generated (by|from)")
TASK_BOX = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\[[ xX]\]")
# Both delimiters must be complete backtick runs of the same length.
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`)[^\n]*?(?<!`)\1(?!`)")
HEADING_NUMBER = re.compile(r"^#{1,6} ((?:\d+|[A-Z])(?:\.\d+)*[.)]?)(?=\s|$)")
MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?")
PERCENT = re.compile(r"\d[\d,]*(?:\.\d+)?\s?%")
INTEGER = re.compile(
    r"(?<![\w.,])\d{1,3}(?:,\d{3})+(?!\w|[.,]\d)|(?<![\w.,])\d+(?!\w|[.,]\d)"
)
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
LIST_MARKER = re.compile(r"^\s*\d+[.)]\s")
NUMBER_WORDS: dict[str, int] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
TIME_UNITS = r"(?:ms|millisecond|s|sec|second|min|minute|h|hr|hour|day|week|month)s?"
COUNT_NOUNS = (
    r"(?:participant|person|people|student|user|subject|trial|block|condition|"
    r"session|task|target|phrase|sentence|item|question|group|order|level|repetition)s?"
)
TENS_WORDS = "|".join(word for word, value in NUMBER_WORDS.items() if value >= 20)
ONES_WORDS = "|".join(word for word, value in NUMBER_WORDS.items() if value < 10)
SINGLE_NUMBER_WORDS = "|".join(NUMBER_WORDS)
QUANTITY = re.compile(
    rf"\bN\s*=\s*(?P<sample>{INTEGER.pattern})"
    rf"|(?P<count>{INTEGER.pattern}|"
    rf"\b(?:(?a:{TENS_WORDS})(?:-|\s+)(?a:{ONES_WORDS})|(?a:{SINGLE_NUMBER_WORDS}))\b)"
    rf"(?=\s+(?:[^\W\d_]+\s+)?(?:{TIME_UNITS}|{COUNT_NOUNS})\b)",
    re.IGNORECASE,
)
NUMBERS_YEAR = (1900, 2099)
WINDOW = 6  # words either side of a reported number


def _norm(text: str) -> str:
    """A heading as a key: numbering stripped, lower case, letters and digits."""
    return re.sub(r"[^a-z0-9 ]+", " ", NUMBERING.sub("", text.strip()).lower()).strip()


def _singular(text: str) -> str:
    """Each word of a normalised heading without a trailing `es`, else `s`,
    else `e` (never below one letter), so `questions` and `question` meet at
    `question` and `procedures` and `procedure` at `procedur`. Treat the
    irregular `hypothesis` as the same key as `hypotheses`."""
    return " ".join(
        "hypothes" if word == "hypothesis" else re.sub(r"(?<=.)(?:es|s|e)$", "", word)
        for word in text.split()
    )


def _matches(heading: str, name: str) -> bool:
    """`## 2. Literature Review` matches `Literature review`; `## Appendices` and
    `## Appendix B: consent form` both match `Appendix`, but only `## Appendix B...`
    matches `Appendix B`. A name with ` or ` (in any case) matches a heading that
    starts with either side; singular and plural words meet."""
    normal = _norm(heading)
    key = _singular(normal).split()
    for side in re.split(r"\s+or\s+", name, flags=re.IGNORECASE):
        target = _norm(side)
        if not target:
            continue
        if target == "appendix":
            if normal.partition(" ")[0] in ("appendix", "appendices"):
                return True
            continue
        prefix = _singular(target).split()
        if key[: len(prefix)] == prefix:
            return True
    return False


@dataclass(frozen=True)
class Item:
    kind: str
    scope: str
    depends: tuple[str, ...]
    text: str
    line: int
    # the plugin version that introduced the item; None before versions were recorded
    since: tuple[int, int, int] | None = None


@dataclass(frozen=True)
class Defect:
    path: str
    line: int
    message: str
    rule: str  # a short slug naming the rule the line breaks
    item: str | None  # the checklist item that owns the rule; None for a shape rule

    def render(self) -> str:
        owner = "none" if self.item is None else self.item
        return f"{self.path}:{self.line}: {self.message} [{self.rule}; item {owner}]"


class Adder(Protocol):
    def __call__(
        self, line: int, message: str, rule: str, item: str | None = None
    ) -> None: ...


def clean(line: str) -> str:
    """The line as its author wrote it: mdformat's escapes undone, trailing
    spaces dropped."""
    for escaped, plain in (("\\_", "_"), ("\\*", "*"), ("\\[", "["), ("\\]", "]")):
        line = line.replace(escaped, plain)
    return line.rstrip()


def item_key(item_id: str) -> tuple[int, int]:
    step, number = item_id.split(".")
    return int(step), int(number)


def read_checklist(path: Path = CHECKLIST) -> dict[str, Item]:
    """Every item line under a `## Step` heading, by the pinned grammar."""
    items: dict[str, Item] = {}
    step = None
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = clean(raw)
        if line.startswith("## "):
            heading = CHECKLIST_STEP.match(line)
            step = heading.group(1) if heading else None
            continue
        if step is None or not line:
            continue
        match = ITEM.match(line)
        if match is None:
            raise ValueError(f"{path}:{number}: not an item line: {line[:80]}")
        item_id, kind, scope, depends, major, minor, patch, text = match.groups()
        item_step = item_id.split(".", 1)[0]
        if item_step != step:
            raise ValueError(
                f"{path}:{number}: item {item_id} belongs to step {item_step}, not Step {step}"
            )
        if item_id in items:
            raise ValueError(f"{path}:{number}: duplicate item {item_id}")
        deps = () if depends == "none" else tuple(d.strip() for d in depends.split(","))
        since = None if major is None else (int(major), int(minor), int(patch))
        items[item_id] = Item(kind, scope, deps, text, number, since)
    return items


def items_at(items: dict[str, Item], version: str | None) -> dict[str, Item]:
    """The items a file under `version` is held to; all of them when it is None."""
    return {
        item_id: item
        for item_id, item in items.items()
        if version is None
        or item.since is None
        or not _older_than_shape(version, item.since)
    }


class ManifestError(ValueError):
    """The plugin's manifest gives no version."""


def running_version() -> str:
    """The version of the plugin this checker belongs to."""
    try:
        version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
        if not re.fullmatch(r"\d+\.\d+\.\d+", str(version)):
            raise ValueError(f"{version!r} is not X.Y.Z")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ManifestError(
            f"{MANIFEST}: the plugin's version is unreadable: {error!r}"
        ) from error
    return str(version)


def sections_of(lines: Sequence[str]) -> list[tuple[str, int, int]]:
    """(name, heading line number, last line number) for every `## ` heading."""
    heads = [
        (clean(line)[3:].strip(), number)
        for number, line in enumerate(lines, 1)
        if clean(line).startswith("## ")
    ]
    out = []
    for index, (name, start) in enumerate(heads):
        end = heads[index + 1][1] - 1 if index + 1 < len(heads) else len(lines)
        out.append((name, start, end))
    return out


def blocks_of(
    add: Adder, lines: Sequence[str], start: int, end: int
) -> list[tuple[int, str, list[tuple[int, str]]]]:
    """The `### ` blocks between two line numbers (1-based, inclusive):
    (heading line, heading text, the body as (line, text) pairs)."""
    blocks: list[tuple[int, str, list[tuple[int, str]]]] = []
    for number in range(start + 1, end + 1):
        line = clean(lines[number - 1])
        if line.startswith("### "):
            blocks.append((number, line[4:], []))
        elif blocks:
            blocks[-1][2].append((number, line))
        elif line:
            add(
                number,
                f"text before the first entry heading: {line[:60]}",
                "entry-preamble",
            )
    return blocks


def labelled_lines(
    add: Adder,
    body: Iterable[tuple[int, str]],
    labels: Sequence[str],
    where: str,
    rules: tuple[str, str],
    item: str | None,
) -> dict[str, tuple[int, str]]:
    """The dash lines of a block are exactly `- <label>:` for the labels, in
    order; blank lines are allowed; any other line is reported. `rules` is
    (the rule for an unexpected line, the rule for a label mismatch); `item` is
    the owning item or None; both go to `add`. Returns label -> (line number,
    value)."""
    body = list(body)
    dashes = [(n, line) for n, line in body if line.startswith("- ")]
    for n, line in body:
        if line.strip() and not line.startswith("- "):
            add(
                n,
                f"{where}: unexpected line (a block is its labelled lines only): {line[:60]}",
                rules[0],
                item,
            )
    expected = [f"- {label}:" for label in labels]
    found = [line.split(":", 1)[0] + ":" for _, line in dashes]
    if found != expected:
        at = dashes[0][0] if dashes else (body[0][0] if body else 0)
        add(
            at,
            f"{where}: lines must be exactly {', '.join(expected)} in that order; found {', '.join(found) or 'none'}",
            rules[1],
            item,
        )
    values: dict[str, tuple[int, str]] = {}
    for n, line in dashes:
        label, _, value = line[2:].partition(":")
        values[label] = (n, value.strip())
    return values


def header_of(
    lines: Sequence[str], sections: Sequence[tuple[str, int, int]]
) -> list[str]:
    first = sections[0][1] if sections else len(lines) + 1
    # A Checker line has its own quoting. Markdown unescaping loses literal backslashes.
    return [
        line if line.startswith(CHECKER_LINE) else clean(line)
        for line in lines[: first - 1]
    ]


def header_defects(add: Adder, header: Sequence[str]) -> re.Match[str] | None:
    """The three header lines. Returns the match of the Status line, or None."""
    if not any(HEADER_DRAFT.match(line) for line in header):
        add(1, "header: no `Draft: <path>` line", "header-draft")
    number, status = next(
        (
            (n, match)
            for n, line in enumerate(header, 1)
            if (match := HEADER_STATUS.match(line))
        ),
        (1, None),
    )
    if status is None:
        add(
            1,
            "header: no `Status: open` or `Status: frozen YYYY-MM-DD` line",
            "header-status",
        )
    elif (day := status.group(2)) is not None and not is_day(day):
        add(number, f"header: frozen date {day} is not a calendar day", "header-status")
    if not any(HEADER_VERSION.match(line) for line in header):
        add(
            1,
            "header: no `Checklist: experiment-proposal <version>` line",
            "header-version",
        )
    return status


def _checklist_version(header: Sequence[str]) -> str | None:
    """The `<major>.<minor>.<patch>` of the `Checklist:` line, or None."""
    return next(
        (line.rsplit(" ", 1)[1] for line in header if HEADER_VERSION.match(line)), None
    )


def _older_than_shape(version: str, shape: tuple[int, ...] = SHAPE_VERSION) -> bool:
    parts = tuple(int(part) for part in version.split("."))
    return parts[: len(shape)] < shape


def stale_version_defect(
    add: Adder,
    header: Sequence[str],
    version: str,
    subject: str = "the brief is open",
    adds: str = "settle the items it adds",
) -> None:
    """An open brief and a review's current pass answer for every item, so their
    version is the running one."""
    running = running_version()
    if version != running:
        number = next(
            n for n, line in enumerate(header, 1) if HEADER_VERSION.match(line)
        )
        advice = f": set the `Checklist:` line to {running} and {adds}"
        if _older_than_shape(running, tuple(map(int, version.split(".")))):
            advice = (
                ", which is older: update the plugin and keep the `Checklist:` line"
            )
        add(
            number,
            f"header: {subject} under checklist {version}; "
            f"this checker is {running}{advice}",
            "header-version-stale",
        )


def material_of(header: Sequence[str]) -> list[str]:
    """The values of the `Material:` lines, in order; `none` in any case is `none`."""
    values = [match[1].strip() for line in header if (match := MATERIAL.match(line))]
    return [NO_MATERIAL if v.lower() == NO_MATERIAL else v for v in values]


def material_defects(add: Adder, header: Sequence[str]) -> None:
    listed = material_of(header)
    if not listed:
        add(
            1,
            "header: no `Material:` line; write one per file read, or `Material: none`",
            "header-material",
        )
    elif NO_MATERIAL in listed and set(listed) != {NO_MATERIAL}:
        add(1, "header: `Material: none` stands beside a file", "header-material")


def _same_path(name: str) -> str:
    """A path as a key: `./a/b.md` and `a\\b.md` both give `a/b.md`."""
    return posixpath.normpath(name.strip().replace("\\", "/"))


def extracted_files(source: str, listed: Sequence[str]) -> list[str]:
    """The files a Source names (FILE_NAMED), as written. A name is the longest
    listed path ending at a supported boundary, so a listed name may hold
    punctuation; otherwise the text up to the location or quoted passage, else
    up to the next comma. The arguments and the conversation are not a file."""

    def blank(match: re.Match[str]) -> str:
        return match[0][0] + " " * (len(match[0]) - 2) + match[0][-1]

    masked = NOTE.sub(blank, PASSAGE.sub(blank, source))
    paths = {_same_path(path) for path in listed}
    files = []
    at = 0
    while mark := FILE_NAMED.search(masked, at):
        text = source[mark.end() :]
        prefixes = [text[: cut.start()] for cut in FILE_BOUNDARY.finditer(text)]
        name = next((p for p in reversed(prefixes) if _same_path(p) in paths), None)
        part = masked[mark.end() :].partition(";")[0]
        # A non-file origin may precede a file without supplying any extension.
        # Require a separator and the existing origin form before skipping it.
        if (
            (next_origin := NEXT_AFTER_ORIGIN.search(part))
            and len(name or "") <= next_origin.start()
            and not FILE_LOCATION.search(part, 0, next_origin.start())
            and NOT_A_FILE.fullmatch(text[: next_origin.start()].strip())
        ):
            at = mark.end() + next_origin.start()
            continue
        # A quoted non-file origin may also precede a short-form filename.
        # Only a passage directly attached to the origin and immediately
        # followed by a file mark (optionally after a note) qualifies.
        if (
            (passage := PASSAGE.search(source, mark.end()))
            and len(name or "") <= passage.end() - mark.end()
            and not FILE_LOCATION.search(masked, mark.end(), passage.start())
            and NOT_A_FILE.fullmatch(source[mark.end() : passage.start()].strip())
            and (following := FILE_NAMED.search(masked, passage.end() - 1))
            and re.fullmatch(
                r"\s*(?:\(\s*\))?", masked[passage.end() : following.start() + 1]
            )
        ):
            at = following.start()
            continue
        location = FILE_LOCATION.search(part)
        # Only split at a later extraction once a complete name has been seen.
        # A filename itself can contain the words `extracted from`.
        if location and (next_source := NEXT_EXTRACTION.search(part, location.end())):
            part = part[: next_source.start()]
        quoted = re.search(r', ["“]', part)
        # The canonical filename before the quote can itself contain punctuation
        # that resembles a location. Do not accept a shorter listed prefix.
        if (
            quoted
            and QUOTED_FILE.search(part, 0, quoted.end())
            and len(name or "") < quoted.start()
        ):
            name = text[: quoted.start()]
        if name is None:
            if location and (quoted is None or location.end() < quoted.start()):
                name = text[: location.end()]
            elif quoted:
                name = text[: quoted.start()]
            else:
                name = text[: len(part.partition(",")[0])]
        at = mark.end() + len(name)
        if not NOT_A_FILE.fullmatch(name.strip()):
            files.append(name.strip())
    return files


def source_defects(
    add: Adder,
    line: int,
    source: str,
    listed: Sequence[str] | None,
    where: str,
    item: str,
) -> None:
    """One defect per file `source` is extracted from that `listed` lacks; none
    when `listed` is None, on a brief that owes no list."""
    if listed is None:
        return
    seen = {_same_path(path) for path in listed if path != NO_MATERIAL}
    for name in extracted_files(source, listed):
        if (path := _same_path(name)) not in seen:
            seen.add(path)
            add(
                line,
                f"{where}: Source quotes {name}, which no `Material:` line lists",
                "source-material",
                item,
            )


def decisions_of(
    add: Adder,
    lines: Sequence[str],
    span: tuple[int, int],
    design_tree: set[str],
    check_accepted: bool,
    check_pilot_source: bool,
    listed: Sequence[str] | None,
) -> dict[str, str]:
    """The entries under `## Decisions`, checked. Returns item id -> Status value.
    `listed` is the material the header lists, None when it owes no list."""
    entries: dict[str, str] = {}
    start, end = span
    for number, heading, body in blocks_of(add, lines, start, end):
        match = ENTRY.match("### " + heading)
        if match is None:
            add(
                number,
                f"entry heading must be `### <ID> <title>`: {heading[:60]}",
                "entry-heading",
            )
            continue
        item_id = match.group(1)
        if item_id not in design_tree:
            add(
                number,
                f"entry {item_id} is not a design-tree item",
                "entry-not-design-tree",
                item_id,
            )
        if item_id in entries:
            add(number, f"entry {item_id} appears twice", "entry-duplicate", item_id)
        values = labelled_lines(
            add,
            body,
            ENTRY_LINES,
            f"entry {item_id}",
            ("entry-extra-line", "entry-lines"),
            item_id,
        )
        for label in ENTRY_LINES:
            if label in values and not values[label][1]:
                add(
                    values[label][0],
                    f"entry {item_id}: {label} is empty",
                    "entry-empty",
                    item_id,
                )
        status_line, status_value = values.get("Status", (number, ""))
        rationale_line, rationale = values.get("Rationale", (number, ""))
        if (
            check_accepted
            and status_value == "provisional"
            and rationale.startswith("accepted recommendation:")
        ):
            add(
                rationale_line,
                f"entry {item_id}: a provisional entry cannot read `accepted recommendation:`; an accepted recommendation settles the item",
                "rationale-accepted",
                item_id,
            )
        if status_value not in STATUSES:
            add(
                status_line,
                f"entry {item_id}: Status must be settled, pilot settles or provisional; found {status_value!r}",
                "entry-status",
                item_id,
            )
        source_line, source = values.get("Source", (number, ""))
        if (
            check_pilot_source
            and status_value == "pilot settles"
            and source
            and not USER_ROUND.search(source)
        ):
            add(
                source_line,
                f"entry {item_id}: `pilot settles` records the user's decision, and the Source names no `user, round N`; without the user's answer the entry is provisional or absent",
                "pilot-source",
                item_id,
            )
        source_defects(add, source_line, source, listed, f"entry {item_id}", item_id)
        if "Decision" in values:
            decision_line, decision = values["Decision"]
            length = len("- Decision: " + decision)
            if length > DECISION_MAX:
                add(
                    decision_line,
                    f"entry {item_id}: Decision line is {length} characters; at most {DECISION_MAX}",
                    "decision-length",
                    item_id,
                )
        entries[item_id] = status_value
    if list(entries) != sorted(entries, key=item_key):
        add(start, "entries are not in checklist order", "entry-order")
    return entries


def partial_answer(line: str, design_tree: set[str]) -> re.Match[str] | None:
    match = OPEN_PARTIAL.fullmatch(line)
    return (
        match
        if match and match[1] in design_tree and PARTIAL_SOURCE.fullmatch(match[3])
        else None
    )


def open_items_defects(
    add: Adder,
    lines: Sequence[str],
    span: tuple[int, int],
    entries: dict[str, str],
    design_tree: set[str],
    listed: Sequence[str] | None,
) -> None:
    """Check that partial answers and all provisional entries precede commands,
    and that a partial answer comes from `listed` material."""
    start, end = span
    seen_command = False
    referenced: set[str] = set()
    for number in range(start + 1, end + 1):
        line = clean(lines[number - 1])
        if not line:
            continue
        numbered = OPEN_LINE.match(line)
        # A command path or query can contain "partial:". An item-prefixed
        # partial answer can likewise quote a command and still needs validation.
        if (
            numbered
            and "partial:" in numbered[1]
            and (
                numbered[1].startswith(("Item ", "Items "))
                or COMMAND not in numbered[1]
            )
        ):
            partial = partial_answer(numbered[1], design_tree)
            if partial is None:
                add(
                    number,
                    'Open items: a partial answer reads `Item <ID> partial: confirmed "<their words>" (<source>); needs: <the missing detail>`',
                    "open-partial-shape",
                )
            else:
                if seen_command:
                    add(
                        number,
                        "Open items: provisional items come before the commands",
                        "open-order",
                        partial[1],
                    )
                if partial[1] in entries:
                    add(
                        number,
                        f"Open items holds a partial answer for item {partial[1]}, which has an entry",
                        "open-partial-entry",
                        partial[1],
                    )
                source_defects(
                    add,
                    number,
                    partial[3],
                    listed,
                    f"partial answer {partial[1]}",
                    partial[1],
                )
            continue
        if numbered is not None and COMMAND in numbered.group(1):
            seen_command = True
            continue
        ref = OPEN_REF.search(numbered.group(1)) if numbered is not None else None
        if ref is None:
            add(
                number,
                f"Open items: expected a numbered item or command: {line[:60]}",
                "open-unexpected",
            )
            continue
        item_id = ref.group(1)
        referenced.add(item_id)
        if seen_command:
            add(
                number,
                "Open items: provisional items come before the commands",
                "open-order",
                item_id,
            )
        if item_id not in entries:
            add(
                number,
                f"Open items names item {item_id}, which has no entry",
                "open-no-entry",
                item_id,
            )
        elif entries[item_id] != "provisional":
            add(
                number,
                f"Open items names item {item_id}, whose entry is {entries[item_id]}, not provisional",
                "open-not-provisional",
                item_id,
            )
    for item_id, entry_status in entries.items():
        if entry_status == "provisional" and item_id not in referenced:
            add(
                start,
                f"entry {item_id} is provisional but not listed under Open items",
                "open-missing",
                item_id,
            )


def is_day(text: str) -> bool:
    """Whether a YYYY-MM-DD string names a calendar day."""
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def looked_up_defects(add: Adder, lines: Sequence[str], span: tuple[int, int]) -> None:
    """Distinguish sourced, dated lookups from explicitly unverified recollections."""
    start, end = span
    for number in range(start + 1, end + 1):
        line = clean(lines[number - 1])
        match = LOOKED_UP.match(line)
        if (
            line
            and not RECALLED.fullmatch(line)
            and (match is None or not is_day(match.group(1)))
        ):
            add(
                number,
                f"Looked up: line must read `- <fact>: <value> (<source>, YYYY-MM-DD)` "
                f"or `- <fact>: <value> (recalled, unverified)`: {line[:60]}",
                "looked-up-line",
            )


def amendment_items(heading: str) -> tuple[str, tuple[str, ...], str] | None:
    """(date, the items named, title) of an amendment heading, or None when it
    has neither accepted form."""
    match = AMENDMENT.match(heading) or AMENDMENT_SEVERAL.match(heading)
    if match is None:
        return None
    day, named, title = match.groups()
    return day, tuple(dict.fromkeys(re.findall(ITEM_ID, named))), title


def amendment_defects(
    add: Adder, lines: Sequence[str], span: tuple[int, int], *, require_data: bool
) -> None:
    """`## Amendments`: each block a dated heading, the three labelled lines and
    the Data line, which only `require_data` makes compulsory."""
    start, end = span
    for number, heading, body in blocks_of(add, lines, start, end):
        named = amendment_items(heading)
        if named is None:
            add(
                number,
                "amendment heading must be `### YYYY-MM-DD, item <ID>, <title>` or "
                f"`### YYYY-MM-DD, items <ID>, <ID> and <ID>, <title>`: {heading[:60]}",
                "amendment-heading",
            )
        elif not is_day(day := named[0]):
            add(
                number,
                f"amendment date {day} is not a calendar day",
                "amendment-heading",
            )
        # A misspelled label is a Data line all the same: the message shows the four.
        has_data = any(DATA_LABEL.match(line) for _, line in body)
        dashes = [line[2:].partition(":")[0] for _, line in body if line[:2] == "- "]
        only_data_missing = dashes == list(AMENDMENT_LINES)
        values = labelled_lines(
            add,
            body,
            (*AMENDMENT_LINES, "Data")
            if has_data or (require_data and not only_data_missing)
            else AMENDMENT_LINES,
            f"amendment at line {number}",
            ("amendment-extra-line", "amendment-lines"),
            None,
        )
        if "Data" in values:
            data_line, value = values["Data"]
            if value not in DATA_VALUES:
                add(
                    data_line,
                    f"amendment at line {number}: Data must be one of "
                    f"{'; '.join(DATA_VALUES)}; found {value!r}",
                    "amendment-data",
                )
        elif require_data and not has_data:
            add(
                number,
                f"amendment at line {number}: no `- Data:` line saying what data had "
                "been collected or seen",
                "amendment-data-missing",
            )


def confound_reference_defects(
    add: Adder, lines: Sequence[str], items: dict[str, Item]
) -> None:
    """Check recorded targets. Whether they prevent the threat needs judgment."""
    current = {row["item"]: row for row in current_report(lines, items)["current"]}
    confounds = current.get("7.9")
    if not confounds:
        return
    targets = dict.fromkeys(
        target
        for negation, target in CONFOUND_REFERENCE.findall(confounds["decision"])
        if not negation
    )
    for target in targets:
        row = current.get(target)
        if (
            target == "7.9"
            or target not in items
            or items[target].scope != "design-tree"
            or not row
            or row["status"] not in ("settled", "amended")
            or not row["decision"]
            or re.match(r"Does not apply\b", row["decision"], re.IGNORECASE)
        ):
            add(
                confounds["set_by"]["line"],
                f"item 7.9 cites item {target} as a prevention, but it has no settled prevention decision; record the prevention in its owning item or keep 7.9 open",
                "confound-reference",
                "7.9",
            )


def check_brief(path: Path, items: dict[str, Item]) -> list[Defect]:
    lines = path.read_text(encoding="utf-8").splitlines()
    defects: list[Defect] = []

    def add(line: int, message: str, rule: str, item: str | None = None) -> None:
        defects.append(Defect(str(path), line, message, rule, item))

    sections = sections_of(lines)
    names = [name for name, _, _ in sections]
    first = sections[0][1] if sections else 1
    by_name = {name: (start, end) for name, start, end in sections}
    header = header_of(lines, sections)
    status = header_defects(add, header)
    version = _checklist_version(header)
    frozen = status is not None and status.group(1).startswith("frozen")
    require_data = version is not None and not _older_than_shape(
        version, DATA_LINE_VERSION
    )
    if status is not None and not frozen and version is not None:
        stale_version_defect(add, header, version)
    listed = None
    if version is not None and not _older_than_shape(version, MATERIAL_VERSION):
        listed = material_of(header)
        material_defects(add, header)
    if frozen and version is not None and _older_than_shape(version):
        print(
            f"{path}: brief frozen under checklist {version}; "
            "only the header and Amendments are checked",
            file=sys.stderr,
        )
        if "Amendments" in by_name:
            amendment_defects(
                add, lines, by_name["Amendments"], require_data=require_data
            )
        return defects
    for name, start, _ in sections:
        if name not in BRIEF_SECTIONS and name != "Amendments":
            add(
                start,
                f"section `## {name}` is not one of Decisions, Looked up, Open items, Amendments",
                "section-unknown",
            )
    if [n for n in names if n in BRIEF_SECTIONS] != list(BRIEF_SECTIONS):
        add(
            first,
            "sections must be Decisions, Looked up, Open items, in that order (Amendments optional, last)",
            "section-order",
        )
    if "Amendments" in names and names[-1] != "Amendments":
        add(
            sections[names.index("Amendments")][1],
            "Amendments must be the last section",
            "amendments-last",
        )
    design_tree = {i for i, it in items.items() if it.scope == "design-tree"}
    entries: dict[str, str] = {}
    if "Decisions" in by_name:
        check_accepted = not (
            frozen
            and version is not None
            and _older_than_shape(version, ACCEPTED_VERSION)
        )
        check_pilot_source = not (
            frozen
            and version is not None
            and _older_than_shape(version, PILOT_SOURCE_VERSION)
        )
        entries = decisions_of(
            add,
            lines,
            by_name["Decisions"],
            design_tree,
            check_accepted,
            check_pilot_source,
            listed,
        )
    if "Looked up" in by_name and not (
        frozen and version is not None and _older_than_shape(version, LOOKED_UP_VERSION)
    ):
        looked_up_defects(add, lines, by_name["Looked up"])
    if "Open items" in by_name:
        open_items_defects(
            add, lines, by_name["Open items"], entries, design_tree, listed
        )
    if frozen:
        held = design_tree & items_at(items, version).keys()
        for item_id in sorted(held - set(entries), key=item_key):
            add(
                1,
                f"frozen brief has no entry for design-tree item {item_id}",
                "frozen-missing",
                item_id,
            )
    if "Amendments" in by_name:
        amendment_defects(add, lines, by_name["Amendments"], require_data=require_data)
    if version is not None and not _older_than_shape(
        version, CONFOUND_REFERENCE_VERSION
    ):
        confound_reference_defects(add, lines, items)
    return defects


QUOTED = re.compile(r'(?<!\w)"[^"]*"')


@dataclass(frozen=True)
class ReviewRow:
    line: int
    result: str
    evidence: str


def _review_rows(
    add: Adder,
    lines: Sequence[str],
    items: dict[str, Item],
    section: tuple[int, int],
    name: str,
    expected: Sequence[str],
    held: Container[str],
    rows: dict[str, ReviewRow],
) -> None:
    """The rows of one section: `expected` are the items that belong there, in
    order, and `held` the items whose row the review's version requires."""
    start, end = section
    found: list[str] = []
    duplicate = False
    for number in range(start + 1, end + 1):
        line = clean(lines[number - 1])
        if not line.startswith("- **"):
            continue
        match = ROW.match(line)
        if match is None:
            add(
                number,
                f"row does not fit `- **<ID>** <result>[ (fix N applied)][: ...]`: {line[:60]}",
                "row-shape",
            )
            continue
        item_id, result, _fix, rest = (
            match.group(1),
            match.group(2),
            match.group(3),
            match.group(4) or "",
        )
        item = items.get(item_id)
        if item is None:
            add(number, f"row {item_id} is not a checklist item", "row-not-item")
            continue
        if item_id in found:
            add(number, f"row {item_id} appears twice", "row-duplicate", item_id)
            duplicate = True
            continue
        found.append(item_id)
        rows[item_id] = ReviewRow(number, result, rest)
        if item.kind == "defend-stage" and result != "not checked":
            add(
                number,
                f"row {item_id} is a defend-stage item and must read `not checked`",
                "row-defend",
                item_id,
            )
        if item.kind != "defend-stage" and result == "not checked":
            add(
                number,
                f"row {item_id} reads `not checked`; only items 13.2 and 13.3 may",
                "row-not-checked",
                item_id,
            )
        if result == ATTESTED_RESULT and item.kind == "draft-checked":
            add(
                number,
                f"row {item_id}: attested result on a draft-checked item",
                "row-attested",
                item_id,
            )
        if result in PASSES:
            if item.kind == "draft-checked" and QUOTE.search(rest) is None:
                add(
                    number,
                    f"row {item_id} passes without a quoted passage and its location",
                    "row-quote",
                    item_id,
                )
            if item.kind == "attested":
                confirmed = CONFIRMED.search(rest)
                if confirmed is None:
                    add(
                        number,
                        f"row {item_id} passes without `confirmed by the user, <date>`",
                        "row-confirmed",
                        item_id,
                    )
                elif not is_day(day := confirmed.group(1)):
                    add(
                        number,
                        f"row {item_id}: confirmation date {day} is not a calendar day",
                        "row-confirmed",
                        item_id,
                    )
            for quoted in QUOTED.findall(rest):
                placeholder = PLACEHOLDER.search(quoted)
                if placeholder is not None:
                    add(
                        number,
                        f"row {item_id} passes on a placeholder: {placeholder.group(0)}",
                        "pass-placeholder",
                        item_id,
                    )
                    break
    missing = [i for i in expected if i in held and i not in found]
    extra = [i for i in found if i not in expected]
    if missing:
        add(start, f"{name}: missing rows for {', '.join(missing)}", "rows-missing")
    if extra:
        add(start, f"{name}: unexpected rows {', '.join(extra)}", "rows-extra")
    in_order = [i for i in expected if i in found]
    if not duplicate and not missing and not extra and found != in_order:
        add(start, f"{name}: rows are not in checklist order", "rows-order")


FIX_SECTIONS = (
    "Items",
    "Substance tests",
    "Cross-section consistency",
    "Brief against draft",
)
FIX_DEFINITION = re.compile(FIX.pattern + ":", FIX.flags)


def _fix_text(line: str) -> str:
    """Mask inline code, quoted evidence, and a fix's replacement text."""
    line = _blank(_blank(line, INLINE_CODE), QUOTE)
    unquoted = _blank(line, QUOTED)
    definition = FIX_DEFINITION.search(unquoted)
    if definition is None:
        return unquoted
    # Use the original quote boundaries for the replacement text.
    after = line[definition.end() :]
    first_quote = after.find('"')
    last_quote = after.rfind('"')
    if first_quote < last_quote:
        after = after[:first_quote] + " " + after[last_quote + 1 :]
    return unquoted[: definition.end()] + after


def _fix_numbers(
    add: Adder, lines: Sequence[str], spans: Sequence[tuple[int, int]]
) -> int:
    """Number fixes in document order, with applied markers covering gaps."""
    unquoted = []
    for start, end in spans:
        row_pattern = (
            ROW
            if clean(lines[start - 1])[3:].strip() in ("Items", "Substance tests")
            else FINDING
        )
        for number in range(start + 1, end + 1):
            line = clean(lines[number - 1])
            if row_pattern.match(line):
                unquoted.append((number, _fix_text(line)))

    def fix_value(number: int, match: re.Match[str]) -> int:
        value = int(match.group(1))
        if value < 1:
            add(
                number,
                f"fix {value} is invalid; fixes are numbered from 1",
                "fix-number",
            )
        return value

    markers = {
        fix_value(number, match)
        for number, text in unquoted
        for match in APPLIED.finditer(text)
    }
    seen_max = 0
    for number, text in unquoted:
        for match in FIX.finditer(APPLIED.sub("", text)):
            value = fix_value(number, match)
            if value < 1:
                continue
            missing = next(
                (n for n in range(seen_max + 1, value) if n not in markers), None
            )
            if missing is not None:
                add(
                    number,
                    f"fix {value} appears before fix {missing}; fixes are numbered in order of appearance",
                    "fix-order",
                )
            else:
                seen_max = max(seen_max, value)
    return max(seen_max, max(markers, default=0))


def _lines_in(lines: Sequence[str], section: tuple[int, int]) -> list[str]:
    start, end = section
    return [clean(lines[number - 1]) for number in range(start + 1, end + 1)]


class _OptionError(ValueError):
    """argparse's error, raised instead of exiting, for the Checker line."""


class _QuietParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise _OptionError(message)


class _StoredOption(argparse.Action):
    """Validate each occurrence before another can replace it in the namespace."""

    def __call__(
        self,
        _parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: object,
        _option_string: str | None = None,
    ) -> None:
        setattr(namespace, self.dest, values)
        draft_limits(namespace, stored=True)


def _require_single_line(line: str) -> None:
    # Reject every boundary used by splitlines() when reading the review back.
    if "\0" in line or line.splitlines() != [line]:
        raise _OptionError("expected one line without line breaks or NUL")


def parse_checker_options(line: str) -> argparse.Namespace:
    """Read the six storable draft options as data, without filling in defaults."""
    _require_single_line(line)
    try:
        tokens = shlex.split(line[len(CHECKER_LINE) :])
    except ValueError as exc:
        raise _OptionError(f"unbalanced quotes ({exc})") from exc
    if not line.startswith(CHECKER_LINE) or not tokens or tokens[0] != "draft":
        raise _OptionError("must begin `Checker: draft`")
    parser = _QuietParser(add_help=False, allow_abbrev=False)
    add_draft_options(parser, stored=True)
    args, extra = parser.parse_known_args(tokens[1:])
    if extra:
        raise _OptionError(f"unknown option(s): {' '.join(extra)}")
    if args.words is None:
        raise _OptionError("missing --words")
    return args


def checker_line_defect(line: str) -> str | None:
    """Why a `Checker:` header line is not a `draft` option set, or None."""
    try:
        parse_checker_options(line)
    except ValueError as exc:
        return str(exc)
    return None


def _checker_line(header: Sequence[str]) -> str | None:
    lines = [line for line in header if line.startswith(CHECKER_LINE)]
    if len(lines) > 1:
        raise _OptionError("duplicate Checker lines")
    return lines[0] if lines else None


def read_carried_options(path: Path) -> argparse.Namespace | None:
    """Read the header alone. An absent Checker line carries no defaults."""
    lines = path.read_text(encoding="utf-8").splitlines()
    header = header_of(lines, sections_of(lines))
    version = _checklist_version(header)
    if version is None or any(
        not any(line.startswith(prefix) for line in header) for prefix in REVIEW_HEADER
    ):
        raise _OptionError("unrecognized review header")
    running = running_version()
    if _older_than_shape(running, tuple(map(int, version.split(".")))):
        raise _OptionError(
            f"review checklist {version} is newer than {running}: "
            "update the plugin and keep the `Checklist:` line"
        )
    line = _checker_line(header)
    if line is None:
        return None
    options = parse_checker_options(line)
    if _older_than_shape(version, (0, 5, 0)):
        if options.sections is None:
            options.sections = (
                "Introduction, Literature review, Research questions or Hypotheses, "
                "Participants, Materials, Procedure, Design, Appendix"
            )
        if options.review_section is None:
            options.review_section = "Literature review"
        if options.abstract_words is None:
            options.abstract_words = "off"
    apply_draft_defaults(options)
    return options


def print_review_options(options: argparse.Namespace | None, as_json: bool) -> None:
    if as_json:
        print(json.dumps({"options": vars(options) if options else None}, indent=2))
    elif options is None:
        print("no carried Checker line")
    else:
        for name, value in vars(options).items():
            print(f"{name}: {value if value is not None else '(unset)'}")


def format_checker_line(args: argparse.Namespace) -> str:
    """Serialize just the applied mechanics options, including literal leading dashes."""
    tokens = ["draft"]
    for option in DRAFT_OPTIONS:
        value = getattr(args, _option_name(option))
        if value is None:
            continue
        if value.startswith("-"):
            tokens.append(f"{option}={value}")
        else:
            tokens.extend((option, value))
    line = f"{CHECKER_LINE} {shlex.join(tokens)}"
    _require_single_line(line)
    return line


def _sentence_placeholder(quote: str, paragraphs: list[str]) -> str | None:
    """Report a marker only when every possible source sentence has one."""
    first_marker = None
    for paragraph in paragraphs:
        start = paragraph.find(quote)
        if start < 0:
            continue
        ends = [m.end() for m in SENTENCE_END.finditer(paragraph)]
        while start >= 0:
            left = max((end for end in ends if end <= start), default=0)
            right = next(
                (end for end in ends if end >= start + len(quote)), len(paragraph)
            )
            marker = PLACEHOLDER.search(paragraph[left:right])
            if marker is None:
                return None
            first_marker = first_marker or marker.group()
            start = paragraph.find(quote, start + 1)
    return first_marker


def current_review_defects(
    add: Adder, rows: dict[str, ReviewRow], items: dict[str, Item], draft: str
) -> None:
    """Check the evidence that requires the current pass and draft."""
    cleaned = clean(draft)
    source = " ".join(cleaned.split())
    heading = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+)$", re.MULTILINE)
    headings = {_norm(m[1]) for m in heading.finditer(cleaned)}
    paragraphs = [
        " ".join(p.split())
        for p in re.split(r"\n\s*\n", heading.sub("\n\n", cleaned))
        if p.strip()
    ]
    for item_id, row in rows.items():
        if items[item_id].kind == "attested" and row.result == "fail (waived)":
            add(
                row.line,
                f"row {item_id}: an attested item cannot be waived; it reads `not confirmed` until confirmed",
                "waiver-attested",
                item_id,
            )
        if items[item_id].kind != "draft-checked":
            continue
        if row.result == "fail":
            # A search record can immediately follow a quoted term, where QUOTE
            # otherwise treats the parenthetical as that term's source location.
            evidence = QUOTE.sub(
                lambda m: m["location"] if SEARCHED.fullmatch(m["location"]) else " ",
                row.evidence,
            )
            reason = re.split(
                r"\b(?:fix \d+|decide):",
                _blank(evidence, QUOTED),
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0]
            if ABSENCE.search(reason) and not SEARCHED.search(reason):
                add(
                    row.line,
                    f"row {item_id} fails for an absence without `(searched <sections>, including <synonyms>)`",
                    "row-searched",
                    item_id,
                )
        if row.result not in PASSES:
            continue
        quotes = [" ".join(m[1].split()) for m in QUOTE.finditer(row.evidence)]
        if any(q not in source for q in quotes):
            add(
                row.line,
                f"row {item_id}: quoted evidence does not appear verbatim in the draft",
                "row-quote-verbatim",
                item_id,
            )
        # Item 3.2 asks for the headings themselves, so a heading is its evidence.
        if (
            item_id != "3.2"
            and quotes
            and all(_norm(q.lstrip("# ")) in headings for q in quotes)
        ):
            add(
                row.line,
                f"row {item_id} passes on a heading alone; quote the passage that shows the item",
                "row-quote-heading",
                item_id,
            )
        # The shape check already emits one placeholder defect for this row.
        if any(PLACEHOLDER.search(q) for q in QUOTED.findall(row.evidence)):
            continue
        for q in quotes:
            marker = _sentence_placeholder(q, paragraphs)
            if marker:
                add(
                    row.line,
                    f"row {item_id} passes on a sentence holding a placeholder: {marker}",
                    "pass-placeholder",
                    item_id,
                )
                break

    mechanics = rows.get("3.1")
    if (
        mechanics is not None
        and DRAFT_CHECKER_STATUS.search(mechanics.evidence) is None
        and not (
            mechanics.result == ATTESTED_RESULT
            and DRAFT_CHECKER_PAUSED.search(mechanics.evidence)
        )
    ):
        add(
            mechanics.line,
            "row 3.1 needs `Draft checker exit status: 0.` or `Draft checker exit status: 1.`, or `Draft checker not run: <the missing value>.` on a `not confirmed` row",
            "draft-checker-status",
            "3.1",
        )
    readiness = rows.get("13.5")
    if readiness is None:
        return
    pending = sum(
        item_key(item_id)[0] <= 12
        and row.result not in PASSES
        and not (
            row.result == "fail (waived)" and items[item_id].kind == "draft-checked"
        )
        for item_id, row in rows.items()
    )
    count = PENDING_ITEMS.search(readiness.evidence)
    if count is None:
        add(
            readiness.line,
            f"row 13.5 needs `Pending items in steps 1-12: {pending}.`",
            "readiness-count",
            "13.5",
        )
    elif int(count[1]) != pending:
        add(
            readiness.line,
            f"row 13.5 says {count[1]} pending items in steps 1-12, the rows give {pending}",
            "readiness-count",
            "13.5",
        )
    if pending and readiness.result in PASSES:
        add(
            readiness.line,
            "row 13.5 cannot pass while items in steps 1-12 are pending",
            "readiness-pass",
            "13.5",
        )


def check_review(
    path: Path, items: dict[str, Item], *, draft: str | None = None
) -> list[Defect]:
    lines = path.read_text(encoding="utf-8").splitlines()
    defects: list[Defect] = []

    def add(line: int, message: str, rule: str, item: str | None = None) -> None:
        defects.append(Defect(str(path), line, message, rule, item))

    sections = sections_of(lines)
    names = [name for name, _, _ in sections]
    first = sections[0][1] if sections else 1
    header = header_of(lines, sections)
    for prefix in REVIEW_HEADER:
        if not any(line.startswith(prefix) for line in header):
            add(1, f"header: no `{prefix}` line", "header-line")
    try:
        line = _checker_line(header)
    except _OptionError as exc:
        add(1, f"header: {exc}", "checker-line", "3.1")
    else:
        if line is not None and (why := checker_line_defect(line)):
            add(
                1,
                f"header: Checker line is not a draft option set: {why}",
                "checker-line",
                "3.1",
            )
    expected_sections = list(REVIEW_SECTIONS)
    if JUDGED in names:
        expected_sections.insert(1, JUDGED)
    if names != expected_sections:
        add(
            first,
            "sections must be Items, Cross-section consistency, Brief against draft, Substance tests, Summary, Waivers, Hand-off, in that order (Judged, optional, after Items)",
            "sections",
        )
    by_name = {name: (start, end) for name, start, end in sections}
    rows: dict[str, ReviewRow] = {}
    version = _checklist_version(header)
    if draft is not None and version is not None:
        stale_version_defect(
            add, header, version, "the review is", "add the rows it adds"
        )
    held = items_at(items, version).keys()
    ordered = sorted(items, key=item_key)
    if "Items" in by_name:
        _review_rows(
            add,
            lines,
            items,
            by_name["Items"],
            "Items",
            [i for i in ordered if i not in SUBSTANCE],
            held,
            rows,
        )
    if "Substance tests" in by_name:
        _review_rows(
            add,
            lines,
            items,
            by_name["Substance tests"],
            "Substance tests",
            [i for i in SUBSTANCE if i in items],
            held,
            rows,
        )
    if draft is not None:
        current_review_defects(add, rows, items, draft)
    results = {item_id: row.result for item_id, row in rows.items()}
    fix_spans = [(start, end) for name, start, end in sections if name in FIX_SECTIONS]
    fixes = _fix_numbers(add, lines, fix_spans)
    findings = 0
    for name in ("Cross-section consistency", "Brief against draft"):
        if name not in by_name:
            continue
        matches = [
            match
            for line in _lines_in(lines, by_name[name])
            if (match := FINDING.match(line))
        ]
        if not matches:
            add(by_name[name][0], f"{name}: no pass or fail line", "finding-line")
        findings += sum(match.group(1).lower() == "fail" for match in matches)
    waiver_lines = (
        [
            line
            for line in _lines_in(lines, by_name["Waivers"])
            if line.startswith("- ") and line.strip() != "- none"
        ]
        if "Waivers" in by_name
        else []
    )
    waivers = len(waiver_lines)
    waived_rows = {
        item_id for item_id, result in results.items() if result == "fail (waived)"
    }
    waived_entries = {
        m.group(1)
        for line in waiver_lines
        if (m := re.match(r"^- (\d{1,2}\.\d{1,2}) waived\b", line))
    }
    if "Waivers" in by_name:
        for item_id in sorted(waived_rows - waived_entries, key=item_key):
            add(
                by_name["Waivers"][0],
                f"row {item_id} is waived but has no Waivers entry",
                "waiver-entry",
                item_id,
            )
        for item_id in sorted(waived_entries - waived_rows, key=item_key):
            add(
                by_name["Waivers"][0],
                f"Waivers names {item_id}, whose row is not `fail (waived)`",
                "waiver-row",
                item_id,
            )
    if "Summary" in by_name:
        start, end = by_name["Summary"]
        summary = next(
            (
                (number, m)
                for number in range(start + 1, end + 1)
                if (m := SUMMARY.match(clean(lines[number - 1])))
            ),
            None,
        )
        if summary is None:
            add(
                start,
                "Summary: no line of the shape `Items checked: N. Pass: N. Fail: N. Not checked (defend-stage): N. Consistency and brief findings: N. Fixes proposed: N. Waivers: N.`",
                "summary-shape",
            )
        else:
            number, match = summary
            computed = (
                sum(1 for r in results.values() if r != "not checked"),
                sum(1 for r in results.values() if r in PASSES),
                sum(1 for r in results.values() if r in FAILING),
                sum(1 for r in results.values() if r == "not checked"),
                findings,
                fixes,
                waivers,
            )
            for label, expected_value, stated in zip(
                SUMMARY_LABELS, computed, match.groups(), strict=True
            ):
                if int(stated) != expected_value:
                    add(
                        number,
                        f"Summary: {label} says {stated}, the rows give {expected_value}",
                        "summary-count",
                    )
    if "Hand-off" in by_name:
        text = "\n".join(_lines_in(lines, by_name["Hand-off"]))
        if not DEFEND.search(text):
            add(
                by_name["Hand-off"][0],
                f"Hand-off: no {WAYFINDER} defend command (`{DEFENDS[0]}` or `{DEFENDS[1]}`)",
                "handoff",
            )
    return defects


def offers_stage(skill: Path, stage: str) -> bool | None:
    """None when no SKILL.md is there; else whether its argument-hint offers the
    interview stage (2.47.0's hint; the map-only one before it offers none)."""
    try:
        lines = skill.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError):
        return False
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return False
    frontmatter = lines[1 : lines.index("---", 1)]
    hint: list[str] = []
    for line in frontmatter:
        if hint and line[:1] in (" ", "\t"):
            hint.append(
                line.strip()
            )  # a block scalar's or a folded line's continuation
        elif hint:
            break
        elif line.startswith("argument-hint:"):
            hint.append(line.removeprefix("argument-hint:"))
    # The `interview:` label is required, not only the stage's name: the printed
    # command is `interview <stage>`, so a hint without the label may not take it
    # (and the map-only hint names an idea, as a word, not as a stage).
    return bool(re.search(rf"interview:[^\]]*\b{stage}\b", " ".join(hint)))


def claude_config() -> tuple[Path, str]:
    """Claude Code's configuration directory, and how the hand-off prints it: "the
    Claude Code config directory ($CLAUDE_CONFIG_DIR or ~/.claude)", in Claude Code
    2.1.310's own strings (read from its binary, 2026-12-15)."""
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        return Path(os.environ["CLAUDE_CONFIG_DIR"]), os.environ["CLAUDE_CONFIG_DIR"]
    return Path.home() / ".claude", "~/.claude"


def wayfinder_installs(
    config: Path, shown: str, project: Path, skill: str = WAYFINDER
) -> tuple[list[str], list[tuple[str, str, Path]]]:
    """Notes for what could not be read, and every SKILL.md of `skill` as
    (the plugin's key, or the skills directory as printed; install.sh's --target,
    empty for a plugin; path), in search order: every plugin record, by key sort
    order and then as recorded, before the two skills directories. A record whose
    install has no such skill is dropped later, its SKILL.md missing. The
    project's target is absolute and quoted: install.sh runs from the clone and
    resolves no path, so a relative target would land in the clone."""
    notes: list[str] = []
    installs: list[tuple[str, str, Path]] = []
    registry = config / "plugins" / "installed_plugins.json"
    try:
        plugins = sorted(
            json.loads(registry.read_text(encoding="utf-8"))["plugins"].items()
        )
    except FileNotFoundError:
        plugins = []
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        notes.append(
            f"{skill} plugin install not checked: "
            f"{shown}/plugins/installed_plugins.json: {error!r}."
        )
        plugins = []
    for key, records in plugins:
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict) or not isinstance(
                record.get("installPath"), str
            ):
                continue
            scoped = record.get("projectPath")
            if scoped is None or Path(str(scoped)).resolve() == project.resolve():
                # A plugin's skills sit under skills/, or at the install's root
                # when its marketplace source is a skills directory itself.
                root = Path(record["installPath"])
                installs.extend(
                    (key, "", skills / skill / "SKILL.md")
                    for skills in (root / "skills", root)
                )
    project_skills = project.resolve() / ".claude" / "skills"
    for where, install_to, skills in (
        (f"{shown}/skills", user_skills_target(config, shown), config / "skills"),
        (".claude/skills", shlex.quote(str(project_skills)), project_skills),
    ):
        installs.append((where, install_to, skills / skill / "SKILL.md"))
    return notes, installs


def user_skills_target(config: Path, shown: str) -> str:
    """install.sh's --target for the user's skills: ~ expands wherever the line
    runs; a $CLAUDE_CONFIG_DIR is made absolute and quoted."""
    if shown == "~/.claude":
        return f"{shown}/skills"
    return shlex.quote(str(config.resolve() / "skills"))


def _codex_semver(version: str):
    number = r"(0|[1-9][0-9]*)"
    identifiers = r"([a-zA-Z0-9-]+(?:[.][a-zA-Z0-9-]+)*)"
    match = re.fullmatch(
        r"[.]".join([number] * 3) + rf"(?:-{identifiers})?(?:[+]{identifiers})?",
        version,
    )
    if not match:
        return None
    major, minor, patch, pre, build = match.groups()
    core = (major, minor, patch)
    limit = "18446744073709551615"
    if any((len(n), n) > (len(limit), limit) for n in core):
        return None
    if pre and any(
        n.isdigit() and n.startswith("0") and len(n) > 1 for n in pre.split(".")
    ):
        return None

    def identifier(n: str) -> tuple[bool, int, str, int]:
        digits = n.lstrip("0")
        return (False, len(digits), digits, len(n)) if n.isdigit() else (True, 0, n, 0)

    return (
        tuple(map(int, core)),
        pre is None,
        tuple(map(identifier, pre.split("."))) if pre else (),
        tuple(map(identifier, build.split("."))) if build else (),
    )


def compare_codex_versions(left: str, right: str) -> int:
    a, b = _codex_semver(left), _codex_semver(right)
    if a is None or b is None:
        return (left > right) - (left < right)
    return (a > b) - (a < b)


def codex_active_version(cache: Path) -> Path | None:
    versions = [
        p.name
        for p in cache.iterdir()
        if not p.is_symlink()
        and p.is_dir()
        and re.fullmatch(r"[a-zA-Z0-9_+.\-]+", p.name)
    ]
    if "local" in versions:
        return cache / "local"
    versions.sort(key=cmp_to_key(compare_codex_versions))
    return cache / versions[-1] if versions else None


def _git_marker(directory: Path) -> bool:
    marker = directory / ".git"
    return marker.exists() and (not marker.is_dir() or (marker / "HEAD").exists())


def _git_trust_root(checkout: Path) -> Path | None:
    def metadata(path: Path) -> str:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
            raise ValueError
        with path.open("rb") as stream:
            data = stream.read(65537)
        if len(data) > 65536 or not data.strip():
            raise ValueError
        return os.fsdecode(data.strip())

    def gitdir(path: Path) -> Path:
        prefix, _, target = metadata(path).partition(":")
        if prefix != "gitdir" or not target.strip():
            raise ValueError
        return path.parent / target.strip()

    marker = checkout / ".git"
    if marker.is_dir():
        return checkout
    try:
        registration = gitdir(marker)
        if registration.is_symlink() or not registration.is_dir():
            return None
        actual = registration.resolve(strict=True)
        common = actual.parent.parent
        backlink = actual / metadata(actual / "gitdir")
        if (
            actual.parent.name != "worktrees"
            or backlink.name != ".git"
            or str(backlink.parent.resolve(strict=True))
            != str(checkout.resolve(strict=True))
            or str((actual / metadata(actual / "commondir")).resolve(strict=True))
            != str(common)
        ):
            return None
        main = registration.parent.parent.parent
        owner = main / ".git"
        if not owner.is_dir():
            owner = gitdir(owner)
        return main if str(owner.resolve(strict=True)) == str(common) else None
    except (OSError, ValueError, RuntimeError):
        return None


class CodexConfigError(ValueError):
    """Codex cannot load a configuration layer."""


_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def _codex_trust_levels(entries: object, *, windows: bool) -> dict[str, str]:
    if not isinstance(entries, dict):
        raise ValueError
    levels: dict[str, str] = {}
    # The exact folded key wins, then the least original spelling.
    for key, entry in sorted(entries.items()):
        if not isinstance(entry, dict):
            raise ValueError
        if "trust_level" not in entry:
            continue
        level = entry["trust_level"]
        if level not in ("trusted", "untrusted"):
            raise ValueError
        normalized = key.translate(_ASCII_LOWER) if windows else key
        if key == normalized or normalized not in levels:
            levels[normalized] = level
    return levels


def _codex_config_text(path: Path) -> str:
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError
    return path.read_bytes().decode("utf-8")


def codex_plugin_settings(
    config: Path, project: Path
) -> tuple[list[str], dict[str, bool]]:
    import tomllib

    settings: dict[str, bool] = {}
    notes: list[str] = []

    def merge(plugins: object) -> None:
        if isinstance(plugins, dict):
            for key, entry in plugins.items():
                if isinstance(entry, dict) and isinstance(entry.get("enabled"), bool):
                    settings[key] = entry["enabled"]

    registry = config / "config.toml"
    try:
        try:
            user = tomllib.loads(_codex_config_text(registry))
        except FileNotFoundError:
            user = {}
        plugins = user.get("plugins", {})
        if not isinstance(plugins, dict):
            notes.append(
                f"{WAYFINDER} plugin install not checked: invalid plugins in {registry}."
            )
        merge(plugins)
        directories = [project, *project.parents]
        markers = user.get("project_root_markers", [".git"])
        if not isinstance(markers, list) or not all(
            isinstance(m, str) for m in markers
        ):
            raise ValueError
        root = next(
            (
                d
                for d in directories
                if any(
                    _git_marker(d) if m == ".git" else (d / m).exists() for m in markers
                )
            ),
            project,
        )
        checkout = next((d for d in directories if _git_marker(d)), None)
        main = _git_trust_root(checkout) if checkout else None
        windows = os.name == "nt"
        projects = _codex_trust_levels(user.get("projects", {}), windows=windows)
        for directory in reversed(directories[: directories.index(root) + 1]):
            layer = directory / ".codex"
            if not layer.is_dir() or layer.resolve() == config.resolve():
                continue
            trust = None
            for candidate in (directory, root, main):
                if candidate is None:
                    continue
                for path in (candidate.resolve(), candidate):
                    key = str(path)
                    trust = projects.get(
                        key.translate(_ASCII_LOWER) if windows else key
                    )
                    if trust is not None:
                        break
                if trust is not None:
                    break
            registry = layer / "config.toml"
            try:
                data = _codex_config_text(registry)
            except FileNotFoundError:
                continue
            if trust == "trusted":
                merge(tomllib.loads(data).get("plugins"))
    except (OSError, ValueError, RuntimeError) as error:
        raise CodexConfigError(
            f"{WAYFINDER} plugin install not checked: cannot read {registry}."
        ) from error
    return notes, settings


def codex_wayfinder_installs(
    project: Path, skill: str = WAYFINDER
) -> tuple[list[str], list[tuple[str, str, Path]]]:
    config = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    notes, plugins = codex_plugin_settings(config, project)
    installs: list[tuple[str, str, Path]] = []
    for key, enabled in sorted(plugins.items()):
        if not enabled:
            continue
        if not re.fullmatch(r"[\w.-]+@[\w.-]+", key):
            continue
        plugin, marketplace = key.split("@")
        if plugin in {".", ".."} or marketplace in {".", ".."}:
            continue
        cache = config / "plugins" / "cache" / marketplace / plugin
        try:
            root = codex_active_version(cache)
        except FileNotFoundError:
            continue
        except OSError:
            notes.append(f"{skill} plugin install not checked: cannot read {cache}.")
            continue
        if root is not None:
            installs.extend(
                (key, "", skills / skill / "SKILL.md")
                for skills in (root / "skills", root)
            )
    project_skills = project.resolve() / ".agents" / "skills"
    installs.extend(
        (
            (
                "~/.agents/skills",
                "~/.agents/skills",
                Path.home() / ".agents" / "skills" / skill / "SKILL.md",
            ),
            (
                ".agents/skills",
                shlex.quote(str(project_skills)),
                project_skills / skill / "SKILL.md",
            ),
        )
    )
    return notes, installs


def skill_command(skill: str, where: str, install_to: str, *, host: str) -> str:
    """How the host invokes an installed skill: a plugin's by its name, its key
    before the `@`; a single skill's (one with an `install_to`) alone."""
    plugin = "" if install_to else f"{where.split('@')[0]}:"
    return f"{'$' if host == 'codex' else '/'}{plugin}{skill}"


def citation_check_line(
    target: str | None,
    config: Path,
    shown: str,
    project: Path,
    *,
    host: str,
    style: str,
) -> str | None:
    """The line for the first citation-check install in search order; None when
    there is none. What could not be read is dropped: the research-wayfinder lines
    above it come from the same search and say so."""
    try:
        _, candidates = (
            codex_wayfinder_installs(project, CITATION_CHECK)
            if host == "codex"
            else wayfinder_installs(config, shown, project, CITATION_CHECK)
        )
    except CodexConfigError:
        return None
    for where, install_to, path in candidates:
        if os.path.isfile(path):  # noqa: PTH113 - Path.is_file raises on a locked directory
            command = skill_command(CITATION_CHECK, where, install_to, host=host)
            tail = f" {target}" if target else ""
            return (
                "Then check that each listed work exists and its DOI points to it: "
                f"{command}{tail}, citation style: {style}"
            )
    return None


def _quote_path(path: str) -> str:
    """Keep a relative path starting with a dash positional after shell parsing."""
    return shlex.quote("./" + path if path.startswith("-") else path)


def handoff_lines(
    stage: str,
    target: str | None,
    config: Path,
    shown: str,
    project: Path,
    *,
    host: str = "claude",
    style: str = DEFAULT_STYLE,
) -> list[str]:
    """The hand-off as `review` and `design` print it: research-wayfinder's lines,
    then, for the defend stage, citation-check's when it is installed. A target
    inside the project is printed relative to it, as the user would type it in a
    new session there, and quoted when a shell would split it or act on it."""
    if target and Path(target).is_absolute():
        resolved = Path(target).resolve()
        if resolved.is_relative_to(project.resolve()):
            target = resolved.relative_to(project.resolve()).as_posix()
    if target:
        target = _quote_path(target)
    lines = wayfinder_lines(stage, target, config, shown, project, host=host)
    if stage == "defend":
        line = citation_check_line(
            target, config, shown, project, host=host, style=style
        )
        if line is not None:
            lines.append(line)
    return lines


def wayfinder_lines(
    stage: str,
    target: str | None,
    config: Path,
    shown: str,
    project: Path,
    *,
    host: str,
) -> list[str]:
    """The hand-off to research-wayfinder's interview stage."""
    tail = f" {target}" if target else ""
    codex = host == "codex"

    def command(where: str, install_to: str) -> str:
        name = skill_command(WAYFINDER, where, install_to, host=host)
        return f"{name} interview {stage}{tail}"

    if codex:
        try:
            notes, candidates = codex_wayfinder_installs(project)
        except CodexConfigError as error:
            return [str(error)]
        install_commands = CODEX_INSTALL
        user_target = "~/.agents/skills"
    else:
        notes, candidates = wayfinder_installs(config, shown, project)
        install_commands = INSTALL
        user_target = user_skills_target(config, shown)
    found = [
        (where, install_to, offers)
        for where, install_to, path in candidates
        if (offers := offers_stage(path, stage)) is not None
    ]
    for where, install_to, offers in found:
        if offers:
            return [*notes, command(where, install_to)]
    if found:
        where, install_to, _ = found[0]
        if not install_to:
            updates = (
                [
                    f"codex plugin marketplace upgrade {where.split('@')[1]}",
                    f"codex plugin add {where}",
                ]
                if codex
                else [f"{UPDATE} {where}"]
            )
            return [
                *notes,
                f"{WAYFINDER} is installed without the {stage} stage. Update it with:",
                *updates,
                f"Then run, in a new session: {command(where, install_to)}",
            ]
        return [
            *notes,
            f"{WAYFINDER} in {where} is installed without the {stage} stage. Update it, {CLONE}, with:",
            SINGLE_INSTALL + install_to,
            f"Then run, in a new session: {command(where, install_to)}",
        ]
    return [
        *notes,
        f"{WAYFINDER} is not installed. Install it with:",
        *install_commands,
        f"Then run, in a new session: {command(PLUGIN_KEY, '')}",
        f"Or install the skill alone, {CLONE}: {SINGLE_INSTALL}{user_target}, then run, in a new session: {command(user_target, user_target)}",
    ]


def _citation_numbers(match: re.Match[str]) -> set[int]:
    numbers: set[int] = set()
    for part in re.split(r"\s*,\s*", match.group(1)):
        span = RANGE.match(part)
        if span is not None:
            low, high = int(span.group(1)), int(span.group(2))
            numbers.update(range(low, min(high, low + RANGE_MAX) + 1))
        elif part.isdecimal():
            numbers.add(int(part))
    return numbers


def _reversed_ranges(match: re.Match[str]) -> list[str]:
    """The ranges of one citation that run backward, as written: each names no
    entry, so it would otherwise vanish from the counts without a word."""
    return [
        part
        for part in re.split(r"\s*,\s*", match.group(1))
        if (span := RANGE.match(part)) and int(span.group(1)) > int(span.group(2))
    ]


def cited_numbers(text: str) -> set[int]:
    """Every entry number a `[n]`, `[n, m]` or `[n-m]` citation in the text names."""
    numbers: set[int] = set()
    for match in CITATION.finditer(text):
        numbers.update(_citation_numbers(match))
    return numbers


def first_surname(entry: str) -> str | None:
    """Read the first family name from a family-first or given-first entry."""
    entry = LIST_ITEM.sub("", entry, count=1).strip()
    entry = re.sub(r"^\[(?!\d+\])[^\s\[\]]+\]\s+(?=[^\W\d_])", "", entry, count=1)
    delimiter = re.search(r"[,(]", entry)
    year = YEAR.search(entry)
    if delimiter and (year is None or delimiter.start() < year.start()):
        head = entry[: delimiter.start()].strip()
        if delimiter.group() == "(" or re.match(
            r"\s*[A-Z]\.", entry[delimiter.end() :]
        ):
            return head or None
    elif year:
        head = entry[: year.start()].rstrip().removesuffix(".").rstrip()
    else:
        return None
    words = head.split()
    if (
        len(words) > 1
        and words[-1]
        .replace("-", "")
        .replace("'", "")
        .replace("\N{RIGHT SINGLE QUOTATION MARK}", "")
        .isalpha()
    ):
        return words[-1]
    return head or None


def year_of(entry: str) -> str | None:
    match = YEAR.search(entry)
    return match.group(0) if match else None


def mentions(text: str, token: str) -> bool:
    """`token` occurs in `text` as a whole token."""
    return re.search(rf"(?<!\w){re.escape(token)}(?!\w)", text) is not None


def _listed_entries(entry_lines: Sequence[str]) -> list[str]:
    """Join the lines of each entry through its last continuation line.

    A marker, heading, thematic break or blank line ends a continuation.
    """
    listed: list[str] = []
    continues = False
    for line in entry_lines:
        # inside a `[n]` list a wrapped line such as `1954. Title` continues its entry
        wrapped = continues and NUMBERED_ENTRY.match(listed[0]) is not None
        if not line.strip() or HEADING.match(line) or THEMATIC_BREAK.fullmatch(line):
            continues = False
        elif LIST_ITEM.match(line) and not (wrapped and not NUMBERED_ENTRY.match(line)):
            listed.append(line)
            continues = True
        elif continues:
            listed[-1] += " " + line.strip()
    return listed


def _blank_lines(text: str, pattern: re.Pattern[str]) -> str:
    """The text with every match dropped and its newlines kept."""
    return pattern.sub(lambda m: "\n" * m[0].count("\n"), text)


def _without_comments(lines: Sequence[str]) -> str:
    """The lines as one text, HTML comments dropped and their newlines kept."""
    return _blank_lines("\n".join(lines), HTML_COMMENT)


def _is_csl_entry(edge: str) -> bool:
    """The opening tag or fence of a div has `csl-entry` in its class list."""
    names = [
        name
        for match in CLASS_ATTRIBUTE.finditer(edge)
        for name in (match[1] or match[2] or match[3] or "").split()
    ]
    if edge.lstrip().startswith(":"):
        names += [token.lstrip(".") for token in edge.strip(": \t{}").split()]
    return "csl-entry" in names


def _citeproc_text(body: str) -> tuple[str, int | None]:
    """One entry's text on one line, and the offset of its number in `body`
    (None without one); a numbered entry's text starts `[n] `."""
    label = CSL_LABEL.search(body)
    group = label.lastindex or 0 if label else 0
    number = LABEL_NUMBER.fullmatch(HTML_TAG.sub("", label[group])) if label else None
    text = body[label.end() :] if label else body
    text = HTML_TAG.sub("", DIV_EDGE.sub(" ", text))
    text = CSL_SPAN.sub(r"\1", BRACKETED_SPAN.sub(r"\1", text))
    text = " ".join(ESCAPE.sub(r"\1", text).split())
    if label and number:
        return f"[{number[1]}] {text}", label.start(group)
    if leading := LEADING_NUMBER.match(text):
        return (
            f"[{leading[1]}] {text[leading.end() :]}",
            body.find(f"[{leading[1]}]"),
        )
    return text, None


def _csl_spans(text: str) -> list[tuple[int, int, int]]:
    """(start of the opening edge, its end, end of the content) of each
    `csl-entry` div. An entry ends at its own closing edge, or where the next
    entry opens."""
    spans: list[tuple[int, int, int]] = []
    opened: tuple[int, int] | None = None
    depth = 0
    for edge in DIV_EDGE.finditer(text):
        if edge["close"] is None and _is_csl_entry(edge[0]):
            if opened:
                spans.append((*opened, edge.start()))
            opened, depth = edge.span(), 1
        elif opened:
            depth += 1 if edge["close"] is None else -1
            if depth == 0:
                spans.append((*opened, edge.start()))
                opened = None
    if opened:
        spans.append((*opened, len(text)))
    return spans


def _citeproc_entries(lines: Sequence[str], first: int) -> list[tuple[int, str]] | None:
    """The entries of a reference list Pandoc's citeproc wrote, one per
    `csl-entry` div, HTML or fenced, as (line of its label or opening tag,
    text); None when there is none. `first` is the line number of `lines[0]`."""
    text = _without_comments(lines)
    entries = []
    for tag, start, end in _csl_spans(text):
        entry, offset = _citeproc_text(text[start:end])
        at = tag if offset is None else start + offset
        entries.append((first + text.count("\n", 0, at), entry))
    return entries or None


def _text_outside_csl_entries(lines: Sequence[str]) -> bool:
    """A year or a `[n]` marker, as an entry has, stands outside the
    `csl-entry` blocks, headings and tags aside."""
    text = _without_comments(lines)
    for tag, _, end in reversed(_csl_spans(text)):
        text = f"{text[:tag]}\n{text[end:]}"
    text = HTML_TAG.sub("", DIV_EDGE.sub("", text))
    return any(
        (YEAR.search(line) or CITATION.search(line)) and not HEADING.match(line)
        for line in text.splitlines()
    )


def _wrapped_marker(lines: Sequence[str]) -> bool:
    """The first list marker is a wrapped line of an entry, as `1954. Title` is.

    As in Markdown, only `1.` can start a numbered list right below text, and
    nothing can below text that shares its line with a block tag. A `[n]` label
    is never a wrapped year, but a block tag may hide the `[n]` entry above it."""
    above: list[str] = []
    for index, line in enumerate(lines):
        if NUMBERED_ENTRY.match(line):
            return any(
                BLOCK_LINE.match(text)
                and NUMBERED_ENTRY.match(HTML_TAG.sub("", text).lstrip())
                for text in lines[:index]
            )
        if LIST_ITEM.match(line):
            number = re.match(r"\d+", line)
            return any(BLOCK_LINE.match(text) for text in above) or bool(
                above and number and number[0] != "1"
            )
        above = [*above, line] if line.strip() and not HEADING.match(line) else []
    return True  # it stands in a comment or in code


def _html_paragraphs(text: str) -> list[str] | None:
    """The entries of a paragraph list with block tags in it; None when no
    paragraph clear of them reads as an entry, or a block with them holds a
    year and words, as an entry does."""
    blocks = [match[0] for match in TABLE.finditer(text)]
    text = TABLE.sub("\n\n<table>\n\n", text)
    paragraphs = [para for para in re.split(r"\n\s*\n", text) if para.strip()]
    plain = [para for para in paragraphs if not BLOCK_LINE.search(para)]
    blocks += [para for para in paragraphs if BLOCK_LINE.search(para)]
    texts = [re.sub(ENTITY, " ", HTML_TAG.sub(" ", block)) for block in blocks]
    if not any(first_surname(para) and year_of(para) for para in plain) or any(
        year_of(text) and re.search(r"[^\W\d_]", YEAR.sub("", text)) for text in texts
    ):
        return None
    if blocks:
        print("references: text inside HTML blocks is not counted", file=sys.stderr)
    return plain


class ReferenceList(NamedTuple):
    numbered: Sequence[tuple[int, str]]  # each line or entry, with its draft line
    listed: Sequence[str]  # the entries a marker or a csl-entry block opens
    entries: Sequence[str]  # `listed`, else one per paragraph


def _reference_list(lines: Sequence[str], first: int) -> ReferenceList | None:
    """The References section's list, `first` the line number of `lines[0]`;
    None when it holds HTML blocks the checker cannot read as entries."""
    if citeproc := _citeproc_entries(lines, first):
        if _text_outside_csl_entries(lines):
            print(
                "references: text outside the csl-entry blocks is not counted",
                file=sys.stderr,
            )
        listed = [text for _, text in citeproc]
        return ReferenceList(citeproc, listed, listed)
    numbered = list(enumerate(lines, first))
    listed = _listed_entries(lines)
    text = _blank_lines(_without_comments(lines), FENCED_CODE)
    if BLOCK_LINE.search(text):
        text = _blank_lines(text, WRAPPER_LINE)
        if not listed or _wrapped_marker(text.splitlines()):
            paragraphs = _html_paragraphs(text)
            if paragraphs is None:
                return None
            return ReferenceList(numbered, [], paragraphs)
    elif listed and _wrapped_marker(lines):
        listed = []
    paragraphs = [para for para in "\n".join(lines).split("\n\n") if para.strip()]
    return ReferenceList(numbered, listed, listed or paragraphs)


def _citation_text(lines: Sequence[str]) -> str:
    """Mask inline code, keep line offsets and prevent cross-paragraph citations."""
    return "\n".join(_blank(line, INLINE_CODE) if line else "\0" for line in lines)


def _repeated_labels(add: Adder, numbered: Sequence[tuple[int, str]]) -> None:
    """`[n]` mode: a label on a second entry. The list total counts both
    entries and a citation can count one, so the counts disagree unexplained."""
    seen: set[int] = set()
    for line, text in numbered:
        if (entry := NUMBERED_ENTRY.match(text)) is None:
            continue
        number = int(entry.group(1))
        if number in seen:
            add(
                line,
                f"references: [{number}] labels more than one entry",
                "reference-label",
                "3.3",
            )
        seen.add(number)


def _count_numbered(
    add: Adder,
    body_lines: Sequence[str],
    listed: Sequence[str],
    section_lines: Sequence[str],
) -> int:
    """`[n]` mode: a body citation with no entry points to its opening bracket."""
    numbers = {int(m.group(1)) for line in listed if (m := NUMBERED_ENTRY.match(line))}
    body_text = _citation_text(body_lines)
    missing: dict[int, set[int]] = {}
    cited: set[int] = set()
    line, offset = 1, 0
    for match in CITATION.finditer(body_text):
        line += body_text.count("\n", offset, match.start())
        offset = match.start()
        for part in _reversed_ranges(match):
            add(
                line,
                f"references: [{part}] is a reversed range and names no entry",
                "citation-range",
                "3.3",
            )
        refs = _citation_numbers(match)
        cited.update(refs)
        if absent := refs - numbers:
            missing.setdefault(line, set()).update(absent)
    for line, absent in missing.items():
        for number in sorted(absent):
            add(
                line,
                f"references: [{number}] is cited but has no entry in the list",
                "citation-no-entry",
                "3.3",
            )
    for number in sorted(numbers - cited):
        print(f"references: entry [{number}] is not cited", file=sys.stderr)
    return len(cited_numbers(_citation_text(section_lines)) & numbers)


def _count_author_year(
    entries: Sequence[str], section_text: str, body_text: str
) -> int:
    """Author-year mode: an entry is cited where its first surname and its
    year both occur; no cited-without-entry defect, since a surname in prose
    is no citation the checker can prove."""
    cited = 0
    for entry in entries:
        surname, year = first_surname(entry), year_of(entry)
        if surname is None or year is None:
            print(
                f"references: entry without a surname and year: {entry[:60]}",
                file=sys.stderr,
            )
            continue
        if mentions(section_text, surname) and mentions(section_text, year):
            cited += 1
        elif not (mentions(body_text, surname) and mentions(body_text, year)):
            print(f"references: entry {surname} ({year}) is not cited", file=sys.stderr)
    return cited


def _draft_body(
    lines: Sequence[str],
    heads: Sequence[tuple[str, int, int]],
    references_index: int | None,
) -> tuple[list[str], list[tuple[int, int]]]:
    body_end = (
        heads[references_index][1] - 1 if references_index is not None else len(lines)
    )
    appendix_ranges = [
        _block_of(heads, i, len(lines))
        for i, (text, _, _) in enumerate(heads)
        if _matches(text, "Appendix")
    ]
    body_lines = [
        ""
        if any(start <= number <= end for start, end in appendix_ranges)
        else clean(line)
        for number, line in enumerate(lines[:body_end], 1)
    ]
    return body_lines, appendix_ranges


def _references_index(heads: Sequence[tuple[str, int, int]]) -> int | None:
    return next(
        (i for i, (text, _, _) in enumerate(heads) if _matches(text, "References")),
        None,
    )


def _without_captions(lines: Sequence[str]) -> list[str]:
    """The lines with each caption blanked: a paragraph that is one image, whose
    text is its caption, and a `Figure N.`, `Table N:` or `Table:` label that opens
    a paragraph or follows an image, a table row, a heading or a thematic break. A
    caption ends at a blank line, at any of those, at a fence or at a list marker."""
    kept = list(lines)
    start = 0
    while start < len(lines):
        end = start
        while end < len(lines) and lines[end].strip():
            end += 1
        block = range(start, end)
        if IMAGE.fullmatch("\n".join(lines[start:end])):
            for index in block:
                kept[index] = ""
        opens, inside = True, False
        for index in block:
            line = lines[index]
            image = IMAGE.fullmatch(line) is not None
            if (
                image
                or line.lstrip().startswith("|")
                or HEADING.match(line)
                or THEMATIC_BREAK.fullmatch(line)
            ):
                opens, inside = True, False
            elif FENCE.match(line) or BULLET.match(line) or LIST_MARKER.match(line):
                opens, inside = False, False
            else:
                inside = inside or (opens and CAPTION.match(line) is not None)
                opens = False
            if image or inside:
                kept[index] = ""
        start = end + 1
    return kept


def _word_count(lines: Sequence[str]) -> int:
    """The words of cleaned lines, captions left out."""
    return len(" ".join(_without_captions(lines)).split())


def draft_word_count(lines: Sequence[str]) -> int:
    heads = _headings(lines)
    body_lines, _ = _draft_body(lines, heads, _references_index(heads))
    return _word_count(body_lines)


def _generated_line(lines: Sequence[str]) -> int | None:
    """The first line that marks the draft as generated: a front-matter key or
    a comment, in the front matter or in HTML."""
    head = [line.removeprefix("\ufeff") for line in lines[:GENERATED_WITHIN]]
    closed = any(line.rstrip() in ("---", "...") for line in lines[1:])
    # a blank line after `---` makes it a thematic break, as in Pandoc
    if closed and head[0].rstrip() == "---" and head[1].strip():
        for number, line in enumerate(head[1:], 2):
            if line.rstrip() in ("---", "..."):
                break
            if (key := GENERATED_KEY.match(line)) is not None:
                value = re.sub(r"(?:^|\s)#.*", "", key["value"]).strip().strip("\"'")
                marked = value.lower() not in NOT_GENERATED
            else:
                marked = line.lstrip().startswith("#") and bool(
                    GENERATED_NOTE.search(line)
                )
            if marked:
                return number
    text = "\n".join(head)
    start = 0
    while (start := text.find("<!--", start)) >= 0:
        end = text.find("-->", start)
        if end < 0:
            if not any("-->" in line for line in lines[GENERATED_WITHIN:]):
                break
            end = len(text)
        if note := GENERATED_NOTE.search(text, start, end):
            return text.count("\n", 0, note.start()) + 1
        start = end
    return None


def _abstract_index(heads: Sequence[tuple[str, int, int]], last: int) -> int | None:
    """The heading `Abstract`, unless the Introduction comes first. A title such
    as `Introduction to sleep` is no Introduction: a heading of that very name
    is taken before it, and a title holds the abstract in its own block."""
    names = [_norm(HEADING_ATTRIBUTE.sub("", text)) for text, _, _ in heads]
    if "abstract" not in names:
        return None
    index = names.index("abstract")
    if "introduction" in names:
        return index if index < names.index("introduction") else None
    for earlier, (text, _, _) in enumerate(heads[:index]):
        if _matches(text, "Introduction"):
            _, end = _block_of(heads, earlier, last)
            if end < heads[index][1]:
                return None
    return index


def _check_abstract(
    add: Adder,
    lines: Sequence[str],
    heads: Sequence[tuple[str, int, int]],
    index: int,
    abstract_words: int,
) -> None:
    """The abstract's block, ending no later than the Introduction; HTML comments
    and a paragraph of keywords are not its words."""
    start, end = _block_of(heads, index, len(lines))
    for later, number, _ in heads[index + 1 :]:
        if _matches(later, "Introduction"):
            end = min(end, number - 1)
            break
    prose = _without_comments([clean(line) for line in lines[start:end]])
    paragraphs = [
        paragraph
        for paragraph in re.split(r"\n(?:[ \t]*\n)+", prose.strip("\n"))
        if not KEYWORDS.match(paragraph)
    ]
    count = _word_count("\n\n".join(paragraphs).splitlines())
    if count > abstract_words:
        add(
            start,
            f"abstract: {count} words; the template asks for {abstract_words} or fewer",
            "abstract-words",
            "3.3",
        )


def _check_references(
    add: Adder,
    lines: Sequence[str],
    heads: Sequence[tuple[str, int, int]],
    references_index: int,
    body_lines: Sequence[str],
    review_section: str,
    references: tuple[int, int] | None,
) -> None:
    """The list's entries and citations. The review section's count is bounded,
    and a missing one a defect, only when the template sets `references`."""
    start, end = _block_of(heads, references_index, len(lines))
    reference_list = _reference_list(
        [clean(line) for line in lines[start:end]], start + 1
    )
    if reference_list is None:
        add(
            start,
            "references: the list holds HTML blocks the checker cannot read as entries; "
            "write one entry per paragraph or [n] line, or keep citeproc's csl-entry blocks",
            "references-unreadable",
            "5.1",
        )
    else:
        total = len(reference_list.entries)
        print(f"references: {total} entries in the list", file=sys.stderr)
        if words := _word_count(body_lines):
            print(
                f"references: {total} entries for {words} body words, "
                f"{1000 * total / words:.1f} per 1,000; published method papers typically "
                f"have {TYPICAL_REFERENCE_RATE} per 1,000, a typical rate and not a requirement",
                file=sys.stderr,
            )
    review_index = next(
        (i for i, (text, _, _) in enumerate(heads) if _matches(text, review_section)),
        None,
    )
    if review_index is None and references is not None:
        add(
            start,
            f"references: no `{review_section}` section to count citations in",
            "references-section",
            "5.1",
        )
        return
    if reference_list is None:
        return
    numbered, listed, entries = reference_list
    section_lines: list[str] = []
    if review_index is not None:
        r_start, r_end = _block_of(heads, review_index, len(lines))
        section_lines = [clean(line) for line in lines[r_start:r_end]]
    if listed and all(NUMBERED_ENTRY.match(line) for line in listed):
        _repeated_labels(add, numbered)
        cited = _count_numbered(add, body_lines, listed, section_lines)
    else:
        cited = _count_author_year(
            entries, " ".join(section_lines), " ".join(body_lines)
        )
    if review_index is None:
        print(
            f"references: no `{review_section}` section, so its citations were not counted",
            file=sys.stderr,
        )
        return
    citation_count = f"references: the {review_section} cites {cited} of the list's {len(entries)} entries"
    print(citation_count, file=sys.stderr)
    if references is not None and not references[0] <= cited <= references[1]:
        add(
            start,
            f"{citation_count}; the template asks for "
            f"{references[0]} to {references[1]}",
            "references-count",
            "5.1",
        )


class DraftInputError(ValueError):
    """A draft has an unsupported input format."""


def read_draft_text(path: Path) -> str:
    content = path.read_text(encoding="utf-8-sig")
    leading = content.lstrip()
    while comment := HTML_COMMENT.match(leading):
        leading = leading[comment.end() :].lstrip()
    if re.match(r"<!doctype\s+html\b|<html(?=\s|/?>)", leading, re.IGNORECASE):
        raise DraftInputError(
            "draft checker requires Markdown; this is an HTML document"
        )
    return content


def check_draft(
    path: Path,
    sections: Sequence[str],
    words: tuple[int, int] | None,
    references: tuple[int, int] | None,
    supervisor: str | None,
    review_section: str,
    abstract_words: int | None = 150,
    *,
    content: str | None = None,
) -> list[Defect]:
    lines = (read_draft_text(path) if content is None else content).splitlines()
    defects: list[Defect] = []

    def add(line: int, message: str, rule: str, item: str | None = None) -> None:
        defects.append(Defect(str(path), line, message, rule, item))

    if (marked := _generated_line(lines)) is not None:
        print(f"draft: marked as generated (line {marked})", file=sys.stderr)
    heads = _headings(lines)

    def block(index: int) -> tuple[int, int]:
        return _block_of(heads, index, len(lines))

    def find(prefix: str, from_index: int = 0) -> int | None:
        for index in range(from_index, len(heads)):
            if _matches(heads[index][0], prefix):
                return index
        return None

    position = 0
    previous = "the start"
    references_reported = False
    listed_abstract: str | None = None
    for name in sections:
        index = find(name, position)
        if index is None:
            add(
                heads[position - 1][1] if position else 1,
                f"sections: `{name}` not found after `{previous}`",
                "sections",
                "3.2",
            )
            references_reported |= _matches("References", name)
        else:
            if _matches("Abstract", name):
                listed_abstract = heads[index][0]
            position = index + 1
            previous = name
    references_index = find("references")
    body_lines, appendix_ranges = _draft_body(lines, heads, references_index)

    def in_appendix(number: int) -> bool:
        return any(start <= number <= end for start, end in appendix_ranges)

    intro = find("introduction")
    count = _word_count(body_lines)
    print(f"words: the body has {count} words", file=sys.stderr)
    if words is None:
        print("words: the length check is off", file=sys.stderr)
    elif not words[0] <= count <= words[1]:
        add(
            heads[intro][1] if intro is not None else 1,
            f"words: the body has {count} words; the template asks for {words[0]} to {words[1]}",
            "words",
            "13.5",
        )
    if abstract_words is not None:
        abstract_index = _abstract_index(heads, len(lines))
        if abstract_index is not None:
            _check_abstract(add, lines, heads, abstract_index, abstract_words)
        elif listed_abstract is not None:
            print(
                f"abstract: the length was not checked; `{listed_abstract}` is not "
                "read as the draft's abstract",
                file=sys.stderr,
            )
    if references_index is None:
        if not references_reported:
            add(
                appendix_ranges[0][0] if appendix_ranges else 1,
                "references: no `References` heading",
                "references-heading",
                "5.1",
            )
    else:
        _check_references(
            add,
            lines,
            heads,
            references_index,
            body_lines,
            review_section,
            references,
        )
    if intro is not None:
        start, end = block(intro)
        if not any(
            BULLET.match(line) and not THEMATIC_BREAK.fullmatch(line)
            for line in lines[start:end]
        ):
            add(
                start,
                "introduction: no bullet list of contributions",
                "contributions",
                "4.3",
            )
    if supervisor:
        consent_blocks = [
            block(i)
            for i, (text, number, _) in enumerate(heads)
            if "consent" in text.lower() and in_appendix(number)
        ]
        searched = consent_blocks or appendix_ranges
        heading_lines = {number for _, number, _ in heads}
        appendix_line = searched[0][0] if searched else 1
        supervision = None
        for start, end in searched:
            content = "\n".join(
                "" if n in heading_lines else clean(lines[n - 1])
                for n in range(start, end + 1)
            )
            supervision = _supervisor_name(content)
            if supervision is not None:
                appendix_line = start
                break
        if supervision is None:
            add(
                appendix_line,
                "appendix: no consent sentence saying the study is under the supervision of the instructor",
                "supervision",
                "12.3",
            )
        else:
            if not consent_blocks:
                print(
                    "supervision sentence found outside a consent-headed appendix",
                    file=sys.stderr,
                )
            if supervisor.lower() not in supervision.lower():
                add(
                    appendix_line,
                    f"appendix: the supervision sentence names {supervision!r}, not {supervisor!r}",
                    "supervisor-name",
                    "12.3",
                )
    return defects


def _supervisor_name(content: str) -> str | None:
    for paragraph in content.split("\n\n"):
        prose = " ".join(paragraph.split())
        if match := SUPERVISION.search(prose):
            remainder = prose[match.end() :]
            end = SENTENCE_END.search(remainder)
            limit = min(end.start(), 60) if end else 60
            return remainder[:limit].strip()
    return None


def _headings(lines: Sequence[str]) -> list[tuple[str, int, int]]:
    """(text, line number, level) of each heading outside fenced code."""
    heads = []
    fence = ""
    for number, raw in enumerate(lines, 1):
        marker = FENCE.match(raw)
        if fence:
            if (
                marker
                and marker.group(1).startswith(fence)
                and not marker.group(2).strip()
            ):
                fence = ""
            continue
        if marker:
            run, info = marker.groups()
            if run[0] == "~" or "`" not in info:
                fence = run
        elif heading := HEADING.match(clean(raw)):
            heads.append((heading.group(2), number, len(heading.group(1))))
    return heads


def _block_of(
    heads: Sequence[tuple[str, int, int]], index: int, last: int
) -> tuple[int, int]:
    """A section runs to the next heading at its own level or higher, so a
    `###` subheading stays inside its `##` section."""
    start, level = heads[index][1], heads[index][2]
    for _text, number, other_level in heads[index + 1 :]:
        if other_level <= level:
            return start, number - 1
    return start, last


def _heading_of(heads: Sequence[tuple[str, int, int]], line: int) -> str:
    text = "(no heading)"
    for heading, number, _ in heads:
        if number > line:
            break
        text = heading
    return text


def _blank(text: str, pattern: re.Pattern[str]) -> str:
    """The text with every match replaced by spaces, so offsets stay put."""
    return pattern.sub(lambda m: " " * len(m.group(0)), text)


def _window(
    text: str, starts: Sequence[int], ends: Sequence[int], start: int, end: int
) -> str:
    first = bisect_right(ends, start)
    last = bisect_left(ends, end, lo=first)
    left = starts[max(0, first - WINDOW)]
    right = ends[min(len(ends) - 1, last + WINDOW)]
    return " ".join(text[left:right].split())


class ScopeError(ValueError):
    """A `--numbers` scope that selects no section of the draft."""


class NumberSection(NamedTuple):
    heading: str
    part: str  # `body`, `appendices`, or empty for other text after References
    under_references: bool  # an appendix there is read only when the scope asks


def _section_level(
    lines: Sequence[str],
    heads: Sequence[tuple[str, int, int]],
    references: int | None,
    appendices: Sequence[tuple[int, int]],
) -> tuple[int, int | None]:
    """The level sections stand at, and the line of a bare title. The level is
    that of References, else the shallowest. A title is a first heading alone
    at the shallowest level, appendices aside; without References, sections
    then stand at the next level down. It is bare when no text follows it
    before the next heading; otherwise it names that text."""
    plain = [
        (number, depth)
        for _, number, depth in heads
        if not any(start <= number <= end for start, end in appendices)
    ]
    depths = sorted(depth for _, depth in plain)
    level = depths[0] if depths else min((d for _, _, d in heads), default=0)
    if references is not None:
        level = heads[references][2]
    if (
        not plain
        or plain[0] != heads[0][1:]
        or plain[0][1] != depths[0]
        or depths.count(depths[0]) > 1
        or (references is not None and plain[0][1] >= level)
    ):
        return level, None
    if references is None and len(depths) > 1:
        level = depths[1]
    title = heads[0][1]
    end = heads[1][1] - 1 if len(heads) > 1 else len(lines)
    if len(depths) == 1 or any(line.strip() for line in lines[title:end]):
        return level, None
    return level, title


def _number_sections(
    lines: Sequence[str], heads: Sequence[tuple[str, int, int]]
) -> tuple[list[NumberSection], dict[int, int]]:
    """The sections the number report can read, split into body and appendices
    as the word count splits them, and the section index of each line.

    A section is a heading at the section level or shallower. A deeper
    heading inside no section and an Appendix at another level start one too,
    so every line under a heading has an owner; the innermost wins.
    References itself has none, but an Appendix under it does."""
    references = _references_index(heads)
    _, appendices = _draft_body(lines, heads, references)
    skip = (0, -1)
    if references is not None:
        skip = _block_of(heads, references, len(lines))
    level, bare_title = _section_level(lines, heads, references, appendices)
    spans = [("(before the first heading)", 1, len(lines))]
    held = 0  # the last line inside a section so far
    for index, (text, number, depth) in enumerate(heads):
        if number == bare_title:
            continue
        nested = any(start < number <= end for start, end in appendices)
        if (
            depth <= level
            or number > held
            or (_matches(text, "Appendix") and not nested)
        ):
            start, end = _block_of(heads, index, len(lines))
            spans.append((text, start, end))
            held = max(held, end)
    owners = {
        number: index
        for index, (_, start, end) in enumerate(spans)
        for number in range(start, end + 1)
        if not skip[0] <= number <= skip[1]
        or any(skip[0] < first <= number <= last for first, last in appendices)
    }
    sections: list[NumberSection] = []
    renumbered: dict[int, int] = {}
    for number in sorted(owners):
        if owners[number] in renumbered or not lines[number - 1].strip():
            continue
        renumbered[owners[number]] = len(sections)
        part = "body" if references is None or number < skip[0] else ""
        if any(start <= number <= end for start, end in appendices):
            part = "appendices"
        sections.append(
            NumberSection(spans[owners[number]][0], part, skip[0] <= number <= skip[1])
        )
    return sections, {
        number: renumbered[index]
        for number, index in owners.items()
        if index in renumbered
    }


def _named_whole(sections: Sequence[NumberSection], scope: str) -> set[int]:
    """The sections whose heading holds a comma and is the whole scope."""
    target = _singular(_norm(scope))
    return {
        index
        for index, section in enumerate(sections)
        if "," in section.heading and _singular(_norm(section.heading)) == target
    }


def _covered_sections(sections: Sequence[NumberSection], scope: str) -> set[int]:
    if scope == "all":
        return {i for i, section in enumerate(sections) if not section.under_references}
    if "," in scope and (whole := _named_whole(sections, scope)):
        return whole
    keyword = scope in ("body", "appendices")
    names = [scope] if keyword else [n.strip() for n in scope.split(",") if n.strip()]
    covered: set[int] = set()
    for name in names or [scope]:
        matched = {
            index
            for index, section in enumerate(sections)
            if (section.part == name if keyword else _matches(section.heading, name))
        }
        if not matched:
            known = ", ".join(section.heading for section in sections) or "nothing"
            raise ScopeError(f"no section matches `{name}`; the report reads: {known}")
        covered |= matched
    return covered


def numbers_report(lines: Sequence[str], scope: str = "all") -> tuple[list[dict], dict]:
    """Money, percentages, counts, durations and repeated non-year integers.
    Group by first occurrence outside References. Show the heading, line and
    six words either side. Mask citations, inline code, dates, list markers
    and heading numbers before scanning. The second value is the coverage: the
    sections inside the scope with the occurrences reported in each, and the
    sections left out."""
    heads = _headings(lines)
    sections, section_of = _number_sections(lines, heads)
    covered = _covered_sections(sections, scope)
    groups: dict[str, list[dict]] = {}
    always: set[str] = set()

    for number, raw in enumerate(lines, 1):
        if section_of.get(number) not in covered:
            continue
        line = clean(raw)
        masked = line
        for pattern in (CITATION, INLINE_CODE, ISO_DATE, LIST_MARKER):
            masked = _blank(masked, pattern)
        heading = HEADING_NUMBER.match(masked)
        if heading is not None and not QUANTITY.match(masked, heading.start(1)):
            masked = (
                masked[: heading.start(1)]
                + " " * len(heading.group(1))
                + masked[heading.end(1) :]
            )
        hits: list[tuple[int, int, str]] = []  # recorded in line order, not by pattern
        for pattern, suffix in ((MONEY, ""), (PERCENT, "%")):
            for m in pattern.finditer(masked):
                digits = re.sub(r"[\s,%$]", "", m.group(0))
                value = ("$" if pattern is MONEY else "") + digits + suffix
                always.add(value)
                hits.append((m.start(), m.end(), value))
            masked = _blank(masked, pattern)
        quantity_starts: set[int] = set()
        for m in QUANTITY.finditer(masked):
            group = "sample" if m.group("sample") is not None else "count"
            start, end = m.span(group)
            token = m.group(group).lower()
            value = token.replace(",", "")
            if token[0].isalpha():
                value = str(
                    sum(NUMBER_WORDS[word] for word in token.replace("-", " ").split())
                )
            always.add(value)
            hits.append((start, end, value))
            quantity_starts.add(start)
        for m in INTEGER.finditer(masked):
            if m.start() in quantity_starts:
                continue
            digits = m.group(0).replace(",", "")
            if (
                "," not in m.group(0)
                and len(digits) == 4
                and NUMBERS_YEAR[0] <= int(digits) <= NUMBERS_YEAR[1]
            ):
                continue
            hits.append((m.start(), m.end(), digits))
        if not hits:
            continue
        starts: list[int] = []
        ends: list[int] = []
        for token in re.finditer(r"\S+", line):
            starts.append(token.start())
            ends.append(token.end())
        heading_text = _heading_of(heads, number)
        for start, end, value in sorted(hits):
            groups.setdefault(value, []).append(
                {
                    "heading": heading_text,
                    "line": number,
                    "text": _window(line, starts, ends, start, end),
                }
            )
    report: list[dict] = [
        {"value": value, "locations": locations}
        for value, locations in groups.items()
        if value in always or (len(value) >= 2 and len(locations) >= 2)
    ]
    counts = Counter(
        section_of[location["line"]]
        for group in report
        for location in group["locations"]
    )
    return report, {
        "covered": [
            {"section": section.heading, "count": counts[index]}
            for index, section in enumerate(sections)
            if index in covered
        ],
        "left_out": [
            section.heading
            for index, section in enumerate(sections)
            if index not in covered
        ],
    }


def render_numbers(report: Sequence[dict], coverage: dict) -> list[str]:
    if not report:
        return []
    covered = ", ".join(f"{s['section']} ({s['count']})" for s in coverage["covered"])
    left_out = ", ".join(coverage["left_out"]) or "none"
    out = [f"Covered: {covered}; left out: {left_out}"]
    for group in report:
        count = len(group["locations"])
        noun = "occurrence" if count == 1 else "occurrences"
        out.append(f"{group['value']}: {count} {noun}")
        out.extend(
            f"  {loc['heading']} (line {loc['line']}): {loc['text']}"
            for loc in group["locations"]
        )
    return out


def placeholders_report(lines: Sequence[str], list_heading: str | None) -> dict:
    """Every placeholder with its heading and line; with a list heading, the
    placeholders used outside that block and not listed in it, and the
    reverse."""
    heads = _headings(lines)
    listing: tuple[int, int] | None = None
    if list_heading is not None:
        for index, (text, _, _) in enumerate(heads):
            if _matches(text, list_heading):
                listing = _block_of(heads, index, len(lines))
                break
        if listing is None:
            print(
                f"placeholder list heading `{list_heading}` not found", file=sys.stderr
            )
    occurrences: list[dict] = []
    used: set[str] = set()
    listed: set[str] = set()
    for number, raw in enumerate(lines, 1):
        line = _blank(clean(raw), TASK_BOX)
        for m in PLACEHOLDER.finditer(line):
            occurrences.append(
                {
                    "text": m.group(0),
                    "heading": _heading_of(heads, number),
                    "line": number,
                }
            )
            in_listing = listing is not None and listing[0] <= number <= listing[1]
            (listed if in_listing else used).add(m.group(0))
    if list_heading is None:
        return {"placeholders": occurrences, "unlisted": [], "unused": []}
    return {
        "placeholders": occurrences,
        "unlisted": sorted(used - listed),
        "unused": sorted(listed - used),
    }


def render_placeholders(report: dict, listed: bool) -> list[str]:
    out = [
        f"{p['text']}: {p['heading']} (line {p['line']})"
        for p in report["placeholders"]
    ]
    if listed:
        out.append("used but not listed: " + (", ".join(report["unlisted"]) or "none"))
        out.append("listed but unused: " + (", ".join(report["unused"]) or "none"))
    return out


DEFAULT_SECTIONS = (
    "Abstract",
    "Introduction",
    "Related Work",
    "Method",
    "References",
    "Appendix",
)
DEFAULT_REVIEW_SECTION = "Related Work"
DRAFT_OPTIONS = {
    "--sections": None,
    "--words": "LOW-HIGH body words, or off",
    "--references": "LOW-HIGH; no bound without it",
    "--review-section": None,
    "--supervisor": None,
    "--abstract-words": "the most words, or off",
}
DRAFT_DEFAULTS = {
    "--sections": ", ".join(DEFAULT_SECTIONS),
    "--words": "3000-6000",
    "--review-section": DEFAULT_REVIEW_SECTION,
    "--abstract-words": "150",
}


def parse_range(text: str) -> tuple[int, int]:
    low, high = map(int, text.split("-", 1))
    if low > high:
        raise ValueError("LOW is above HIGH")
    return low, high


def parse_words(text: str) -> tuple[int, int] | None:
    """The body word bounds, or None for `off`."""
    return None if text == "off" else parse_range(text)


def parse_abstract_words(text: str) -> int | None:
    """The abstract's limit, or None for `off`."""
    if text == "off":
        return None
    if re.fullmatch(r"0*[1-9][0-9]*", text) is None:
        raise ValueError("--abstract-words takes a whole number of 1 or more, or off")
    return int(text)


def _blank_supervisor(args: argparse.Namespace) -> bool:
    return args.supervisor is not None and not args.supervisor.strip()


def draft_limits(
    args: argparse.Namespace, *, stored: bool = False
) -> tuple[tuple[int, int] | None, tuple[int, int] | None, int | None]:
    """Validate mechanics values for both a stored option set and a direct run."""
    try:
        words = None if args.words is None else parse_words(args.words)
        references = None if args.references is None else parse_range(args.references)
    except ValueError as exc:
        raise _OptionError(
            "--words takes LOW-HIGH or off, and --references takes LOW-HIGH"
            if stored
            else "--words and --references take two integers as LOW-HIGH, for example "
            "3000-6000, and --words also takes off"
        ) from exc
    abstract = (
        None
        if args.abstract_words is None
        else parse_abstract_words(args.abstract_words)
    )
    if _blank_supervisor(args):
        raise _OptionError("--supervisor needs a name")
    return words, references, abstract


def _option_name(option: str) -> str:
    return option.removeprefix("--").replace("-", "_")


def section_names(text: str) -> tuple[str, ...]:
    return tuple(name.strip() for name in text.split(",") if name.strip())


def add_draft_options(parser: argparse.ArgumentParser, *, stored: bool = False) -> None:
    """The `draft` options a review's `Checker:` line may carry. None is an
    option not given; `apply_draft_defaults` fills it in."""
    for option, help_text in DRAFT_OPTIONS.items():
        parser.add_argument(
            option, help=help_text, action=_StoredOption if stored else "store"
        )


def warn_ignored_draft_options(args: argparse.Namespace) -> None:
    """Name explicitly supplied mechanics options that a report will ignore."""
    ignored = [
        option
        for option in DRAFT_OPTIONS
        if getattr(args, _option_name(option)) is not None
    ]
    if ignored:
        print(
            f"draft: report ignores mechanics options: {', '.join(ignored)}",
            file=sys.stderr,
        )


def apply_draft_defaults(args: argparse.Namespace) -> list[str]:
    """Fill in each option not given and return the defaults to announce. The abstract's limit
    is a default only for a section list that names Abstract, else `off`."""
    applied = []
    for option, value in DRAFT_DEFAULTS.items():
        name = _option_name(option)
        if getattr(args, name) is not None:
            continue
        if option == "--abstract-words" and not any(
            _matches("Abstract", section) for section in section_names(args.sections)
        ):
            args.abstract_words = "off"
        else:
            setattr(args, name, value)
            applied.append(f"{option} {value}")
    return applied


def discard(line: int, message: str, rule: str, item: str | None = None) -> None:
    """An Adder for the reports, which judge nothing."""


def frontier_report(lines: Sequence[str], items: dict[str, Item]) -> dict:
    sections = sections_of(lines)
    spans = {name: (start, end) for name, start, end in sections}
    tree = {item_id for item_id, item in items.items() if item.scope == "design-tree"}
    ordered = sorted(tree, key=item_key)
    status = {}
    agent = set()
    for _, heading, body in blocks_of(discard, lines, *spans.get("Decisions", (0, 0))):
        match = ENTRY.match("### " + heading)
        if not match or match[1] not in tree:
            continue
        values = labelled_lines(
            discard,
            body,
            ENTRY_LINES,
            heading,
            ("entry-extra-line", "entry-lines"),
            match[1],
        )
        value = values.get("Status", (0, ""))[1]
        if value in STATUSES:
            status[match[1]] = value
        if values.get("Source", (0, ""))[1].startswith("agent run"):
            agent.add(match[1])
    partials: dict[str, list[dict[str, str]]] = {}
    start, end = spans.get("Open items", (0, 0))
    for line in lines[start:end]:
        numbered = OPEN_LINE.match(clean(line))
        if (
            numbered
            and (partial := partial_answer(numbered[1], tree))
            and partial[1] not in status
        ):
            partials.setdefault(partial[1], []).append(
                {"confirmed": partial[2], "source": partial[3], "gap": partial[4]}
            )
    counts = {s: list(status.values()).count(s) for s in STATUSES}
    counts.update(partial=len(partials), none=len(tree) - len(status) - len(partials))
    frontier = []
    waiting = []
    header = header_defects(discard, header_of(lines, sections))
    frozen = header and header[1].startswith("frozen")
    fixed = {
        item_id
        for item_id, entry_status in status.items()
        if entry_status != "provisional"
    } - agent
    open_items = (tree - status.keys()) | agent
    for item_id in ordered:
        item = items[item_id]
        if frozen or item_id not in open_items:
            continue
        waits = [d for d in ordered if d in item.depends and d not in status]
        if item_id != "1.1" and "1.1" in open_items and "1.1" not in waits:
            waits.insert(0, "1.1")
        if waits:
            waiting.append({"item": item_id, "waits_for": waits})
            continue
        unchanged = [
            d
            for d in ordered
            if d in fixed and (d in item.depends or item_id in items[d].depends)
        ]
        records = partials.get(item_id, [])
        latest = (
            records[-1] if records else {"confirmed": None, "source": None, "gap": None}
        )
        question: dict[str, object] = {
            "item": item_id,
            "unchanged": unchanged,
            **latest,
        }
        if len(records) > 1:
            question["partials"] = records
        frontier.append(question)
    return {"counts": counts, "frontier": frontier, "waiting": waiting}


def render_frontier(report: dict) -> list[str]:
    c = report["counts"]
    plural = "" if c["partial"] == 1 else "s"
    out = [
        f"Entries: {c['settled']} settled, {c['pilot settles']} pilot settles, {c['provisional']} provisional; {c['partial']} partial answer{plural}; {c['none']} without an entry.",
        "Frontier: " + (", ".join(q["item"] for q in report["frontier"]) or "none"),
    ]
    for number, q in enumerate(report["frontier"], 1):
        question = f"Q{number} (item {q['item']})"
        if q["confirmed"]:
            records = q.get("partials", [q])
            confirmed = " ".join(
                f"{record['confirmed']} ({record['source']})." for record in records
            )
            gaps = "; ".join(record["gap"] for record in records)
            question += (
                f", partial answer. Confirmed: {confirmed} Ask only: {gaps}".rstrip(".")
            )
        ids = q["unchanged"]
        unchanged = "none"
        if len(ids) == 1:
            unchanged = "item " + ids[0]
        elif ids:
            unchanged = "items " + ", ".join(ids[:-1]) + " and " + ids[-1]
        out.append(f"{question}. Unchanged by this answer: {unchanged}.")
    out.append(
        "Waiting: "
        + (
            ", ".join(
                f"{w['item']} (for {', '.join(w['waits_for'])})"
                for w in report["waiting"]
            )
            or "none"
        )
    )
    return out


def unwrapped(body: Iterable[tuple[int, str]]) -> list[tuple[int, str]]:
    """A block's dash lines, each with the undashed lines it wraps onto."""
    out: list[tuple[int, str]] = []
    for number, line in body:
        if line.startswith("- "):
            out.append((number, line))
        elif out and line.strip():
            out[-1] = (out[-1][0], f"{out[-1][1]} {line.strip()}")
    return out


def data_value(body: Iterable[tuple[int, str]]) -> str | None:
    """The value of a block's Data line, or None without one."""
    label = "- Data:"
    values = [
        line[len(label) :].strip()
        for _, line in unwrapped(body)
        if line.startswith(label)
    ]
    return values[-1] or None if values else None


def current_report(lines: Sequence[str], items: dict[str, Item]) -> dict:
    """Each item's decision as it stands, and the entries and amendments that no
    item takes, or that may name an item they are not read for."""
    tree = {item_id for item_id, item in items.items() if item.scope == "design-tree"}
    sections = sections_of(lines)
    rows: dict[str, dict] = {}
    unplaced = []
    first = sections[0][1] - 1 if sections else len(lines)
    for name, start, end in [("", 0, first), *sections]:
        if name in ("Decisions", "Amendments"):
            continue
        unplaced += [
            {"line": number, "heading": heading, "data": data_value(body)}
            for number, heading, body in blocks_of(discard, lines, start, end)
            if BLOCK_HEADING.match(heading)
        ]
    for name, start, end in sections:
        if name != "Decisions":
            continue
        for number, heading, body in blocks_of(discard, lines, start, end):
            match = ENTRY.match("### " + heading)
            if match is None:
                data = data_value(body)
                unplaced.append({"line": number, "heading": heading, "data": data})
                continue
            values = labelled_lines(
                discard,
                unwrapped(body),
                ENTRY_LINES,
                heading,
                ("entry-extra-line", "entry-lines"),
                match[1],
            )
            rows[match[1]] = {
                "item": match[1],
                "decision": values.get("Decision", (0, ""))[1],
                "status": values.get("Status", (0, ""))[1],
                "set_by": {
                    "kind": "entry",
                    "line": number,
                    "date": None,
                    "title": None,
                },
                "earlier": [],
                "data": None,
            }
    placeable = tree | rows.keys()
    for name, start, end in sections:
        if name != "Amendments":
            continue
        for number, heading, body in blocks_of(discard, lines, start, end):
            day, named, title = amendment_items(heading) or ("", (), "")
            values = labelled_lines(
                discard,
                unwrapped(body),
                AMENDMENT_LINES,
                heading,
                ("amendment-extra-line", "amendment-lines"),
                None,
            )
            data = data_value(body)
            if (
                not named
                or not placeable.issuperset(named)
                or LIST_MAY_GO_ON.match(title)
            ):
                unplaced.append({"line": number, "heading": heading, "data": data})
            for item_id in placeable.intersection(named):
                earlier = []
                if item_id in rows and rows[item_id]["set_by"]["kind"] == "amendment":
                    last = rows[item_id]["set_by"]
                    earlier = [
                        *rows[item_id]["earlier"],
                        {
                            "date": last["date"],
                            "line": last["line"],
                            "data": rows[item_id]["data"],
                        },
                    ]
                rows[item_id] = {
                    "item": item_id,
                    "decision": values.get("New decision", (0, ""))[1],
                    "status": "amended",
                    "set_by": {
                        "kind": "amendment",
                        "line": number,
                        "date": day,
                        "title": title,
                    },
                    "earlier": earlier,
                    "data": data,
                }
    return {
        "current": [rows[item_id] for item_id in sorted(rows, key=item_key)],
        "unplaced": sorted(unplaced, key=lambda block: block["line"]),
    }


def render_current(report: dict) -> list[str]:
    def data(row: dict) -> str:
        return f"; data: {row['data']}" if row["data"] else ""

    out = []
    for row in report["current"]:
        out.append(f"{row['item']}: {row['decision'] or '(none stated)'}")
        by = row["set_by"]
        source, status = "the entry", ""
        if by["kind"] == "amendment":
            source = f"the amendment of {by['date']}, {by['title']}"
        elif row["status"] not in ("", "settled"):
            status = f"; {row['status']}"
        out.append(f"  set by {source} (line {by['line']}){status}{data(row)}")
        if row["earlier"]:
            earlier = (
                f"{e['date']} (line {e['line']}{data(e)})" for e in row["earlier"]
            )
            out.append("  earlier: " + "; ".join(earlier))
    if report["unplaced"]:
        out.append("Unplaced entries and amendments:")
        out += [
            f"  line {u['line']}: {u['heading']}{data(u)}" for u in report["unplaced"]
        ]
    return out or ["No current decisions."]


def run_current(
    path: Path, lines: Sequence[str], items: dict[str, Item], *, as_json: bool
) -> int:
    current = current_report(lines, items)
    if not current["current"] and not current["unplaced"]:
        sections = sections_of(lines)
        names = [name for name, _, _ in sections if name in BRIEF_SECTIONS]
        if _checklist_version(header_of(lines, sections)) is None and names != list(
            BRIEF_SECTIONS
        ):
            print(f"{path}: not a design brief", file=sys.stderr)
            return 2
    print(
        json.dumps(current, indent=2, ensure_ascii=False)
        if as_json
        else "\n".join(render_current(current))
    )
    return 0


class SeveralBriefs(ValueError):  # noqa: N818 - an outcome locate reports
    """The project holds several briefs and none was named."""

    def __init__(self, briefs: Sequence[str]) -> None:
        super().__init__("\n".join(["several design briefs; name one:", *briefs]))
        self.briefs = list(briefs)


class NoBrief(ValueError):  # noqa: N818 - an outcome locate reports
    """No file exists at the brief's path that was named."""

    def __init__(self, path: str) -> None:
        super().__init__(f"No design brief at {path}.")
        self.path = path


def _git(directory: Path, *args: str) -> bytes | None:
    """git's output, or None outside a work tree or without git."""
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), *args], capture_output=True, check=False
        )
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


def project_root(cwd: Path) -> Path:
    top = _git(cwd, "rev-parse", "--show-toplevel")
    return Path(os.fsdecode(top.rstrip(b"\r\n"))) if top else cwd


def _relative(path: Path, start: Path) -> str:
    return Path(os.path.relpath(path, start)).as_posix()


def _brief_header(path: Path) -> list[str]:
    """The lines before the first section; none when the file cannot be read."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    return header_of(lines, sections_of(lines))


def _brief_files(root: Path) -> list[Path]:
    """Every file under `root` with a brief's name, relative to it and sorted."""
    # -z: git quotes and escapes a non-ASCII path without it
    listed = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if listed is not None:
        names = {Path(os.fsdecode(name)) for name in listed.split(b"\0") if name}
    else:
        names = set()
        for folder, folders, files in os.walk(root):
            folders[:] = [
                name
                for name in folders
                if not name.startswith(".") and name != "node_modules"
            ]
            if BRIEF_NAME in files:
                names.add((Path(folder) / BRIEF_NAME).relative_to(root))
    return sorted(
        name
        for name in names
        # a tracked file may be deleted from the work tree
        if name.name == BRIEF_NAME and os.path.lexists(root / name)
    )


def _is_brief(path: Path) -> bool:
    return _checklist_version(_brief_header(path)) is not None


def find_briefs(root: Path) -> list[Path]:
    """Every brief under `root`, relative to it and sorted."""
    return [name for name in _brief_files(root) if _is_brief(root / name)]


def _recorded_draft(root: Path, brief: str, recorded: str) -> str:
    """The draft a brief's `Draft:` line names, relative to `root`. The line is
    relative to `root`, but a brief in a project nested below it may have been
    written relative to that project: where the draft exists decides."""
    folders = (root, *(root / folder for folder in Path(brief).parents))
    drafts = [folder / _same_path(recorded) for folder in folders]
    # Path.is_file raises on a name too long for a file
    found = (path for path in drafts if os.path.isfile(path))  # noqa: PTH113
    draft = next(found, drafts[0])
    return _relative(draft, root)


def study_paths(
    root: Path, named: str | None, *, new: bool = False, default: str = DEFAULT_FOLDER
) -> dict[str, str]:
    """The paths of one study's files, relative to `root`, as `named` and
    `default`, the folder of a project with no brief, are."""
    if named is None:
        briefs = [path.as_posix() for path in find_briefs(root)]
        if len(briefs) > 1:
            raise SeveralBriefs(briefs)
        brief = briefs[0] if briefs else posixpath.join(default, BRIEF_NAME)
    else:
        brief = posixpath.normpath(named)
        if posixpath.basename(brief) != BRIEF_NAME:
            raise ValueError(f"a brief's file name is {BRIEF_NAME}")
        if not new and not (root / brief).is_file():
            raise NoBrief(brief)
    folder = posixpath.dirname(brief)
    draft = next(
        (
            _recorded_draft(root, brief, line.partition(":")[2])
            for line in _brief_header(root / brief)
            if HEADER_DRAFT.match(line)
        ),
        posixpath.join(folder, "draft.md"),
    )
    return {
        "brief": brief,
        "review": posixpath.join(folder, "review.md"),
        "ethics-review": posixpath.join(folder, "ethics-review.md"),
        "notes": posixpath.join(folder, "notes"),
        "draft": draft,
    }


def locate(cwd: Path, named: str | None = None, *, new: bool = False) -> dict[str, str]:
    """`study_paths` for the project `cwd` is in, every path relative to `cwd`.
    A search says on stderr which files of a brief's name it skipped."""
    root = project_root(cwd)

    def here(path: str) -> str:
        return _relative(root / path, cwd)

    for name in _brief_files(root) if named is None else ():
        if not _is_brief(root / name):
            print(
                f"{here(name.as_posix())}: skipped, no readable "
                "`Checklist: experiment-proposal <version>` line",
                file=sys.stderr,
            )
    # a project in a subfolder of a larger repository keeps its own proposal/
    own = cwd / DEFAULT_FOLDER
    try:
        paths = study_paths(
            root,
            None if named is None else _relative(cwd / named, root),
            new=new,
            default=_relative(own, root) if own.is_dir() else DEFAULT_FOLDER,
        )
    except SeveralBriefs as error:
        raise SeveralBriefs([here(path) for path in error.briefs]) from None
    except NoBrief as error:
        raise NoBrief(here(error.path)) from None
    return {key: here(path) for key, path in paths.items()}


def shell_path(path: str) -> str:
    """Format a path for one labeled line of locate --shell."""
    try:
        _require_single_line(path)
    except _OptionError:
        raise ValueError(
            "locate --shell needs a path on one line without NUL"
        ) from None
    return _quote_path(path)


def _locate_report(
    named: str | None, *, new: bool, shell: bool
) -> tuple[dict[str, str], bool]:
    """Prepare all paths before printing anything, even on an ambiguous lookup."""
    try:
        paths = locate(Path.cwd(), named, new=new)
    except SeveralBriefs as error:
        if shell:
            raise SeveralBriefs([shell_path(path) for path in error.briefs]) from None
        raise
    missing = not Path(paths["brief"]).is_file()
    if shell:
        paths["judged"] = posixpath.join(paths["notes"], "lit-search-judged.txt")
        paths = {key: shell_path(path) for key, path in paths.items()}
    return paths, missing


def run_locate(
    named: str | None, *, new: bool, as_json: bool, shell: bool = False
) -> int:
    try:
        if as_json and shell:
            raise ValueError("--json and --shell cannot be used together")
        paths, missing = _locate_report(named, new=new, shell=shell)
    except SeveralBriefs as error:
        several = {"several": error.briefs}
        print(json.dumps(several, indent=2, ensure_ascii=False) if as_json else error)
        return 3
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    except OSError as error:
        print(f"{named or '.'}: cannot read: {error.strerror}", file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps(paths, indent=2, ensure_ascii=False))
        return 0
    for key, path in paths.items():
        print(f"{key}: {path}{' (new)' if missing and key == 'brief' else ''}")
    return 0


def utf8_output() -> None:
    """Print UTF-8 whatever the platform chose: a Windows pipe is cp1252, which
    cannot encode every character a brief or a draft holds."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors=stream.errors)


def _check_draft_flags(
    parser: argparse.ArgumentParser, args: argparse.Namespace
) -> None:
    if args.placeholder_list is not None and not args.placeholders:
        parser.error("--placeholder-list needs --placeholders")
    if args.scope is not None and not args.numbers:
        parser.error("--scope needs --numbers")
    if _blank_supervisor(args):
        parser.error("--supervisor needs a name; leave it out without a supervisor")
    report = args.numbers or args.placeholders or args.word_count
    if report and (
        args.from_review
        or args.emit_checker
        or args.no_supervisor
        or args.no_references
    ):
        parser.error(
            "--from-review, --emit-checker, --no-supervisor and --no-references cannot be used with draft reports"
        )
    for name in ("supervisor", "references"):
        if getattr(args, f"no_{name}"):
            if args.from_review is None:
                parser.error(f"--no-{name} needs --from-review")
            if getattr(args, name) is not None:
                parser.error(f"--no-{name} conflicts with --{name}")


def _carry_into_draft(args: argparse.Namespace, options: argparse.Namespace) -> None:
    for name, value in vars(options).items():
        if getattr(args, name) is None and not getattr(args, f"no_{name}", False):
            setattr(args, name, value)


def _run_draft_mechanics(
    parser: argparse.ArgumentParser, args: argparse.Namespace, path: Path, content: str
) -> list[Defect]:
    applied = apply_draft_defaults(args)
    if applied:
        print(f"defaults applied: {'; '.join(applied)}", file=sys.stderr)
    try:
        words, references, abstract_words = draft_limits(args)
        emitted = format_checker_line(args) if args.emit_checker else None
    except ValueError as error:
        parser.error(str(error))
    defects = check_draft(
        path,
        section_names(args.sections),
        words,
        references,
        args.supervisor,
        args.review_section,
        abstract_words,
        content=content,
    )
    if emitted is not None:
        print(emitted, file=sys.stderr)
    return defects


def main(argv: Sequence[str] | None = None) -> int:
    # The script runs standalone on whatever python3 the user has, below the repo floor.
    if sys.version_info < (3, 11):  # noqa: UP036
        print("check_proposal.py needs Python 3.11 or later", file=sys.stderr)
        return 2
    utf8_output()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--json", action="store_true", help="print the defects as a JSON list"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    finder = commands.add_parser("locate")
    finder.add_argument(
        "path", nargs="?", help=f"the path of a brief, a file named {BRIEF_NAME}"
    )
    finder.add_argument(
        "--new", action="store_true", help="accept a path with no brief yet"
    )
    finder.add_argument(
        "--shell", action="store_true", help="print complete POSIX shell tokens"
    )
    commands.add_parser("frontier").add_argument("path")
    brief = commands.add_parser("brief")
    brief.add_argument("path")
    brief.add_argument(
        "--current",
        action="store_true",
        help="report each item's current decision and where it was set; judges nothing",
    )
    commands.add_parser("review-options").add_argument("path", type=Path)
    review = commands.add_parser("review")
    review.add_argument("path")
    review.add_argument(
        "--draft", type=Path, help="check current-pass evidence against the draft"
    )
    draft = commands.add_parser("draft")
    draft.add_argument("path")
    add_draft_options(draft)
    draft.add_argument(
        "--from-review",
        type=Path,
        help="apply the review's stored draft options before explicit changes",
    )
    draft.add_argument(
        "--emit-checker",
        action="store_true",
        help="write the applied Checker line to stderr",
    )
    draft.add_argument(
        "--no-supervisor", action="store_true", help="clear a carried supervisor"
    )
    draft.add_argument(
        "--no-references", action="store_true", help="clear carried reference bounds"
    )
    reports = draft.add_mutually_exclusive_group()
    reports.add_argument(
        "--numbers",
        action="store_true",
        help="report repeated numbers and every stated count and duration; judges nothing",
    )
    reports.add_argument(
        "--word-count",
        action="store_true",
        help="report the body word count; judges nothing",
    )
    reports.add_argument(
        "--placeholders",
        action="store_true",
        help="report placeholders; judges nothing",
    )
    draft.add_argument(
        "--placeholder-list", help="the heading of the draft's own placeholder list"
    )
    # not in add_draft_options: it never rides a review's `Checker:` line
    draft.add_argument(
        "--scope",
        help='what --numbers reads: all (default), body, appendices or "<Section>, <Section>"',
    )
    hand_off = commands.add_parser("handoff")
    hand_off.add_argument("stage", choices=STAGES)
    hand_off.add_argument("target", nargs="?", help="the draft's path, for defend")
    hand_off.add_argument(
        "--host", choices=("claude", "codex"), help="override host detection"
    )
    hand_off.add_argument(
        "--style",
        help=f"the citation style for citation-check, for defend (default: {DEFAULT_STYLE})",
    )
    args = parser.parse_args(argv)
    if args.command == "draft":
        _check_draft_flags(parser, args)
    if args.command == "review-options" or (
        args.command == "draft" and args.from_review
    ):
        source = args.path if args.command == "review-options" else args.from_review
        try:
            options = read_carried_options(source)
        except (OSError, ValueError) as error:
            print(f"{source}: cannot read review options: {error}", file=sys.stderr)
            return 2
        if args.command == "review-options":
            print_review_options(options, args.json)
            return 0
        if options is not None:
            _carry_into_draft(args, options)
    if args.command == "locate":
        if args.new and args.path is None:
            parser.error("--new needs a path")
        return run_locate(args.path, new=args.new, as_json=args.json, shell=args.shell)
    if args.command == "handoff":
        if args.style is not None and args.stage != "defend":
            parser.error("--style needs the defend stage")
        in_codex = os.environ.get("CODEX_THREAD_ID") and not os.environ.get(
            "CLAUDECODE"
        )
        host = args.host or ("codex" if in_codex else "claude")
        lines = handoff_lines(
            args.stage,
            args.target,
            *claude_config(),
            Path.cwd(),
            host=host,
            style=DEFAULT_STYLE if args.style is None else args.style,
        )
        print(
            json.dumps({"handoff": lines}, indent=2) if args.json else "\n".join(lines)
        )
        return 0
    path = Path(args.path)
    try:
        content = (
            read_draft_text(path)
            if args.command == "draft"
            else path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, DraftInputError) as error:
        print(f"{path}: cannot read: {error}", file=sys.stderr)
        return 2
    try:
        items = read_checklist() if args.command != "draft" else {}
    except (OSError, ValueError) as error:
        print(
            f"{CHECKLIST}: the plugin's checklist is unreadable: {error}",
            file=sys.stderr,
        )
        return 2
    if args.command == "frontier":
        frontier = frontier_report(content.splitlines(), items)
        print(
            json.dumps(frontier, indent=2)
            if args.json
            else "\n".join(render_frontier(frontier))
        )
        return 0
    if args.command == "brief" and args.current:
        return run_current(path, content.splitlines(), items, as_json=args.json)
    if args.command == "brief":
        try:
            defects = check_brief(path, items)
        except ManifestError as error:
            print(error, file=sys.stderr)
            return 2
    elif args.command == "review":
        try:
            draft_text = read_draft_text(args.draft) if args.draft is not None else None
        except (OSError, UnicodeDecodeError, DraftInputError) as error:
            print(f"{args.draft}: cannot read: {error}", file=sys.stderr)
            return 2
        try:
            defects = check_review(path, items, draft=draft_text)
        except ManifestError as error:
            print(error, file=sys.stderr)
            return 2
    elif args.numbers or args.placeholders or args.word_count:
        warn_ignored_draft_options(args)
        lines = content.splitlines()
        if args.numbers:
            try:
                numbers, coverage = numbers_report(
                    lines, "all" if args.scope is None else args.scope
                )
            except ScopeError as error:
                parser.error(f"--scope: {error}")
            text = (
                json.dumps(
                    {"numbers": numbers, "coverage": coverage},
                    indent=2,
                    ensure_ascii=False,
                )
                if args.json
                else "\n".join(render_numbers(numbers, coverage))
            )
        elif args.word_count:
            count = draft_word_count(lines)
            text = (
                json.dumps({"word_count": count})
                if args.json
                else f"Body word count: {count}"
            )
        else:
            report = placeholders_report(lines, args.placeholder_list)
            text = (
                json.dumps(report, indent=2, ensure_ascii=False)
                if args.json
                else "\n".join(
                    render_placeholders(report, args.placeholder_list is not None)
                )
            )
        if text:
            print(text)
        return 0
    else:
        defects = _run_draft_mechanics(parser, args, path, content)
    if args.json:
        print(json.dumps([asdict(d) for d in defects], indent=2))
    else:
        for defect in defects:
            print(defect.render())
    return 1 if defects else 0


if __name__ == "__main__":
    raise SystemExit(main())
