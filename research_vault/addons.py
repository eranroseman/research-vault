"""The Zotero add-on declaration doctor reads."""

import json
import re
import zipfile
import zlib
from importlib import resources
from pathlib import Path
from typing import NamedTuple

NEEDS = ("required", "recommended", "optional", "excluded")
_CELL = r"\|\s*(?P<{name}>[^|]*?)\s*"
_ADDON_ROW = re.compile(
    "^"
    + "".join(
        _CELL.format(name=name)
        for name in ("name", "id", "need", "min", "prefix", "workflows")
    )
    + r"\|$"
)
_SETTING_ROW = re.compile(
    "^"
    + "".join(_CELL.format(name=name) for name in ("addon", "pref", "accepted"))
    + r"\|$"
)
_LITERAL = re.compile(r'^(?:true|false|-?\d+|"(?:[^"\\]|\\.)*"|unset|set)$')
# A header is recognised by the whole row, so a data row is never dropped
# for sharing a first cell with it.
_ADDON_HEADER = (
    "Add-on",
    "Add-on id",
    "Need",
    "Minimum version",
    "Key prefix",
    "Workflows",
)
_SETTING_HEADER = ("Add-on", "Preference", "Accepted")
_ACCEPTED_LITERAL = re.compile(r"`([^`]+)`")
_NONE = "—"
# prefs.js writes `user_pref(...);`; an .xpi's shipped defaults write
# `pref(...)`, Better BibTeX 9.0.68's without the semicolon, ZotMoov
# 1.2.32's in single quotes.
_PREF = re.compile(
    r"""^(?:user_)?pref\(\s*(?P<quote>["'])(?P<name>(?:(?!(?P=quote)).)+)(?P=quote)"""
    r"""\s*,\s*(?P<value>.+?)\)\s*;?\s*$"""
)
# The JavaScript a preference file holds, as far as finding where a statement
# ends needs it: a quote that opens no string on its line is a `quote`, with the
# text `behind` it (the rest of the line, and of any `/* ... */` opened there),
# and a `/*` nothing closes is `unclosed` to the end of its own line.
_TOKEN = re.compile(
    r"""(?P<comment>//[^\n]*|/\*.*?\*/)|(?P<unclosed>/\*[^\n]*)"""
    r"""|(?P<string>"[^"\\\n]*(?:\\.[^"\\\n]*)*"|'[^'\\\n]*(?:\\.[^'\\\n]*)*')"""
    r"""|(?P<call>(?:user_)?pref\s*\()"""
    r"""|(?P<word>[\w$.]+)"""
    r"""|(?P<open>\()|(?P<close>\)(?P<end>[^\S\n]*;)?)|(?P<stop>;)|(?P<line>\n)"""
    r"""|(?P<quote>["'](?P<behind>(?:[^\n]*?/\*.*?\*/)*[^\n]*))|(?P<other>.)""",
    re.DOTALL,
)


class Addon(NamedTuple):
    name: str
    addon_id: str
    need: str
    min_version: str | None
    key_prefix: str | None
    workflows: str


class Setting(NamedTuple):
    addon: str
    pref: str
    accepted: tuple[str, ...]


class Declaration(NamedTuple):
    addons: list[Addon]
    settings: list[Setting]

    @property
    def by_id(self) -> dict[str, Addon]:
        return {addon.addon_id: addon for addon in self.addons}

    def settings_for(self, addon_id: str) -> list[Setting]:
        name = self.by_id[addon_id].name
        return [setting for setting in self.settings if setting.addon == name]


def _code(cell: str) -> str | None:
    """A backticked cell's text; `—` or empty is None; anything else is a grammar fault."""
    if cell in {"", _NONE}:
        return None
    if cell.startswith("`") and cell.endswith("`") and len(cell) > 2:
        return cell[1:-1]
    raise ValueError(f"zotero-addons.md: unreadable row cell {cell!r}")


def _addon_row(line: str) -> Addon | None:
    """One add-ons row, None for the header row; a row it cannot read raises."""
    match = _ADDON_ROW.match(line)
    if match is None:
        raise ValueError(f"zotero-addons.md: unreadable row {line!r}")
    if match.groups() == _ADDON_HEADER:
        return None
    need = match.group("need")
    if need not in NEEDS:
        raise ValueError(f"zotero-addons.md: unreadable row {line!r} (need {need!r})")
    addon_id = _code(match.group("id"))
    if not addon_id:
        raise ValueError(f"zotero-addons.md: unreadable row {line!r} (no id)")
    minimum = match.group("min")
    return Addon(
        match.group("name"),
        addon_id,
        need,
        None if minimum in {"", _NONE} else minimum,
        _code(match.group("prefix")),
        match.group("workflows"),
    )


def _setting_row(line: str) -> Setting | None:
    """One declared-settings row, None for the header row; a row it cannot read raises."""
    match = _SETTING_ROW.match(line)
    if match is None:
        raise ValueError(f"zotero-addons.md: unreadable row {line!r}")
    if match.groups() == _SETTING_HEADER:
        return None
    pref = _code(match.group("pref"))
    if not pref:
        raise ValueError(f"zotero-addons.md: unreadable row {line!r} (no preference)")
    # Split on the backticks, not on ", ": a literal may itself hold ", ".
    cell = match.group("accepted")
    accepted = tuple(_ACCEPTED_LITERAL.findall(cell))
    if (
        not accepted
        or _ACCEPTED_LITERAL.sub("", cell).replace(",", "").strip()
        or any(_LITERAL.match(literal) is None for literal in accepted)
    ):
        raise ValueError(
            f"zotero-addons.md: unreadable row {line!r} (accepted literals)"
        )
    return Setting(match.group("addon"), pref, accepted)


def declared() -> Declaration:
    """The packaged declaration. Packaged beside the code, so a file that will
    not decode is a broken install, not a vault fault (an ``OSError`` for a
    file that cannot be opened at all passes through as itself);
    ``doctor._plugins_probe`` turns either into one ``plugins`` row.
    """
    declaration = resources.files("research_vault").joinpath(
        "templates/zotero-addons.md"
    )
    try:
        text = declaration.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"zotero-addons.md: not UTF-8: {error}") from error
    return parse(text)


def parse(text: str) -> Declaration:
    """The two tables of `text`.

    Every `|` line under either header must parse, or this raises
    ``ValueError``: a typo must never delete a check silently. No two add-ons
    share an id or a name, and a settings row must name an add-on of the first
    table.
    """
    addons: list[Addon] = []
    settings: list[Setting] = []
    table = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("### "):
            table = line[4:].strip().lower()
            continue
        # GFM's outer pipes are optional, so any line holding one is a row: a
        # row that lost its leading pipe raises rather than vanishing.
        if "|" not in line or set(line) <= {"|", "-", " "}:
            continue
        if table == "add-ons":
            addon = _addon_row(line)
            if addon is not None:
                addons.append(addon)
        elif table == "declared settings":
            setting = _setting_row(line)
            if setting is not None:
                settings.append(setting)
        else:
            raise ValueError(
                f"zotero-addons.md: a table row outside a known table: {line!r}"
            )
    for field in ("name", "addon_id"):
        values = [getattr(addon, field) for addon in addons]
        if len(values) != len(set(values)):
            raise ValueError(f"zotero-addons.md: an add-on {field} is declared twice")
    names = {addon.name for addon in addons}
    for setting in settings:
        if setting.addon not in names:
            raise ValueError(
                f"zotero-addons.md: settings row names no declared add-on: {setting.addon!r}"
            )
    return Declaration(addons, settings)


def observe(profile_dir: Path) -> dict[str, dict]:
    """`active` and `appDisabled` from the running Zotero's extensions.json — never the manifest cap."""
    data = json.loads(
        (Path(profile_dir) / "extensions.json").read_text(encoding="utf-8")
    )
    observed = {}
    for addon in data.get("addons", []):
        if addon.get("type") != "extension" or addon.get("location") != "app-profile":
            continue
        version = addon.get("version")
        observed[addon["id"]] = {
            # a non-string version is unreadable, never a crash (DP48c)
            "version": version if isinstance(version, str) else None,
            "active": bool(addon.get("active")),
            "appDisabled": bool(addon.get("appDisabled")),
        }
    return observed


class Undecoded(str):
    """A prefs.js value token the reader could not decode (`null`, a bare
    word, a float, a string JSON refuses), kept exactly as written. `literal`
    returns it unchanged, so it never reads as a decoded string: it matches
    no declared string literal and never passes `set`."""


class _Statement(NamedTuple):
    """A piece of a preference file: a `pref(` or `user_pref(` statement
    `_PREF` reads, with its key and value token, or text it refuses, with
    neither. `call` is whether the text opened as a statement, or, when
    `ambiguous` (behind a quote its line does not close), whether it holds
    the opening of one."""

    text: str
    name: str | None = None
    value: str = ""
    call: bool = False
    ambiguous: bool = False


def _piece(parts: list[str], *, call: bool, whole: bool) -> list[_Statement]:
    """The piece `parts` spell, if any; only a `whole` statement can be read."""
    text = "".join(parts).strip()
    if not text:
        return []
    match = _PREF.match(text) if whole else None
    if match is None:
        return [_Statement(text, call=call)]
    return [_Statement(text, match.group("name"), match.group("value").strip(), True)]


def _statements(text: str) -> list[_Statement]:
    """Every statement of a preference file, whatever lines it spans, and
    every line of anything else, comments dropped (#364).

    A statement ends at the parenthesis that closes it. One that cannot close
    (a `;` or another call inside it, a string its line does not end, the end
    of the file) is refused there and costs only itself: reading starts again
    after it. A `/*` nothing closes is refused with the rest of its line.
    Behind a quote its line does not close, nothing is read: the text may be
    the string's, code or a comment, so the rest of the line, and of any
    `/* ... */` opened there, is refused as `ambiguous`."""
    found: list[_Statement] = []
    parts: list[str] = []
    depth = 0  # open parentheses of the statement being read; 0 is outside one
    position = 0

    def cut(*, whole: bool = False) -> None:
        nonlocal parts, depth
        found.extend(_piece(parts, call=depth > 0, whole=whole))
        parts, depth = [], 0

    while token := _TOKEN.match(text, position):
        kind, piece = token.lastgroup, token.group()
        position = token.end()
        if kind == "comment":
            continue
        if kind == "call":
            cut()
            parts, depth = ["".join(piece.split())], 1
        elif kind == "unclosed":
            parts.append(piece)
            cut()
        elif kind == "quote":
            parts.append(piece[0])
            cut()
            found.extend(
                _Statement(line.strip(), call="pref" in line, ambiguous=True)
                for line in token["behind"].split("\n")
                if line.strip()
            )
        elif kind == "line" and not depth:
            cut()
        elif kind == "stop" and not parts:
            continue  # an empty statement
        elif kind == "stop" or (
            kind == "close" and depth and (depth == 1 or piece.endswith(";"))
        ):
            parts.append(piece)
            cut(whole=kind == "close" and depth == 1)
        else:
            parts.append(" " if kind == "line" else piece)
            depth += bool(depth) * ((kind == "open") - (kind == "close"))
    cut()
    return found


def _profile_statements(profile_dir: Path) -> list[_Statement]:
    return _statements((Path(profile_dir) / "prefs.js").read_text(encoding="utf-8"))


def read_prefs(profile_dir: Path) -> dict[str, str | bool | int]:
    """Each readable prefs.js statement, key → a bool, an int, a decoded
    string, or the `Undecoded` token."""
    prefs: dict[str, str | bool | int] = {}
    for statement in _profile_statements(profile_dir):
        if statement.name is None:
            continue
        raw = statement.value
        value: str | bool | int
        if raw in {"true", "false"}:
            value = raw == "true"
        elif re.fullmatch(r"-?[0-9]+", raw):
            value = int(raw)
        else:
            decoded = _string_pref(raw)
            value = Undecoded(raw) if decoded == raw else decoded
        prefs[statement.name] = value
    return prefs


def _string_pref(raw: str) -> str:
    """A quoted token as JSON reads it; the token itself when JSON refuses it.

    prefs.js is JavaScript, so a build may escape a string in a way JSON does
    not accept. One such line must not fail the whole file.
    """
    if len(raw) >= 2 and raw[0] == raw[-1] == "'":
        inner = raw[1:-1]
        # JavaScript's single-quoted string; one with an escape keeps its token.
        return raw if "\\" in inner or "'" in inner else inner
    if not raw.startswith('"'):
        return raw
    try:
        decoded = json.loads(raw)
    except ValueError:
        return raw
    return decoded if isinstance(decoded, str) else raw


def unreadable_pref_lines(profile_dir: Path) -> tuple[str, ...]:
    """The prefs.js text that is neither blank, a closed comment, nor a
    statement `_PREF` reads. A declared key named in one is UNREACHABLE, never unset."""
    return tuple(
        statement.text
        for statement in _profile_statements(profile_dir)
        if statement.name is None
    )


class DefaultsUnreadableError(RuntimeError):
    """An xpi exists but cannot be read, or a preference in it cannot be parsed."""


def literal(value: str | bool | int) -> str:
    """A decoded preference as prefs.js spells it; an `Undecoded` token as written."""
    if isinstance(value, Undecoded):
        return str(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return json.dumps(value, ensure_ascii=False)


def line_names_key(line: str, keys, key_prefix: str | None) -> bool:
    """Whether `line` names one of `keys`, in full or minus `key_prefix`; every
    line names a key when `keys` is None."""
    if keys is None:
        return True
    for key in keys:
        if key in line:
            return True
        if key_prefix and key.startswith(key_prefix) and key[len(key_prefix) :] in line:
            return True
    return False


def xpi_defaults(
    profile_dir: Path, addon_id: str, keys=None, key_prefix: str | None = None
) -> dict[str, str]:
    """The shipped defaults of one add-on, key → prefs.js literal.

    Read from `prefs.js` at the archive root, then every
    `defaults/preferences/*.js` (designs cluster 5 (a), measured); the first
    occurrence of a key wins, so the root `prefs.js` outranks the rest. Keys
    are as written — full, or relative to the add-on's prefix (Better BibTeX).
    `{}` when the xpi is absent. An archive that cannot be opened raises
    `DefaultsUnreadableError`; so does a `pref(` statement the grammar cannot
    read, when `keys` is None or it names one of `keys` (in full, or minus
    `key_prefix`), and any other text that names one of `keys` — broken text
    about another key costs nothing. Ambiguous text (`_statements`) counts
    only for a key no statement sets.
    """
    xpi = Path(profile_dir) / "extensions" / f"{addon_id}.xpi"
    if not xpi.is_file():
        return {}
    defaults: dict[str, str] = {}
    ambiguous: list[_Statement] = []
    try:
        with zipfile.ZipFile(xpi) as archive:
            names = [
                n
                for n in archive.namelist()
                if n == "prefs.js"
                or (n.startswith("defaults/preferences/") and n.endswith(".js"))
            ]
            for name in sorted(names, key=lambda n: (n != "prefs.js", n)):
                text = archive.read(name).decode("utf-8", errors="replace")
                for statement in _statements(text):
                    if statement.name is not None:
                        defaults.setdefault(
                            statement.name, _literal_token(statement.value)
                        )
                    elif statement.ambiguous:
                        ambiguous.append(statement)
                    elif (statement.call or keys is not None) and line_names_key(
                        statement.text, keys, key_prefix
                    ):
                        raise DefaultsUnreadableError(
                            f"{xpi.name}: unreadable preference line {statement.text!r}"
                        )
    except DefaultsUnreadableError:
        raise
    # zipfile surfaces a damaged or unsupported archive as any of these: a
    # corrupt deflate stream is zlib.error, an encrypted entry RuntimeError,
    # an unknown method NotImplementedError, a truncated stream EOFError.
    except (
        OSError,
        zipfile.BadZipFile,
        zlib.error,
        RuntimeError,
        NotImplementedError,
        EOFError,
    ) as error:
        raise DefaultsUnreadableError(f"{xpi.name}: {error}") from error
    unset = keys and [
        key for key in keys if effective_value({}, defaults, key, key_prefix) == "unset"
    ]
    for statement in ambiguous:
        if (statement.call or keys is not None) and line_names_key(
            statement.text, unset, key_prefix
        ):
            raise DefaultsUnreadableError(
                f"{xpi.name}: unreadable preference line {statement.text!r}"
            )
    return defaults


def _literal_token(raw: str) -> str:
    """A shipped default's token as prefs.js would spell it. A string the
    reader decodes, double- or single-quoted, is re-spelled; any other token
    (true, false, an integer, an expression) or a string the reader cannot
    decode stays as written, so an undecoded default never reads as a decoded
    string and never passes `set`."""
    decoded = _string_pref(raw)
    return raw if decoded == raw else literal(decoded)


def accepts(accepted: tuple[str, ...], value: str) -> bool:
    """Whether an effective value is one of the accepted literals. `set` takes
    any value but an absent or empty one, the mirror of `unset`, for a
    setting whose value is the person's own, such as a folder. Only a string
    the reader decoded counts as set: a token kept as written was never read,
    and an unread value is never a pass."""
    if value in accepted:
        return True
    if "set" not in accepted or not value.startswith('"'):
        return False
    try:
        decoded = json.loads(value)
    except ValueError:
        return False
    return isinstance(decoded, str) and decoded != ""


def effective_value(
    prefs: dict, defaults: dict[str, str], key: str, key_prefix: str | None
) -> str:
    """prefs.js first, then the shipped default under the full key, then under
    the key minus the add-on's prefix; `unset` when none holds it."""
    if key in prefs:
        return literal(prefs[key])
    if key in defaults:
        return defaults[key]
    if key_prefix and key.startswith(key_prefix):
        relative = key[len(key_prefix) :]
        if relative in defaults:
            return defaults[relative]
    return "unset"


def version_at_least(installed: str, floor: str) -> bool | None:
    """Each segment's leading integer (#191): `1.7.0-beta` reads as 1.7.0; a
    segment with no leading digits is None, which the probe names."""

    def parse(text: str) -> list[int] | None:
        parts = []
        for segment in text.split("."):
            match = re.match(r"\d+", segment)
            if match is None:
                return None
            parts.append(int(match.group(0)))
        return parts

    have, want = parse(installed), parse(floor)
    if have is None or want is None:
        return None
    width = max(len(have), len(want))
    have += [0] * (width - len(have))
    want += [0] * (width - len(want))
    return have >= want


BBT_ID = "better-bibtex@iris-advies.com"
BBT_PREFIX = "extensions.zotero.translators.better-bibtex."
BBT_AUTO_EXPORT = BBT_PREFIX + "autoExport."


def bbt_auto_exports(prefs: dict) -> list[dict]:
    """Every auto-export Better BibTeX keeps as a JSON string under its branch
    (designs cluster 5 (e), measured on 9.0.68); an unparseable one raises."""
    exports = []
    for key in sorted(k for k in prefs if k.startswith(BBT_AUTO_EXPORT)):
        value = prefs[key]
        if isinstance(value, str) and value.startswith('"'):
            value = _string_pref(value)
        try:
            document = json.loads(value) if isinstance(value, str) else value
        except ValueError as error:
            raise ValueError(f"{key}: {error}") from error
        if isinstance(document, dict):
            exports.append(document)
    return exports
