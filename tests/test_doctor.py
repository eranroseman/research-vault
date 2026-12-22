import argparse
import ast
import json
import subprocess
from pathlib import Path

import pytest

from research_vault import Result, addons, doctor, paths, scaffold, zotero
from tests.conftest import package_ast
from tests.fakes import FakeZotero
from tests.test_addons import _xpi

# Captured before _hermetic_host (below) ever runs, so the plugin-registry
# test can re-patch past that fixture's stand-in and exercise the real read.
_REAL_INSTALLED_PLUGINS = doctor._installed_plugins

PROBE_NAMES = [
    "tree",
    "machine-config",
    "zotero",
    "write-guard",
    "fulltext-sync",
    "bbt",
    "bbt-git",
    "plugins",
    "advisory",
    "path-shim",
    "translator-formats",
    "compile-tool",
    "obsidian",
    "pyyaml",
    "deny-rules",
    "remote",
    "backup",
]
HARD_UNMATCHED = [
    "tree",
    "machine-config",
    "zotero",
    "bbt",
    "write-guard",
    "plugins",
    "obsidian",
]
HARD_UNREACHABLE = ["zotero", "bbt", "write-guard", "plugins", "obsidian"]
WARN_ONLY = [
    "remote",
    "backup",
    "bbt-git",
    "translator-formats",
    "compile-tool",
    "pyyaml",
    "deny-rules",
    "fulltext-sync",
    "path-shim",
    "advisory",
]
READY = {"zotero": "10.0.1", "betterbibtex": "9.0.63"}
COMPILE_PLUGIN = "claude-obsidian@agricidaniel-claude-obsidian"
PROFILE_PROBES = ("fulltext-sync", "bbt-git", "plugins", "advisory")
LISTING = (
    "/api/users/0/items?itemType=attachment&sort=dateAdded&direction=asc"
    "&limit=50&start={start}&format=json"
)


def _linked_rows(start, count=50):
    """A page of attachments that are not stored files."""
    return [
        {"key": f"L{start + i:07d}", "data": {"linkMode": "imported_url"}}
        for i in range(count)
    ]


LOCAL_API_PROBES = ("write-guard", "path-shim", "translator-formats")


@pytest.fixture(autouse=True)
def _hermetic_host(monkeypatch):
    """Doctor reads two host facts outside the vault — WSL detection and
    ``~/.claude/plugins/installed_plugins.json``. Pin both so a test's answer
    never depends on the machine running it; a test that wants them re-patches."""
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: False)
    monkeypatch.setattr(doctor, "_installed_plugins", dict)


def _probes(**states):
    """Real Probe rows: cmd_doctor reads them by field name."""
    return [
        doctor.Probe(
            name,
            states.get(name, Result.MATCHED),
            f"{name} detail",
            facts=(("component@x", ("a fact",)),),
        )
        for name in PROBE_NAMES
    ]


def _run_cmd(monkeypatch, capsys, probes):
    import research_vault.__main__ as cli

    monkeypatch.setattr(cli, "doctor", lambda *args, **kwargs: probes)
    code = cli.cmd_doctor(argparse.Namespace(vault="/unused", base="http://unused"))
    return code, capsys.readouterr()


def test_cmd_doctor_all_matched_exits_zero_and_prints_in_order(monkeypatch, capsys):
    code, captured = _run_cmd(monkeypatch, capsys, _probes())

    assert code == 0
    assert [line.split()[1] for line in captured.out.splitlines()] == PROBE_NAMES


@pytest.mark.parametrize("name", HARD_UNMATCHED)
def test_cmd_doctor_each_hard_unmatched_exits_one(name, monkeypatch, capsys):
    code, captured = _run_cmd(monkeypatch, capsys, _probes(**{name: Result.UNMATCHED}))

    assert code == 1
    assert f"UNMATCHED {name}" in captured.out


@pytest.mark.parametrize("name", HARD_UNREACHABLE)
def test_cmd_doctor_each_hard_unreachable_exits_three(name, monkeypatch, capsys):
    code, captured = _run_cmd(
        monkeypatch, capsys, _probes(**{name: Result.UNREACHABLE})
    )

    assert code == 3
    assert f"UNREACHABLE {name}" in captured.out


@pytest.mark.parametrize("name", WARN_ONLY)
@pytest.mark.parametrize("state", [Result.UNMATCHED, Result.UNREACHABLE])
def test_cmd_doctor_warn_only_failures_exit_zero_and_print_warn_prefix(
    name, state, monkeypatch, capsys
):
    code, captured = _run_cmd(monkeypatch, capsys, _probes(**{name: state}))

    assert code == 0
    line = next(line for line in captured.out.splitlines() if f" {name} " in line)
    assert line.startswith(f"warn:{state.value} {name}")


def test_cmd_doctor_warn_prefix_needs_both_a_warn_only_check_and_a_failure(
    monkeypatch, capsys
):
    """`warn:` marks a warn-only check that failed -- never a hard check's
    failure, never a warn-only check that passed."""
    _code, captured = _run_cmd(monkeypatch, capsys, _probes())
    assert not [line for line in captured.out.splitlines() if line.startswith("warn:")]
    _code, captured = _run_cmd(
        monkeypatch, capsys, _probes(tree=Result.UNMATCHED, remote=Result.UNREACHABLE)
    )
    lines = captured.out.splitlines()
    assert "UNMATCHED tree — tree detail" in lines
    assert "warn:UNREACHABLE remote — remote detail" in lines


def test_cmd_doctor_hard_unmatched_wins_over_hard_unreachable(monkeypatch, capsys):
    code, _ = _run_cmd(
        monkeypatch,
        capsys,
        _probes(tree=Result.UNMATCHED, zotero=Result.UNREACHABLE),
    )
    assert code == 1


def test_cmd_doctor_sets_partition_the_thirteen_probes():
    import research_vault.__main__ as cli

    assert set(HARD_UNMATCHED) == cli.DOCTOR_HARD_UNMATCHED
    assert set(HARD_UNREACHABLE) == cli.DOCTOR_HARD_UNREACHABLE
    assert set(WARN_ONLY) == cli.DOCTOR_WARN_ONLY
    assert set(PROBE_NAMES) == cli.DOCTOR_HARD_UNMATCHED | cli.DOCTOR_WARN_ONLY
    assert not cli.DOCTOR_HARD_UNMATCHED & cli.DOCTOR_WARN_ONLY


def _result_literal(node) -> str | None:
    """`Result.<NAME>` as written, or None for any other result expression."""
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "Result"
    ):
        return node.attr
    return None


def _maybe_unreachable_probe_ids() -> set[str]:
    """Every probe id doctor.py may construct with Result.UNREACHABLE, off the AST.

    The technique of test_config_validity's _probe_ids, keyed on the result
    argument. A Probe whose result is written as any other expression — a
    variable, a NamedTuple field — can carry any result, so it counts too.
    """
    tree = package_ast(Path(doctor.__file__))
    ids: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or getattr(node.func, "id", None) != "Probe":
            continue
        positional = [
            *node.args,
            *(k.value for k in node.keywords if k.arg == "result"),
        ]
        assert len(positional) >= 2, ast.unparse(node)
        check, result = positional[0], positional[1]
        assert isinstance(check, ast.Constant), ast.unparse(node)
        assert isinstance(check.value, str), ast.unparse(node)
        if _result_literal(result) in {None, "UNREACHABLE"}:
            ids.add(check.value)
    return ids


def test_every_unreachable_row_doctor_can_emit_reaches_an_exit_code_set():
    """An UNREACHABLE row in neither set prints bare and exits 0: an outage as a pass."""
    import research_vault.__main__ as cli

    ids = _maybe_unreachable_probe_ids()
    assert ids, "AST scan found no UNREACHABLE rows — the scan itself is broken"
    unrouted = sorted(ids - (cli.DOCTOR_HARD_UNREACHABLE | cli.DOCTOR_WARN_ONLY))
    assert not unrouted, (
        "probe ids that can emit UNREACHABLE but are in neither "
        f"DOCTOR_HARD_UNREACHABLE nor DOCTOR_WARN_ONLY: {unrouted}"
    )


def _doctor_vault(tmp_vault, *, backup="/backup"):
    for relative in scaffold.VAULT_DIRS:
        (tmp_vault / relative).mkdir(parents=True, exist_ok=True)
    rv_dir = tmp_vault / ".research-vault"
    rv_dir.mkdir(exist_ok=True)
    (rv_dir / "machine.json").write_text(
        json.dumps({"mailto": "researcher@example.edu", "zotero_backup": backup})
    )
    subprocess.run(
        ["git", "remote", "add", "origin", "https://example.invalid/vault.git"],
        cwd=tmp_vault,
        check=True,
    )
    return tmp_vault


def _ready_client(monkeypatch, versions=READY):
    fake = FakeZotero()
    fake.rpc("api.ready", versions)
    return fake.install(zotero.ZoteroClient(), monkeypatch)


def _profile(tmp_path, *, doi_retrieve='"none"', addons=None):
    """A profile whose declared values hold: Better BibTeX active, DOI Manager
    2.2.0 active with its two values, an undeclared add-on beside them."""
    profile = tmp_path / "profile"
    profile.mkdir()
    if addons is None:
        addons = [
            _addon("better-bibtex@iris-advies.com", "9.0.63"),
            _addon("zoteroshortdoi@wiernik.org", "2.2.0"),
            _addon("someone-else@example.org", "0.1"),
        ]
    (profile / "extensions.json").write_text(json.dumps({"addons": addons}))
    (profile / "prefs.js").write_text(
        'user_pref("extensions.zotero.sync.fulltext.enabled", false);\n'
        'user_pref("extensions.zotero.sync.storage.protocol", "webdav");\n'
        f'user_pref("extensions.shortdoi.autoretrieve", {doi_retrieve});\n'
        'user_pref("extensions.shortdoi.monthly_verify", false);\n'
        'user_pref("extensions.zotero.pmcid.auto", false);\n'
        'user_pref("extensions.zotero.pmcid.tags", false);\n'
    )
    return profile


def _profile_with(tmp_path, addons_list, prefs_lines, xpis=()):
    profile = tmp_path / "profile"
    profile.mkdir(parents=True)
    (profile / "extensions.json").write_text(json.dumps({"addons": addons_list}))
    (profile / "prefs.js").write_text(
        "".join(f'user_pref("{k}", {v});\n' for k, v in prefs_lines)
    )
    for addon_id, files in xpis:
        _xpi(profile, addon_id, files)
    return profile


def _addon(addon_id, version="1.0.0", active=True, app_disabled=False):
    return {
        "id": addon_id,
        "type": "extension",
        "location": "app-profile",
        "version": version,
        "active": active,
        "appDisabled": app_disabled,
    }


def _doctor_fake(monkeypatch, tmp_path):
    fake = FakeZotero()
    fake.rpc("api.ready", READY)
    # wrong id is intercepted before this
    fake.post("/api/users/0/items", status=401, body=b"")
    fake.get("/api/users/0/items/top?format=csljson&limit=1", status=500, body=b"")
    fake.get(
        LISTING.format(start=0),
        body=[
            # skipped: not a stored file
            {"key": "Q1W2E3R4", "data": {"linkMode": "imported_url"}},
            {"key": "D7EJ9FTG", "data": {"linkMode": "imported_file"}},
        ],
        headers={"Total-Results": "2"},
    )
    fake.get(
        "/api/users/0/items/D7EJ9FTG/file/view/url",
        body=b"file:///D:/Zotero/storage/D7EJ9FTG/a.pdf",
    )
    client = fake.install(zotero.ZoteroClient(), monkeypatch)
    return fake, client


def _profiled_vault(tmp_vault, tmp_path, profile):
    vault = _doctor_vault(tmp_vault)
    (vault / ".research-vault" / "machine.json").write_text(
        json.dumps(
            {
                "mailto": "eran@example.edu",
                "zotero_profile": str(profile),
                "path_map": {"D:\\Zotero\\": str(tmp_path) + "/"},
            }
        )
    )
    return vault


def _stored_attachment(tmp_path):
    (tmp_path / "storage" / "D7EJ9FTG").mkdir(parents=True)
    (tmp_path / "storage" / "D7EJ9FTG" / "a.pdf").write_bytes(b"%PDF")


def test_doctor_reports_the_thirteen_probes_in_order(tmp_vault, tmp_path, monkeypatch):
    profile = _profile(tmp_path)
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    _stored_attachment(tmp_path)
    _fake, client = _doctor_fake(monkeypatch, tmp_path)
    monkeypatch.setattr(
        doctor,
        "_installed_plugins",
        lambda: {
            COMPILE_PLUGIN: [{"gitCommitSha": "32ac5a02c4e0", "installPath": "/x"}]
        },
    )
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    probes = doctor.doctor(vault, client=client)

    assert [p.check for p in probes] == PROBE_NAMES
    by = {p.check: p for p in probes}
    assert by["zotero"].result is Result.MATCHED
    assert "server_id=6LpvURP2E933" in by["zotero"].reason
    assert by["write-guard"].result is Result.MATCHED
    assert by["fulltext-sync"].reason == (
        "sync.fulltext.enabled=False storage.protocol=webdav"
    )
    assert by["bbt-git"].result is Result.MATCHED
    assert by["plugins"].result is Result.MATCHED
    assert "zoteroshortdoi@wiernik.org active" in by["plugins"].reason
    assert "someone-else@example.org undeclared" in by["plugins"].reason
    assert by["advisory"].result is Result.MATCHED
    assert by["path-shim"] == doctor.Probe(
        "path-shim",
        Result.MATCHED,
        str(tmp_path / "storage" / "D7EJ9FTG" / "a.pdf"),
    )
    assert by["translator-formats"].result is Result.MATCHED
    assert by["compile-tool"].result is Result.MATCHED


def test_doctor_distinguishes_local_api_off_from_zotero_down(tmp_vault, monkeypatch):
    vault = _doctor_vault(tmp_vault)
    fake = FakeZotero()
    fake.get("/api/", status=403, body=b"")
    fake.rpc("api.ready", READY)
    client = fake.install(zotero.ZoteroClient(), monkeypatch)
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["zotero"].result is Result.UNMATCHED
    assert "preference" in by["zotero"].reason
    for name in LOCAL_API_PROBES:
        assert by[name] == doctor.Probe(
            name, Result.SKIPPED, "local API preference is off"
        )
    assert by["bbt"].result is Result.MATCHED  # json-rpc answers with the pref off


def test_doctor_write_guard_fails_when_the_wrong_id_is_not_refused(
    tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    fake = FakeZotero()
    fake.rpc("api.ready", READY)
    # the server "accepts" the wrong id
    monkeypatch.setattr(fake, "server_id", "research-vault-wrong-id")
    client = fake.install(zotero.ZoteroClient(), monkeypatch)
    by = {p.check: p for p in doctor.doctor(vault, client=client)}
    assert by["write-guard"].result is Result.UNMATCHED


def test_doctor_without_a_profile_skips_rather_than_passes(
    tmp_vault, tmp_path, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    _fake, client = _doctor_fake(monkeypatch, tmp_path)
    by = {p.check: p for p in doctor.doctor(vault, client=client)}
    assert by["fulltext-sync"].result is Result.SKIPPED
    assert by["plugins"].result is Result.SKIPPED
    assert by["bbt-git"].result is Result.SKIPPED


def test_doctor_returns_thirteen_tuple_probes_and_repairs_tree(tmp_vault, monkeypatch):
    vault = _doctor_vault(tmp_vault)
    (vault / "projects").rmdir()

    probes = doctor.doctor(vault, client=_ready_client(monkeypatch))

    assert [probe.check for probe in probes] == PROBE_NAMES
    assert all(isinstance(probe, tuple) and len(probe) == 5 for probe in probes)
    assert (vault / "projects").is_dir()
    assert probes[0].result is Result.MATCHED
    by = {p.check: p for p in probes}
    assert by["zotero"] == doctor.Probe(
        "zotero",
        Result.MATCHED,
        "zotero=10.0.1 api=3 schema=44 server_id=6LpvURP2E933",
    )
    assert by["bbt"] == doctor.Probe("bbt", Result.MATCHED, "9.0.63")


def test_doctor_zotero_down_is_unreachable_and_its_dependents_are_skipped(
    tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    # No fake installed: the offline socket guard makes every read an outage.
    probes = doctor.doctor(vault, client=None)
    by = {p.check: p for p in probes}

    assert [probe.check for probe in probes] == PROBE_NAMES
    assert by["zotero"].result is Result.UNREACHABLE
    assert by["bbt"].result is Result.UNREACHABLE
    assert by["bbt"].reason.startswith("zotero down: ")
    for name in LOCAL_API_PROBES:
        assert by[name] == doctor.Probe(name, Result.SKIPPED, "zotero unreachable")
    assert [probe.check for probe in probes[-2:]] == ["remote", "backup"]


def test_doctor_reads_the_remote_of_the_vault_not_of_the_process_cwd(
    tmp_vault, monkeypatch
):
    """The remote probe runs git in the vault: from a cwd that is no repository
    at all it still finds the vault's `origin`."""
    vault = _doctor_vault(tmp_vault)
    monkeypatch.chdir(tmp_vault.parent)
    probes = doctor.doctor(vault, client=None)
    by = {p.check: p for p in probes}
    assert by["remote"] == doctor.Probe("remote", Result.MATCHED, "origin")


@pytest.mark.parametrize(
    "local_api_status", [200, 403], ids=["local-api-on", "local-api-off"]
)
def test_doctor_bbt_not_answering_is_a_setup_fault_when_zotero_answered(
    local_api_status, tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    fake = FakeZotero()
    if local_api_status == 403:
        fake.get("/api/", status=403, body=b"")
    # No api.ready registered: the fake raises the UNMATCHED ZoteroError the real 404
    # on /better-bibtex/json-rpc does when Better BibTeX is not installed.
    client = fake.install(zotero.ZoteroClient(), monkeypatch)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["zotero"].result is not Result.UNREACHABLE
    assert by["bbt"].result is Result.UNMATCHED
    assert by["bbt"].reason.startswith("Better BibTeX not answering json-rpc: ")


def test_doctor_missing_bbt_reports_unmatched(tmp_vault, monkeypatch):
    vault = _doctor_vault(tmp_vault)

    probes = doctor.doctor(
        vault, client=_ready_client(monkeypatch, {"zotero": "10.0.1"})
    )

    assert {p.check: p.result for p in probes}["bbt"] is Result.UNMATCHED


def test_doctor_treats_whitespace_bbt_version_as_missing(tmp_vault, monkeypatch):
    vault = _doctor_vault(tmp_vault)

    probes = doctor.doctor(
        vault,
        client=_ready_client(monkeypatch, {"zotero": "10.0.1", "betterbibtex": "  "}),
    )

    assert {p.check: p.result for p in probes}["bbt"] is Result.UNMATCHED


def test_doctor_scaffold_failure_still_returns_all_thirteen_probes(
    tmp_path, monkeypatch
):
    vault = tmp_path / "missing-vault"
    monkeypatch.setattr(
        doctor,
        "scaffold_vault",
        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("cannot create")),
    )

    probes = doctor.doctor(vault, client=_ready_client(monkeypatch))

    assert [probe.check for probe in probes] == PROBE_NAMES
    assert probes[0].result is Result.UNMATCHED


def test_doctor_classifies_machine_remote_and_backup_conditions(tmp_vault, monkeypatch):
    vault = _doctor_vault(tmp_vault, backup="")
    subprocess.run(["git", "remote", "remove", "origin"], cwd=vault, check=True)
    (vault / ".research-vault" / "machine.json").write_text(
        '{"mailto":"you@example.edu","zotero_backup":""}'
    )

    probes = doctor.doctor(vault, client=_ready_client(monkeypatch))
    by_check = {probe.check: probe for probe in probes}

    assert by_check["machine-config"].result is Result.UNMATCHED
    assert by_check["remote"] == doctor.Probe(
        "remote",
        Result.UNMATCHED,
        "no remote — vault endures only on this disk",
    )
    assert by_check["backup"] == doctor.Probe(
        "backup",
        Result.UNMATCHED,
        "no stated Zotero storage backup",
    )


BBT = "better-bibtex@iris-advies.com"
BBT_GIT = "extensions.zotero.translators.better-bibtex.git"


BBT_OPT_IN = '[zotero "betterbibtex"]\n\tpush = true\n'


def _bbt_git(tmp_vault, tmp_path, monkeypatch, prefs_lines=(), xpis=(), zotero=""):
    profile = _profile_with(
        tmp_path / "bbt-git", [_addon(BBT, "9.0.68")], list(prefs_lines), xpis
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    if zotero:
        with (vault / ".git" / "config").open("a") as config:
            config.write(zotero)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    return by["bbt-git"]


def test_doctor_bbt_git_reads_off_from_prefs_js_or_the_shipped_default(
    tmp_vault, tmp_path, monkeypatch
):
    assert _bbt_git(
        tmp_vault, tmp_path, monkeypatch, [(BBT_GIT, '"off"')]
    ) == doctor.Probe("bbt-git", Result.MATCHED, "git=off")


def test_doctor_bbt_git_reads_the_relative_default_through_the_prefix(
    tmp_vault, tmp_path, monkeypatch
):
    """BBT 9.0.68 ships `pref("git", "config")`: prefs.js lacking the key reads
    it through the key-prefix cell; no `[zotero]` section in .git/config passes."""
    xpis = [(BBT, {"prefs.js": 'pref("git", "config")\n'})]
    probe = _bbt_git(tmp_vault, tmp_path, monkeypatch, xpis=xpis)
    assert probe.result is Result.MATCHED
    assert probe.reason.startswith("git=config")


def test_doctor_bbt_git_config_fails_when_the_vault_opts_in(
    tmp_vault, tmp_path, monkeypatch
):
    probe = _bbt_git(
        tmp_vault, tmp_path, monkeypatch, [(BBT_GIT, '"config"')], zotero=BBT_OPT_IN
    )
    assert probe == doctor.Probe(
        "bbt-git",
        Result.UNMATCHED,
        "git=config — Better BibTeX may run git inside an export target",
        facts=((BBT, ("git not accepted",)),),
    )


@pytest.mark.parametrize(
    "config",
    [
        '[zotero "betterbibtex"]\n\tpush = false\n',
        "[zotero]\n\tbetterbibtex = true\n",
        '[zotero "other"]\n\tpush = true\n[core]\n\tpush = true\n',
    ],
)
def test_doctor_bbt_git_config_passes_without_better_bibtexs_opt_in(
    tmp_vault, tmp_path, monkeypatch, config
):
    """Better BibTeX 9.0.77 runs git under `config` only when the repository's
    .git/config sets `push = true` under `[zotero "betterbibtex"]` (Git.repo,
    content/better-bibtex.js, read from the test instance's xpi 2026-11-27)."""
    probe = _bbt_git(
        tmp_vault, tmp_path, monkeypatch, [(BBT_GIT, '"config"')], zotero=config
    )
    assert probe.result is Result.MATCHED, probe


def test_doctor_bbt_git_always_fails(tmp_vault, tmp_path, monkeypatch):
    probe = _bbt_git(tmp_vault, tmp_path, monkeypatch, [(BBT_GIT, '"always"')])
    assert probe == doctor.Probe(
        "bbt-git",
        Result.UNMATCHED,
        "git=always — Better BibTeX may run git inside an export target",
        facts=((BBT, ("git not accepted",)),),
    )


def test_doctor_bbt_git_unset_passes(tmp_vault, tmp_path, monkeypatch):
    assert _bbt_git(tmp_vault, tmp_path, monkeypatch) == doctor.Probe(
        "bbt-git", Result.MATCHED, "git unset"
    )


def test_doctor_bbt_git_unreadable_xpi_is_an_outage(tmp_vault, tmp_path, monkeypatch):
    profile = _profile_with(tmp_path / "p", [_addon(BBT, "9.0.68")], [])
    (profile / "extensions").mkdir()
    (profile / "extensions" / f"{BBT}.xpi").write_bytes(b"not a zip")
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["bbt-git"].result is Result.UNREACHABLE
    assert f"{BBT}.xpi" in by["bbt-git"].reason


def test_doctor_plugins_fails_on_a_missing_required_addon_and_names_it(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile(tmp_path, addons=[])
    vault = _profiled_vault(tmp_vault, tmp_path, profile)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    assert by["plugins"] == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        "Better BibTeX missing",
        facts=(("better-bibtex@iris-advies.com", ("missing",)),),
    )


def test_doctor_plugins_fails_when_an_active_addons_value_is_not_accepted(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile(tmp_path, doi_retrieve='"long"')
    vault = _profiled_vault(tmp_vault, tmp_path, profile)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    assert by["plugins"] == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        'DOI Manager extensions.shortdoi.autoretrieve="long" (accepted "none")',
        facts=(
            (
                "zoteroshortdoi@wiernik.org",
                ('extensions.shortdoi.autoretrieve not accepted ("none")',),
            ),
        ),
    )


def test_doctor_plugins_reads_markdb_connects_source_folder_as_set_or_not(
    tmp_vault, tmp_path, monkeypatch
):
    """The shipped empty source folder fails `set`; a folder passes. The
    other five values as MarkDB-Connect 0.2.4 and 0.2.5, its floor
    (#199), ship them (read 2026-11-27 and 2026-12-22)."""
    shipped = (
        'pref("extensions.zotero.mdbc.sourcedir", "");\n'
        'pref("extensions.zotero.mdbc.matchstrategy", "citekeyyaml");\n'
        'pref("extensions.zotero.mdbc.yamlkeyword", "");\n'
        'pref("extensions.zotero.mdbc.removetags", "keepsynced");\n'
    )
    held = [
        ("extensions.zotero.mdbc.removetags", '"addonly"'),
        ("extensions.zotero.mdbc.yamlkeyword", '"citationKey"'),
        ("extensions.zotero.mdbc.filefilterstrategy", '"customfileregexp"'),
        ("extensions.zotero.mdbc.filepattern", '"^.+\\\\.md$"'),
    ]
    addons_list = [
        _addon("better-bibtex@iris-advies.com", "9.0.63"),
        _addon("daeda@mit.edu", "0.2.5"),
    ]
    profile = _profile_with(
        tmp_path / "empty",
        addons_list,
        held,
        xpis=[("daeda@mit.edu", {"prefs.js": shipped})],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    client = _ready_client(monkeypatch)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["plugins"] == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        'MarkDB-Connect extensions.zotero.mdbc.sourcedir="" (accepted set)',
        facts=(
            ("daeda@mit.edu", ("extensions.zotero.mdbc.sourcedir not accepted (set)",)),
        ),
    )

    (profile / "prefs.js").write_text(
        "".join(
            f'user_pref("{k}", {v});\n'
            for k, v in [*held, ("extensions.zotero.mdbc.sourcedir", '"/v/literature"')]
        )
    )

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["plugins"].result is Result.MATCHED, by["plugins"]


def test_doctor_fulltext_sync_reports_zotero_defaults_when_prefs_are_unset(
    tmp_vault, tmp_path, monkeypatch
):
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / "prefs.js").write_text("")
    (profile / "extensions.json").write_text(json.dumps({"addons": []}))
    vault = _profiled_vault(tmp_vault, tmp_path, profile)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    assert by["fulltext-sync"] == doctor.Probe(
        "fulltext-sync",
        Result.MATCHED,
        "sync.fulltext.enabled=unset (Zotero default) "
        "storage.protocol=unset (Zotero default)",
    )


def test_doctor_reports_a_zotero_profile_that_is_not_a_string(tmp_vault, monkeypatch):
    vault = _doctor_vault(tmp_vault)
    (vault / ".research-vault" / "machine.json").write_text(
        json.dumps({"mailto": "eran@example.edu", "zotero_profile": 42})
    )

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    for name in PROFILE_PROBES:
        assert by[name] == doctor.Probe(
            name, Result.UNMATCHED, "zotero_profile must be a string"
        )


@pytest.mark.parametrize("value", [None, "", "  "], ids=["null", "empty", "blank"])
def test_doctor_treats_a_null_or_empty_zotero_profile_as_not_configured(
    value, tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    (vault / ".research-vault" / "machine.json").write_text(
        json.dumps({"mailto": "eran@example.edu", "zotero_profile": value})
    )

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    for name in PROFILE_PROBES:
        assert by[name] == doctor.Probe(
            name, Result.SKIPPED, "zotero_profile not configured"
        )


def test_doctor_reports_a_zotero_profile_that_is_not_a_directory(
    tmp_vault, tmp_path, monkeypatch
):
    missing = tmp_path / "no-such-profile"
    vault = _profiled_vault(tmp_vault, tmp_path, missing)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    for name in PROFILE_PROBES:
        assert by[name] == doctor.Probe(
            name, Result.UNMATCHED, f"zotero_profile {missing} is not a directory"
        )


def test_doctor_reports_an_unreadable_prefs_js_as_an_outage(
    tmp_vault, tmp_path, monkeypatch
):
    profile = tmp_path / "profile"
    profile.mkdir()  # no prefs.js: could not read, no verdict on content nobody saw
    (profile / "extensions.json").write_text(json.dumps({"addons": []}))
    vault = _profiled_vault(tmp_vault, tmp_path, profile)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    for name in PROFILE_PROBES:
        assert by[name].result is Result.UNREACHABLE
        assert by[name].reason.startswith("prefs.js unreadable: ")


def test_doctor_reports_an_unparseable_prefs_js_as_a_fault(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile(tmp_path)
    (profile / "prefs.js").write_bytes(b"\xff\xfe not utf-8")
    vault = _profiled_vault(tmp_vault, tmp_path, profile)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    for name in PROFILE_PROBES:
        assert by[name].result is Result.UNMATCHED
        assert by[name].reason.startswith("prefs.js unparseable: ")


def test_doctor_plugins_unreadable_extensions_json_is_an_outage(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile(tmp_path)
    (profile / "extensions.json").unlink()
    vault = _profiled_vault(tmp_vault, tmp_path, profile)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    assert by["plugins"].result is Result.UNREACHABLE
    assert by["plugins"].reason.startswith("extensions.json unreadable: ")
    assert by["fulltext-sync"].result is Result.MATCHED  # prefs.js itself was fine


@pytest.mark.parametrize(
    "content", ["{not json", "[]"], ids=["not-json", "not-an-object"]
)
def test_doctor_plugins_malformed_extensions_json_is_a_fault(
    content, tmp_vault, tmp_path, monkeypatch
):
    profile = _profile(tmp_path)
    (profile / "extensions.json").write_text(content)
    vault = _profiled_vault(tmp_vault, tmp_path, profile)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    assert by["plugins"].result is Result.UNMATCHED
    assert by["plugins"].reason.startswith("extensions.json malformed: ")


def test_doctor_path_shim_fails_when_the_resolved_file_is_absent(
    tmp_vault, tmp_path, monkeypatch
):
    vault = _profiled_vault(tmp_vault, tmp_path, _profile(tmp_path))
    _fake, client = _doctor_fake(monkeypatch, tmp_path)
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["path-shim"].result is Result.UNMATCHED
    assert by["path-shim"].reason == (
        f"{tmp_path / 'storage' / 'D7EJ9FTG' / 'a.pdf'} does not exist"
    )


def test_doctor_path_shim_skips_a_posix_file_url(tmp_vault, tmp_path, monkeypatch):
    """The shim resolves Windows file URLs only. A URL whose path carries no drive letter is SKIPPED with the
    raw URL, never fed to `wslpath` (which answers a relative path with exit
    0 and mangles the reason)."""
    vault = _profiled_vault(tmp_vault, tmp_path, _profile(tmp_path))
    fake, client = _doctor_fake(monkeypatch, tmp_path)
    fake.get(
        "/api/users/0/items/D7EJ9FTG/file/view/url",
        body=b"file:///srv/zotero/storage/D7EJ9FTG/a.pdf",
    )
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    def unwound_by_nothing(*_args):
        raise AssertionError("a POSIX URL must never reach the shim")

    monkeypatch.setattr(paths, "to_local", unwound_by_nothing)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["path-shim"].result is Result.SKIPPED
    assert by["path-shim"].reason == (
        "file URL is not a Windows path; the shim resolves Windows file URLs only: "
        "file:///srv/zotero/storage/D7EJ9FTG/a.pdf"
    )


@pytest.mark.parametrize(
    ("rows", "headers", "reason"),
    [
        ([], {"Total-Results": "0"}, "no stored attachment among the first 0 of 0"),
        (
            _linked_rows(0, 1),
            {"Total-Results": "1"},
            "no stored attachment among the first 1 of 1",
        ),
        (
            _linked_rows(0, 1),
            {},
            "no stored attachment among the first 1 (total unreported)",
        ),
    ],
    ids=["empty-library", "linked-only", "no-total-results-header"],
)
def test_doctor_path_shim_is_skipped_without_a_stored_attachment_and_names_the_span(
    rows, headers, reason, tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    fake = FakeZotero()
    fake.rpc("api.ready", READY)
    fake.get(LISTING.format(start=0), body=rows, headers=headers)
    client = fake.install(zotero.ZoteroClient(), monkeypatch)
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    # nothing to check is not an outage; a short page ends the walk
    assert by["path-shim"] == doctor.Probe("path-shim", Result.SKIPPED, reason)
    listing_calls = [c for c in fake.calls if c[1].startswith("/api/users/0/items?")]
    assert [c[1] for c in listing_calls] == [LISTING.format(start=0)]


def test_doctor_path_shim_walks_to_a_stored_file_on_the_second_page(
    tmp_vault, tmp_path, monkeypatch
):
    vault = _profiled_vault(tmp_vault, tmp_path, _profile(tmp_path))
    _stored_attachment(tmp_path)
    fake = FakeZotero()
    fake.rpc("api.ready", READY)
    fake.get(
        LISTING.format(start=0), body=_linked_rows(0), headers={"Total-Results": "51"}
    )
    fake.get(
        LISTING.format(start=50),
        body=[{"key": "D7EJ9FTG", "data": {"linkMode": "imported_file"}}],
        headers={"Total-Results": "51"},
    )
    fake.get(
        "/api/users/0/items/D7EJ9FTG/file/view/url",
        body=b"file:///D:/Zotero/storage/D7EJ9FTG/a.pdf",
    )
    client = fake.install(zotero.ZoteroClient(), monkeypatch)
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["path-shim"].result is Result.MATCHED
    listing_calls = [c[1] for c in fake.calls if c[1].startswith("/api/users/0/items?")]
    assert listing_calls == [LISTING.format(start=0), LISTING.format(start=50)]


def test_doctor_path_shim_caps_the_walk_at_twenty_pages(tmp_vault, monkeypatch):
    vault = _doctor_vault(tmp_vault)
    fake = FakeZotero()
    fake.rpc("api.ready", READY)
    for page in range(21):  # a 21st page exists and must not be read
        start = page * 50
        fake.get(
            LISTING.format(start=start),
            body=_linked_rows(start),
            headers={"Total-Results": "1372"},
        )
    client = fake.install(zotero.ZoteroClient(), monkeypatch)
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["path-shim"] == doctor.Probe(
        "path-shim",
        Result.SKIPPED,
        "no stored attachment among the first 1000 of 1372",
    )
    listing_calls = [c[1] for c in fake.calls if c[1].startswith("/api/users/0/items?")]
    assert listing_calls == [LISTING.format(start=page * 50) for page in range(20)]


@pytest.mark.parametrize("failing_page", [0, 1], ids=["first-page", "second-page"])
def test_doctor_path_shim_listing_failure_is_an_outage(
    failing_page, tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    fake = FakeZotero()
    fake.rpc("api.ready", READY)
    fake.get(
        LISTING.format(start=0), body=_linked_rows(0), headers={"Total-Results": "60"}
    )
    fake.get(LISTING.format(start=failing_page * 50), status=500, body=b"")
    client = fake.install(zotero.ZoteroClient(), monkeypatch)
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["path-shim"].result is Result.UNREACHABLE
    assert "500" in by["path-shim"].reason


def test_doctor_path_shim_reports_a_malformed_machine_json_instead_of_raising(
    tmp_vault, tmp_path, monkeypatch
):
    # `machine-config` is the reporter for this file; the shim, which reads it
    # again through paths.to_local, must not turn the same fault into a traceback.
    vault = _doctor_vault(tmp_vault)
    (vault / ".research-vault" / "machine.json").write_text("{not json")
    _fake, client = _doctor_fake(monkeypatch, tmp_path)
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)

    probes = doctor.doctor(vault, client=client)
    by = {p.check: p for p in probes}

    assert [p.check for p in probes] == PROBE_NAMES
    assert by["machine-config"].result is Result.UNMATCHED
    assert by["path-shim"].result is Result.UNMATCHED
    # The reason names the file and the fault class, not a bare str(error);
    # the message after the class is the JSON decoder's.
    assert by["path-shim"].reason.startswith("machine.json path_map: JSONDecodeError: ")


def test_doctor_path_shim_is_skipped_outside_wsl(tmp_vault, tmp_path, monkeypatch):
    vault = _doctor_vault(tmp_vault)
    _fake, client = _doctor_fake(monkeypatch, tmp_path)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["path-shim"] == doctor.Probe(
        "path-shim", Result.SKIPPED, "not running in WSL"
    )


def test_doctor_translator_formats_warns_when_the_closed_route_reopens(
    tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    fake = FakeZotero()
    fake.rpc("api.ready", READY)
    fake.get("/api/users/0/items/top?format=csljson&limit=1", status=200, body=[])
    client = fake.install(zotero.ZoteroClient(), monkeypatch)

    by = {p.check: p for p in doctor.doctor(vault, client=client)}

    assert by["translator-formats"].result is Result.UNMATCHED
    assert "reopened" in by["translator-formats"].reason


@pytest.mark.parametrize(
    ("installed", "expected"),
    [
        ({}, Result.SKIPPED),
        ({COMPILE_PLUGIN: [{"gitCommitSha": "0000000beef"}]}, Result.UNMATCHED),
        ({COMPILE_PLUGIN: [{"gitCommitSha": "32ac5a02c4e0"}]}, Result.MATCHED),
        # An installed record without a sha is malformed: UNMATCHED, and the
        # reason says so rather than printing `at , pin is`.
        ({COMPILE_PLUGIN: [{"installPath": "/x"}]}, Result.UNMATCHED),
    ],
)
def test_doctor_compile_tool_compares_the_installed_sha_to_the_pin(
    installed, expected, tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    monkeypatch.setattr(doctor, "_installed_plugins", lambda: installed)

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    assert by["compile-tool"].result is expected
    if expected is Result.UNMATCHED:
        assert "32ac5a0" in by["compile-tool"].reason
        record = installed[COMPILE_PLUGIN][0]
        if "gitCommitSha" in record:
            assert "0000000" in by["compile-tool"].reason
        else:
            assert "has no gitCommitSha" in by["compile-tool"].reason


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["doctor", "--base", "http://after", "--vault", "/vault"], "http://after"),
        (["--base", "http://before", "doctor", "--vault", "/vault"], "http://before"),
    ],
)
def test_doctor_base_routes_before_and_after_subcommand(
    argv, expected, monkeypatch, capsys
):
    import research_vault.__main__ as cli

    bases = []

    class FakeClient:
        def __init__(self, base):
            bases.append(base)

    monkeypatch.setattr(cli, "ZoteroClient", FakeClient)
    monkeypatch.setattr(cli, "doctor", lambda vault, client: _probes())

    assert cli.main(argv) == 0
    assert bases == [expected]
    assert len(capsys.readouterr().out.splitlines()) == len(PROBE_NAMES)


# --- boundaries pinned against mutation survivors -----------------------------


def test_compile_tool_probe_names_the_seven_char_sha_and_reads_an_empty_record_list(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        doctor,
        "_installed_plugins",
        lambda: {COMPILE_PLUGIN: [{"gitCommitSha": "32ac5a02c4e0"}]},
    )
    probe = doctor._compile_tool_probe(tmp_path)
    assert (probe.check, probe.result, probe.reason) == (
        "compile-tool",
        Result.MATCHED,
        f"{COMPILE_PLUGIN} at 32ac5a0; mode generic (no .vault-meta/mode.json)",
    )
    monkeypatch.setattr(doctor, "_installed_plugins", lambda: {COMPILE_PLUGIN: []})
    probe = doctor._compile_tool_probe(tmp_path)
    assert (probe.result, probe.reason) == (
        Result.SKIPPED,
        f"{COMPILE_PLUGIN} not installed",
    )


def test_doctor_tree_refuses_a_stray_literatures_directory_without_creating_the_new_root(
    tmp_vault, monkeypatch
):
    """An old vault (`literatures/`, before the 2026-09-17 rename): the tree
    probe would otherwise scaffold an empty `literature/` beside the populated
    old root and report MATCHED. It reports the stray root instead, and the
    scaffold-inside-doctor does not run while it exists."""
    import shutil

    vault = _doctor_vault(tmp_vault)
    shutil.move(vault / "literature", vault / "literatures")
    (vault / "literatures" / "smith2020.md").write_text(
        '---\ntype: "literature"\n---\n'
    )

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    assert by["tree"].result is Result.UNMATCHED
    assert by["tree"].reason == (
        "stray literatures/: rename to literature/ by hand, then run capture --all"
    )
    assert not (vault / "literature").exists()
    assert (vault / "literatures" / "smith2020.md").is_file()


@pytest.mark.parametrize("deletion", ["committed", "uncommitted", "symlinked"])
def test_doctor_tree_leaves_a_deleted_diary_deleted(tmp_path, deletion):
    """#246: the repair re-seeded `daily/` past the hooks, reversing the
    person's commit, and called an uncommitted deletion a conflict. The folder
    is not required, so neither its absence nor its shape is doctor's."""
    import shutil
    import subprocess

    from research_vault import scaffold, structure

    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=vault, check=True, capture_output=True, text=True
        ).stdout

    vault = tmp_path / "vault"
    scaffold.scaffold_vault(vault)
    shutil.rmtree(vault / "daily")
    if deletion == "committed":
        git("commit", "-aqm", "no diary", "--no-verify")
    if deletion == "symlinked":
        (tmp_path / "diary").mkdir()
        (vault / "daily").symlink_to(tmp_path / "diary")
    head, status = git("rev-parse", "HEAD"), git("status", "--porcelain")

    assert doctor._tree_probe(vault) == doctor.Probe(
        "tree", Result.MATCHED, "required vault tree complete"
    )
    assert (vault / "daily").exists() is (deletion == "symlinked")
    assert (git("rev-parse", "HEAD"), git("status", "--porcelain")) == (head, status)
    tracked = git("ls-files", "--", "daily")
    assert tracked == ("" if deletion == "committed" else "daily/.gitkeep\n")
    assert [row.result for row in structure.check_tree(vault)] == [Result.MATCHED]


def test_doctor_tree_refuses_when_both_roots_exist(tmp_vault, monkeypatch):
    vault = _doctor_vault(tmp_vault)
    (vault / "literatures").mkdir()

    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}

    assert by["tree"].result is Result.UNMATCHED
    assert by["tree"].reason == (
        "stray literatures/: rename to literature/ by hand, then run capture --all"
    )


def test_doctor_is_its_own_module_and_scaffold_keeps_only_scaffolding():
    """The cut: scaffolding stays in `scaffold.py`; the thirteen probes, `Probe`
    and `doctor` live in `doctor.py`, which imports `scaffold_vault`,
    `VAULT_DIRS` and `_git` from the other side and nothing the other way."""
    from research_vault import doctor as doctor_module

    assert doctor_module.Probe is not None
    assert callable(doctor_module.doctor)
    assert not hasattr(scaffold, "doctor")
    assert not hasattr(scaffold, "Probe")
    assert not hasattr(scaffold, "_installed_plugins")
    source = Path(scaffold.__file__).read_text(encoding="utf-8")
    assert "from .doctor" not in source and "import doctor" not in source  # noqa: PT018


@pytest.fixture
def plugin_registry(_per_test_home):
    """The plugin registry's path under the test's own HOME, its directory
    made and the file absent -- the seam `_installed_plugins` reads."""
    registry = _per_test_home / ".claude" / "plugins" / "installed_plugins.json"
    registry.parent.mkdir(parents=True)
    return registry


def test_installed_plugins_reads_the_registry_under_home_or_answers_empty(
    plugin_registry, monkeypatch
):
    """`~/.claude/plugins/installed_plugins.json`: its `plugins` mapping when
    the file parses to an object carrying one; `{}` for an absent,
    unreadable, undecodable, malformed or shapeless registry. Under the
    test's own HOME: the one suite test that reached this read (doctor's
    probe list) answered from the developer's own home, where a registry
    exists, and the CI runner has none -- so a mutant that broke the read
    died here and lived there. The codec is not pinned: the fixture bodies
    are ASCII and the undecodable bytes decode under no codec, so
    `encoding="UTF-8"` and `encoding=None` answer the same and stay
    baselined; a codec name that does not exist (`XXutf-8XX`) dies on the
    LookupError the except tuple does not catch, because a registry is there
    to be opened."""
    # _hermetic_host (autouse) pins doctor._installed_plugins to a stand-in
    # for every other test in this module; this test exercises the real read.
    monkeypatch.setattr(doctor, "_installed_plugins", _REAL_INSTALLED_PLUGINS)
    registry = plugin_registry
    assert Path.home() == registry.parents[2]
    assert doctor._installed_plugins() == {}
    plugins = {
        "claude-obsidian@agricidaniel-claude-obsidian": [
            {"gitCommitSha": "32ac5a02c4e0", "installPath": "/plugins/claude-obsidian"}
        ]
    }
    registry.write_text(
        json.dumps({"version": 2, "plugins": plugins}), encoding="utf-8"
    )
    assert doctor._installed_plugins() == plugins
    for body in ('{"version": 2}', '{"plugins": ["x"]}', "[1, 2]", "{not json"):
        registry.write_text(body, encoding="utf-8")
        assert doctor._installed_plugins() == {}
    registry.write_bytes(b"\xff\xfe\x00")
    assert doctor._installed_plugins() == {}
    registry.unlink()
    registry.mkdir()
    assert doctor._installed_plugins() == {}


def test_doctor_plugins_reports_a_required_addon_that_is_inactive(
    tmp_vault, tmp_path, monkeypatch
):
    """`active: false` with `appDisabled: false` is `inactive`, a
    failure for a required add-on."""
    addons = [
        {
            "id": "better-bibtex@iris-advies.com",
            "type": "extension",
            "location": "app-profile",
            "version": "9.0.63",
            "active": False,
            "appDisabled": False,
        }
    ]
    vault = _profiled_vault(tmp_vault, tmp_path, _profile(tmp_path, addons=addons))
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].result is Result.UNMATCHED
    assert "Better BibTeX inactive" in by["plugins"].reason


def test_doctor_write_guard_is_unreachable_on_a_transport_failure(
    tmp_vault, monkeypatch
):
    vault = _doctor_vault(tmp_vault)
    fake = FakeZotero()
    fake.rpc("api.ready", READY)
    client = fake.install(zotero.ZoteroClient(), monkeypatch)
    real_http = client._http

    def failing(url, data=None, headers=None, method=None, *, timeout=None):
        if url.endswith("/api/users/0/items") and method == "POST":
            raise zotero.ZoteroError("Zotero unreachable at http://x: reset")
        return real_http(
            url, data=data, headers=headers, method=method, timeout=timeout
        )

    monkeypatch.setattr(client, "_http", failing)
    by = {p.check: p for p in doctor.doctor(vault, client=client)}
    assert by["write-guard"].result is Result.UNREACHABLE
    assert by["write-guard"].reason == "Zotero unreachable at http://x: reset"


def test_doctor_path_shim_reads_a_non_numeric_total_as_unreported(
    tmp_vault, tmp_path, monkeypatch
):
    vault = _profiled_vault(tmp_vault, tmp_path, _profile(tmp_path))
    fake, client = _doctor_fake(monkeypatch, tmp_path)
    fake.get(
        LISTING.format(start=0),
        body=[{"key": "Q1W2E3R4", "data": {"linkMode": "imported_url"}}],
        headers={"Total-Results": "many"},
    )
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)
    by = {p.check: p for p in doctor.doctor(vault, client=client)}
    assert by["path-shim"].result is Result.SKIPPED
    assert (
        by["path-shim"].reason
        == "no stored attachment among the first 1 (total unreported)"
    )


def test_doctor_path_shim_reports_a_malformed_attachment_listing(
    tmp_vault, tmp_path, monkeypatch
):
    vault = _profiled_vault(tmp_vault, tmp_path, _profile(tmp_path))
    fake, client = _doctor_fake(monkeypatch, tmp_path)
    fake.get(LISTING.format(start=0), body={"not": "a list"})
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)
    by = {p.check: p for p in doctor.doctor(vault, client=client)}
    assert by["path-shim"].result is Result.UNMATCHED
    assert by["path-shim"].reason == "attachment listing malformed: expected a list"


def test_doctor_path_shim_reads_total_results_case_insensitively(
    tmp_vault, tmp_path, monkeypatch
):
    vault = _profiled_vault(tmp_vault, tmp_path, _profile(tmp_path))
    fake, client = _doctor_fake(monkeypatch, tmp_path)
    fake.get(
        LISTING.format(start=0),
        body=[{"key": "Q1W2E3R4", "data": {"linkMode": "imported_url"}}],
        headers={"total-results": "1"},
    )
    monkeypatch.setattr(paths, "_running_in_wsl", lambda: True)
    by = {p.check: p for p in doctor.doctor(vault, client=client)}
    assert by["path-shim"].reason == "no stored attachment among the first 1 of 1"


def test_doctor_plugins_reports_a_malformed_addon_declaration(
    tmp_vault, tmp_path, monkeypatch
):
    package = tmp_path / "pkg"
    (package / "templates").mkdir(parents=True)
    (package / "templates" / "zotero-addons.md").write_bytes(b"\xff\xfe")
    monkeypatch.setattr(addons.resources, "files", lambda _name: package)
    vault = _profiled_vault(tmp_vault, tmp_path, _profile(tmp_path))
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].result is Result.UNMATCHED
    assert by["plugins"].reason.startswith("add-on declaration malformed: ")


def test_pyyaml_row_reports_the_import_state(monkeypatch):
    probe = doctor._pyyaml_probe()
    assert probe.check == "pyyaml"
    assert probe.result is Result.MATCHED
    assert probe.reason.startswith("PyYAML ")

    import builtins

    real_import = builtins.__import__

    def refuse(name, *args, **kwargs):
        if name == "yaml":
            raise ImportError("No module named 'yaml'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", refuse)
    probe = doctor._pyyaml_probe()
    assert probe.result is Result.UNMATCHED
    assert "pip install" in probe.reason


@pytest.mark.parametrize(
    ("module", "reason"),
    [
        (
            type("yaml", (), {"__version__": "9.9", "CSafeLoader": object}),
            "PyYAML 9.9 (C loader)",
        ),
        (type("yaml", (), {"__version__": "9.9"}), "PyYAML 9.9 (pure loader)"),
    ],
    ids=["libyaml", "pure"],
)
def test_pyyaml_row_names_the_version_and_the_loader(monkeypatch, module, reason):
    import sys

    monkeypatch.setitem(sys.modules, "yaml", module)
    probe = doctor._pyyaml_probe()
    assert (probe.check, probe.result, probe.reason) == (
        "pyyaml",
        Result.MATCHED,
        reason,
    )


def test_pyyaml_row_without_pyyaml_names_the_exit_and_the_remedy(monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "yaml", None)  # import raises ImportError
    probe = doctor._pyyaml_probe()
    assert (probe.check, probe.result, probe.reason) == (
        "pyyaml",
        Result.UNMATCHED,
        (
            "PyYAML is not importable — verify exits 4 and the commit hook refuses; "
            "pip install PyYAML into the environment that runs research_vault"
        ),
    )


def test_plugins_reads_the_xpi_default_when_prefs_js_lacks_the_key(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile_with(
        tmp_path,
        [
            _addon(BBT, "9.0.68"),
            _addon("zotero-pmcid-fetcher@iris-advies.com", "1.0.3"),
        ],
        [],
        xpis=[
            (
                "zotero-pmcid-fetcher@iris-advies.com",
                {
                    "prefs.js": 'pref("extensions.zotero.pmcid.auto", true);\n'
                    'pref("extensions.zotero.pmcid.tags", false);\n'
                },
            )
        ],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].result is Result.UNMATCHED
    assert (
        by["plugins"].reason
        == "PMCID fetcher extensions.zotero.pmcid.auto=true (accepted false)"
    )


def test_plugins_is_unreachable_when_a_needed_default_cannot_be_read(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68"), _addon("zotero-pmcid-fetcher@iris-advies.com")],
        [],
    )
    (profile / "extensions").mkdir(exist_ok=True)
    (profile / "extensions" / "zotero-pmcid-fetcher@iris-advies.com.xpi").write_bytes(
        b"not a zip"
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].result is Result.UNREACHABLE
    assert "zotero-pmcid-fetcher@iris-advies.com.xpi" in by["plugins"].reason


def test_plugins_is_unreachable_when_a_prefs_js_line_naming_a_key_is_unreadable(
    tmp_vault, tmp_path, monkeypatch
):
    """Never `unset` for a key on a line the grammar refuses."""
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68"), _addon("zoteroshortdoi@wiernik.org", "2.2.0")],
        [("extensions.shortdoi.monthly_verify", "false")],
    )
    with (profile / "prefs.js").open("a") as prefs:
        prefs.write("user_pref(extensions.shortdoi.autoretrieve, 'none');\n")
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].result is Result.UNREACHABLE
    assert "extensions.shortdoi.autoretrieve" in by["plugins"].reason


def test_an_unmatched_addon_outranks_an_unreadable_default(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile_with(
        tmp_path,
        [
            _addon(BBT, "9.0.68"),
            _addon("zotero-pmcid-fetcher@iris-advies.com"),
            _addon("zoteroshortdoi@wiernik.org", "2.2.0"),
        ],
        [
            ("extensions.shortdoi.autoretrieve", '"long"'),
            ("extensions.shortdoi.monthly_verify", "false"),
        ],
    )
    (profile / "extensions").mkdir(exist_ok=True)
    (profile / "extensions" / "zotero-pmcid-fetcher@iris-advies.com.xpi").write_bytes(
        b"not a zip"
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].result is Result.UNMATCHED


def test_advisory_warns_on_an_app_disabled_recommended_and_an_active_excluded_addon(
    tmp_vault, tmp_path, monkeypatch
):
    """#191: 1.6.0 appDisabled is advisory's warning while plugins passes; an
    active excluded add-on is advisory's."""
    profile = _profile_with(
        tmp_path,
        [
            _addon(BBT, "9.0.68"),
            _addon(
                "zoteroshortdoi@wiernik.org", "1.6.0", active=False, app_disabled=True
            ),
            _addon("zoplicate@chenglongma.com", "5.1.1"),
        ],
        [],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].result is Result.MATCHED
    assert by["advisory"] == doctor.Probe(
        "advisory",
        Result.UNMATCHED,
        "DOI Manager appDisabled (recommended); "
        "Zoplicate active (excluded on harm grounds)",
        facts=(
            ("zoteroshortdoi@wiernik.org", ("appDisabled (recommended)",)),
            ("zoplicate@chenglongma.com", ("active (excluded on harm grounds)",)),
        ),
    )


def test_advisory_leaves_an_app_disabled_required_addon_to_plugins(
    tmp_vault, tmp_path, monkeypatch
):
    """Advisory's appDisabled branch covers recommended only."""
    profile = _profile_with(
        tmp_path, [_addon(BBT, "9.0.68", active=False, app_disabled=True)], []
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].reason == "Better BibTeX appDisabled"
    assert by["advisory"].result is Result.MATCHED


def test_advisory_is_skipped_when_extensions_json_is_the_plugins_fault(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile(tmp_path)
    (profile / "extensions.json").write_text("{not json")
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["advisory"].result is Result.SKIPPED


def test_an_active_build_below_the_floor_fails_plugins(
    tmp_vault, tmp_path, monkeypatch
):
    """#191: the reason shows the installed version; the hashable
    fact does not."""
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68"), _addon("zoteroshortdoi@wiernik.org", "1.7.0-beta")],
        [
            ("extensions.shortdoi.autoretrieve", '"none"'),
            ("extensions.shortdoi.monthly_verify", "false"),
        ],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"] == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        "DOI Manager 1.7.0-beta below 2.2.0",
        facts=(("zoteroshortdoi@wiernik.org", ("below 2.2.0",)),),
    )


@pytest.mark.parametrize(
    ("addon_id", "version", "below"),
    [
        ("zotero-format-metadata@northword.cn", "3.3.2", "4.0.3"),
        ("zotero-format-metadata@northword.cn", "4.0.2", "4.0.3"),
        ("zotero-format-metadata@northword.cn", "4.0.3", None),
        ("zotero-format-metadata@northword.cn", "5.0.1", None),
        ("daeda@mit.edu", "0.2.4", "0.2.5"),
        ("daeda@mit.edu", "0.2.5", None),
    ],
)
def test_a_build_that_registers_the_no_prompt_install_route_is_below_its_floor(
    tmp_path, addon_id, version, below
):
    """#199: Linter for Zotero before 4.0.3 and MarkDB-Connect before 0.2.5
    bundle zotero-plugin-toolkit 5.x and register its `zotero://plugin`
    install route at load; toolkit 6.0.0 removed it."""
    profile = _profile_with(
        tmp_path, [_addon(BBT, "9.0.77"), _addon(addon_id, version)], []
    )
    probe = doctor._plugins_probe(_facts(profile), tmp_path)
    facts = dict(probe.facts).get(addon_id, ())
    floors = [fact for fact in facts if fact.startswith("below ")]
    assert floors == ([] if below is None else [f"below {below}"])
    if below is not None:
        assert probe.result is Result.UNMATCHED
        name = addons.declared().by_id[addon_id].name
        assert f"{name} {version} below {below}" in probe.reason


def test_an_unreadable_version_against_a_floor_fails_plugins(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68"), _addon("zoteroshortdoi@wiernik.org", "v2")],
        [
            ("extensions.shortdoi.autoretrieve", '"none"'),
            ("extensions.shortdoi.monthly_verify", "false"),
        ],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"] == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        "DOI Manager version 'v2' unreadable against floor 2.2.0",
        facts=(
            ("zoteroshortdoi@wiernik.org", ("version unreadable against floor 2.2.0",)),
        ),
    )


def test_bbt_auto_export_into_the_vault_fails_plugins(tmp_vault, tmp_path, monkeypatch):
    """tmp_vault is tmp_path, and path_map maps D:\\Zotero\\ onto it."""
    export = json.dumps(
        {
            "type": "library",
            "path": "D:\\Zotero\\system\\bibliography.json",
            "translatorID": "x",
        }
    )
    elsewhere = json.dumps({"type": "library", "path": "D:\\Zotero\\exports\\a.bib"})
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68")],
        [
            (BBT_GIT.replace("git", "autoExport.abc"), json.dumps(export)),
            (BBT_GIT.replace("git", "autoExport.def"), json.dumps(elsewhere)),
        ],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"] == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        "Better BibTeX auto-export targets system/bibliography.json",
        facts=((BBT, ("auto-export targets system/bibliography.json",)),),
    )


def test_an_unreadable_bbt_auto_export_is_an_outage(tmp_vault, tmp_path, monkeypatch):
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68")],
        [(BBT_GIT.replace("git", "autoExport.bad"), json.dumps("{not json"))],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].result is Result.UNREACHABLE
    assert "autoExport.bad" in by["plugins"].reason


def test_a_broken_bbt_xpi_does_not_mask_a_known_wrong_prefs_js_value(
    tmp_vault, tmp_path, monkeypatch
):
    """Fix round 1, item 4: the xpi is read only when prefs.js lacks `git`."""
    profile = _profile_with(
        tmp_path / "p", [_addon(BBT, "9.0.68")], [(BBT_GIT, '"always"')]
    )
    (profile / "extensions").mkdir()
    (profile / "extensions" / f"{BBT}.xpi").write_bytes(b"not a zip")
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["bbt-git"].result is Result.UNMATCHED


def _exports_probe(tmp_vault, tmp_path, monkeypatch, *paths_out):
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68")],
        [
            (
                BBT_GIT.replace("git", f"autoExport.e{i}"),
                json.dumps(json.dumps({"type": "library", "path": path})),
            )
            for i, path in enumerate(paths_out)
        ],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    return by["plugins"]


def test_an_unresolvable_auto_export_path_is_an_outage_not_a_pass(
    tmp_vault, tmp_path, monkeypatch
):
    """An unmapped drive with wslpath failing is UNREACHABLE."""

    real_run = subprocess.run

    def no_wslpath(argv, *args, **kwargs):
        if argv[0] == "wslpath":
            raise FileNotFoundError("wslpath")
        return real_run(argv, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", no_wslpath)
    probe = _exports_probe(tmp_vault, tmp_path, monkeypatch, "Q:\\elsewhere\\a.bib")
    assert probe.result is Result.UNREACHABLE
    assert "Better BibTeX auto-export path unresolvable: " in probe.reason


def test_a_malformed_machine_json_makes_an_auto_export_unresolvable(
    tmp_vault, tmp_path, monkeypatch
):
    """The machine-config failure is not "outside the vault"."""
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68")],
        [
            (
                BBT_GIT.replace("git", "autoExport.e"),
                json.dumps(json.dumps({"path": "D:\\Zotero\\exports\\a.json"})),
            )
        ],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    probe = doctor._plugins_probe(
        doctor._profile_facts({"zotero_profile": str(profile)}), vault
    )
    assert probe.result is Result.MATCHED  # mapped: exports/a.json is no machine file
    (vault / ".research-vault" / "machine.json").write_text("{not json")
    probe = doctor._plugins_probe(
        doctor._profile_facts({"zotero_profile": str(profile)}), vault
    )
    assert probe.result is Result.UNREACHABLE
    assert "Better BibTeX auto-export path unresolvable: " in probe.reason


def test_a_machine_file_entry_matches_exactly_and_a_folder_by_prefix(
    tmp_vault, tmp_path, monkeypatch
):
    """DP48a: `log.mdx`, `log.md.bak`, `system/bibliography.json.bak` are no hit."""
    near = [
        "D:\\Zotero\\log.mdx",
        "D:\\Zotero\\log.md.bak",
        "D:\\Zotero\\system\\bibliography.json.bak",
        "D:\\Zotero\\wikis\\a.bib",
    ]
    assert (
        _exports_probe(tmp_vault, tmp_path, monkeypatch, *near).result is Result.MATCHED
    )


def test_a_machine_folder_matches_by_prefix(tmp_vault, tmp_path, monkeypatch):
    probe = _exports_probe(
        tmp_vault,
        tmp_path,
        monkeypatch,
        "D:\\Zotero\\log.md",
        "D:\\Zotero\\wiki\\x\\a.json",
    )
    assert probe.facts == (
        (BBT, ("auto-export targets log.md", "auto-export targets wiki/x/a.json")),
    )


def test_a_forward_slash_windows_path_maps_and_a_relative_posix_path_is_no_hit(
    tmp_vault, tmp_path, monkeypatch
):
    """DP48b: `D:/…` is a Windows path; `wiki/a.json` is never resolved
    against the cwd."""
    monkeypatch.chdir(tmp_vault)
    probe = _exports_probe(tmp_vault, tmp_path, monkeypatch, "D:/Zotero/wiki/a.json")
    assert probe.facts == ((BBT, ("auto-export targets wiki/a.json",)),)


def test_a_relative_posix_export_path_is_no_hit(tmp_vault, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_vault)
    probe = _exports_probe(tmp_vault, tmp_path, monkeypatch, "wiki/a.json")
    assert probe.result is Result.MATCHED


def test_an_absolute_posix_export_into_the_vault_is_a_hit(
    tmp_vault, tmp_path, monkeypatch
):
    probe = _exports_probe(
        tmp_vault,
        tmp_path,
        monkeypatch,
        str(tmp_vault / "system" / "bibliography.json"),
    )
    assert probe.facts == ((BBT, ("auto-export targets system/bibliography.json",)),)


def test_a_non_string_version_against_a_floor_is_unreadable_not_a_crash(
    tmp_vault, tmp_path, monkeypatch
):
    """DP48c."""
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68"), _addon("zoteroshortdoi@wiernik.org", 2.2)],
        [
            ("extensions.shortdoi.autoretrieve", '"none"'),
            ("extensions.shortdoi.monthly_verify", "false"),
        ],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["plugins"].facts == (
        ("zoteroshortdoi@wiernik.org", ("version unreadable against floor 2.2.0",)),
    )


@pytest.mark.parametrize(
    "path_map", [[], ["x"], "x"], ids=["empty-list", "list", "str"]
)
def test_a_wrong_shaped_path_map_makes_an_auto_export_unresolvable(
    path_map, tmp_vault, tmp_path, monkeypatch
):
    """Fix round 2: machine.json that parses but has the wrong shape is
    an outage, never a crash."""
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.68")],
        [
            (
                BBT_GIT.replace("git", "autoExport.e"),
                json.dumps(json.dumps({"path": "D:\\Zotero\\a.bib"})),
            )
        ],
    )
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    (vault / ".research-vault" / "machine.json").write_text(
        json.dumps({"path_map": path_map})
    )
    probe = doctor._plugins_probe(
        doctor._profile_facts({"zotero_profile": str(profile)}), vault
    )
    assert probe.result is Result.UNREACHABLE
    assert "Better BibTeX auto-export path unresolvable: " in probe.reason


def test_cold_rows_run_no_network_and_no_repair(tmp_vault, tmp_path, monkeypatch):
    """The subset capture runs. No ZoteroClient is built, scaffold never runs."""
    profile = _profile(tmp_path)
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    # doctor binds scaffold_vault by name at import: patch that binding.
    monkeypatch.setattr(
        doctor, "scaffold_vault", lambda *a, **k: pytest.fail("repair ran")
    )
    monkeypatch.setattr(
        doctor, "ZoteroClient", lambda *a, **k: pytest.fail("network client built")
    )
    rows = doctor.cold_rows(vault)
    assert [p.check for p in rows] == list(doctor.COMPONENT_PROBES)
    assert all(
        p.result is not Result.UNREACHABLE or "zotero" not in p.reason for p in rows
    )


def test_compile_tool_off_pin_carries_a_fact_without_the_installed_sha(
    tmp_path, monkeypatch
):
    """Every UNMATCHED component probe files, so compile-tool's two
    UNMATCHED rows carry one fact; the fact names the pin, never the
    installed sha, so a move between two wrong shas re-fires nothing."""
    expected = ((COMPILE_PLUGIN, ("off pin 32ac5a0",)),)
    for record in ({"gitCommitSha": "deadbeef1234"}, {"gitCommitSha": "0badc0de"}, {}):
        monkeypatch.setattr(
            doctor,
            "_installed_plugins",
            lambda record=record: {COMPILE_PLUGIN: [record]},
        )
        probe = doctor._compile_tool_probe(tmp_path)
        assert probe.result is Result.UNMATCHED
        assert probe.facts == expected
    monkeypatch.setattr(
        doctor,
        "_installed_plugins",
        lambda: {COMPILE_PLUGIN: [{"gitCommitSha": "32ac5a02c4e0"}]},
    )
    assert doctor._compile_tool_probe(tmp_path).facts == ()


def test_an_unreadable_zotero_profile_path_is_an_outage_not_a_crash():
    """Fix round 1: `Path.is_dir()` raises on a name too long (ENAMETOOLONG)
    or a permission-denied parent; that is an outage for every profile
    probe, never an exception out of doctor or capture."""
    hold = doctor._profile_facts({"zotero_profile": "/" + "x" * 5000})
    assert isinstance(hold, doctor._ProfileHold)
    assert hold.result is Result.UNREACHABLE
    assert hold.reason.startswith("zotero_profile unreadable: ")


def test_a_cold_row_that_raises_is_its_own_unmatched_row(tmp_vault, monkeypatch):
    """Fix round 1: one probe raising cannot end the cold rows; it is that
    probe's UNMATCHED row, its fact the exception type alone."""

    def boom(*_a, **_k):
        raise RuntimeError("unexpected /some/path")

    monkeypatch.setattr(doctor, "_plugins_probe", boom)
    rows = doctor.cold_rows(tmp_vault)
    assert [p.check for p in rows] == list(doctor.COMPONENT_PROBES)
    (plugins,) = [p for p in rows if p.check == "plugins"]
    assert plugins == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        "probe raised RuntimeError: unexpected /some/path",
        facts=(("plugins", ("probe raised RuntimeError",)),),
    )


def test_deny_rules_row_compares_the_vault_settings_with_the_roster(tmp_vault):
    import json

    assert doctor._deny_rules_probe(tmp_vault) == doctor.Probe(
        "deny-rules",
        Result.SKIPPED,
        ".claude/settings.json absent — scaffold seeds it",
    )
    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    settings.write_text(
        json.dumps({"permissions": {"deny": doctor.expected_deny_rules()}})
    )
    probe = doctor._deny_rules_probe(tmp_vault)
    assert probe.result is Result.MATCHED
    assert probe.reason == "10 Edit deny rules equal the guard's roster"
    rules = [*doctor.expected_deny_rules()[:-1], "Edit(/daily/**)"]
    settings.write_text(json.dumps({"permissions": {"deny": rules}}))
    probe = doctor._deny_rules_probe(tmp_vault)
    assert probe.result is Result.UNMATCHED
    assert "missing Edit(/wiki/**)" in probe.reason
    assert "extra Edit(/daily/**)" in probe.reason
    settings.write_text("{not json")
    assert doctor._deny_rules_probe(tmp_vault).result is Result.UNMATCHED


def test_deny_rules_reports_extras_only_beside_a_missing_rule(tmp_vault):
    """A complete roster with the person's own Edit rules is MATCHED;
    a missing roster rule lists the missing ones, then the extras."""
    import json

    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    roster = doctor.expected_deny_rules()
    settings.write_text(
        json.dumps({"permissions": {"deny": [*roster, "Edit(/daily/**)"]}})
    )
    probe = doctor._deny_rules_probe(tmp_vault)
    assert probe.result is Result.MATCHED
    assert "daily" not in probe.reason
    settings.write_text(
        json.dumps({"permissions": {"deny": [*roster[:-1], "Edit(/daily/**)"]}})
    )
    probe = doctor._deny_rules_probe(tmp_vault)
    assert (probe.result, probe.reason) == (
        Result.UNMATCHED,
        f"missing {roster[-1]}; extra Edit(/daily/**)",
    )


def test_a_deny_rule_that_is_not_text_never_reaches_the_reason(tmp_vault):
    """A lone surrogate in a rule would crash doctor's print."""
    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    roster = doctor.expected_deny_rules()
    settings.write_text(
        '{"permissions": {"deny": ['
        + ", ".join(f'"{rule}"' for rule in roster[:-1])
        + ', "Edit(/x\\ud800)"]}}'
    )
    probe = doctor._deny_rules_probe(tmp_vault)
    assert probe.result is Result.UNMATCHED
    probe.reason.encode("utf-8")
    assert probe.reason == (
        f"missing {roster[-1]}; extra 1 rule that is not UTF-8 text"
    )


def test_an_unreadable_deny_list_names_the_row_and_the_parse_error(tmp_vault):
    """The unreadable path prints the governed row id and the error that made
    the settings unreadable: a JSON error, or a deny value that is not a list."""
    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    settings.write_text("{not json")
    try:
        json.loads("{not json")
    except json.JSONDecodeError as error:
        parse_error = str(error)
    assert doctor._deny_rules_probe(tmp_vault) == doctor.Probe(
        "deny-rules",
        Result.UNMATCHED,
        f".claude/settings.json unreadable: {parse_error}",
    )
    settings.write_text(json.dumps({"permissions": {"deny": "Edit(/wiki/**)"}}))
    assert doctor._deny_rules_probe(tmp_vault) == doctor.Probe(
        "deny-rules",
        Result.UNMATCHED,
        ".claude/settings.json unreadable: permissions.deny is not a list",
    )


def test_a_missing_roster_rule_row_carries_the_deny_rules_id(tmp_vault):
    """The UNMATCHED roster row is the governed `deny-rules` row, not only its
    reason."""
    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    roster = doctor.expected_deny_rules()
    settings.write_text(
        json.dumps({"permissions": {"deny": [*roster[:-1], "Edit(/daily/**)"]}})
    )
    assert doctor._deny_rules_probe(tmp_vault) == doctor.Probe(
        "deny-rules", Result.UNMATCHED, f"missing {roster[-1]}; extra Edit(/daily/**)"
    )


def test_a_deny_rule_that_is_not_an_edit_rule_is_neither_present_nor_extra(
    tmp_vault,
):
    """Only Edit(...) strings count: a Bash rule does not stand in for a missing
    roster rule and is not listed as an extra; a non-string rule is skipped."""
    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    roster = doctor.expected_deny_rules()
    settings.write_text(
        json.dumps({"permissions": {"deny": [*roster[:-1], "Bash(rm -rf /)"]}})
    )
    assert doctor._deny_rules_probe(tmp_vault) == doctor.Probe(
        "deny-rules", Result.UNMATCHED, f"missing {roster[-1]}"
    )
    settings.write_text(json.dumps({"permissions": {"deny": [*roster, 7]}}))
    assert doctor._deny_rules_probe(tmp_vault).result is Result.MATCHED


def test_two_deny_rules_that_are_not_text_are_counted_in_the_plural(tmp_vault):
    """More than one hidden rule reads "rules that are", never shown."""
    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    roster = doctor.expected_deny_rules()
    settings.write_text(
        '{"permissions": {"deny": ['
        + ", ".join(f'"{rule}"' for rule in roster[:-1])
        + ', "Edit(/x\\ud800)", "Edit(/y\\ud801)"]}}'
    )
    assert doctor._deny_rules_probe(tmp_vault).reason == (
        f"missing {roster[-1]}; extra 2 rules that are not UTF-8 text"
    )


def test_deny_settings_are_read_as_utf8_under_an_ascii_locale(tmp_vault):
    """settings.json is UTF-8 whatever the host locale: under LC_ALL=C (locale
    codec ANSI_X3.4-1968 without UTF-8 mode, checked 2026-11-28) a non-ASCII
    rule is still read and reported as an extra."""
    import os
    import sys

    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    roster = doctor.expected_deny_rules()
    rules = [*roster[:-1], "Edit(/café/**)"]
    settings.write_bytes(
        json.dumps({"permissions": {"deny": rules}}, ensure_ascii=False).encode()
    )
    # The same call in-process: mutmut runs, for each mutant, only the tests
    # its stats phase saw reach the function in-process, and the child's
    # call is invisible to it.
    assert doctor._deny_rules_probe(tmp_vault).reason == (
        f"missing {roster[-1]}; extra Edit(/café/**)"
    )
    env = {**os.environ, "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
    env["LC_ALL"] = "C"
    child = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; from pathlib import Path; from research_vault import doctor;"
                " p = doctor._deny_rules_probe(Path(sys.argv[1]));"
                " print(ascii((p.result.name, p.reason)))"
            ),
            str(tmp_vault),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert child.stdout.strip() == ascii(
        ("UNMATCHED", f"missing {roster[-1]}; extra Edit(/café/**)")
    )


def _seeded_vault(tmp_path):
    vault = tmp_path / "vault"
    scaffold.scaffold_vault(vault, with_obsidian=True)
    (vault / ".research-vault" / "machine.json").write_text(
        json.dumps({"mailto": "e@example.edu"})
    )
    return vault


def test_obsidian_probe_passes_a_fresh_seed_with_no_notes(tmp_path):
    vault = _seeded_vault(tmp_path)
    probe = doctor._obsidian_probe(vault, {})
    assert probe == doctor.Probe(
        "obsidian",
        Result.MATCHED,
        ".obsidian: every declared key holds; no drift from the seed",
    )


def test_obsidian_probe_notes_a_version_bump_and_core_drift_but_fails_only_a_declared_key(
    tmp_path,
):
    vault = _seeded_vault(tmp_path)
    manifest = vault / ".obsidian" / "plugins" / "dataview" / "manifest.json"
    manifest.write_text(
        json.dumps({**json.loads(manifest.read_text()), "version": "0.5.69"})
    )
    core = vault / ".obsidian" / "core-plugins.json"
    core.write_text(json.dumps({**json.loads(core.read_text()), "slides": False}))
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.MATCHED
    assert "dataview pinned 0.5.68, installed 0.5.69" in probe.reason
    assert "core-plugins.json drifts: slides=false" in probe.reason
    core.write_text(json.dumps({**json.loads(core.read_text()), "sync": True}))
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.UNMATCHED
    assert probe.reason == "Core core-plugins.json sync=true (accepted false)"
    # The hashed fact keys off the setting, never its value.
    assert probe.facts == (("core", ("core-plugins.json sync not accepted (false)",)),)


def test_obsidian_probe_judges_a_data_json_key_only_on_an_enabled_plugin(tmp_path):
    vault = _seeded_vault(tmp_path)
    data = vault / ".obsidian" / "plugins" / "dataview" / "data.json"
    data.write_text(json.dumps({"enableDataviewJs": True}))
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.UNMATCHED
    assert (
        probe.reason
        == "Dataview data.json enableDataviewJs=true (accepted false, unset)"
    )
    assert probe.facts == (
        ("dataview", ("data.json enableDataviewJs not accepted (false, unset)",)),
    )
    enabled = vault / ".obsidian" / "community-plugins.json"
    enabled.write_text(
        json.dumps([p for p in json.loads(enabled.read_text()) if p != "dataview"])
    )
    # a disabled plugin's key is not judged
    assert doctor._obsidian_probe(vault, {}).result is Result.MATCHED


def test_obsidian_probe_is_unreachable_on_a_truncated_config_file(tmp_path):
    """Obsidian rewrites these files non-atomically; a 0-byte or
    half-written file is an outage to read again, never a verdict."""
    vault = _seeded_vault(tmp_path)
    data = vault / ".obsidian" / "plugins" / "dataview" / "data.json"
    data.write_text('{"enableDataviewJs": fal')
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.UNREACHABLE
    assert "plugins/dataview/data.json" in probe.reason
    data.write_text("{}")
    (vault / ".obsidian" / "community-plugins.json").write_text("")
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.UNREACHABLE
    assert "community-plugins.json" in probe.reason


def test_obsidian_probe_fails_a_config_file_of_the_wrong_json_type(tmp_path):
    """A file that parses but is not the type Obsidian writes is never cleared
    by a re-read: a finding, not an outage; the hashed fact names the file."""
    vault = _seeded_vault(tmp_path)
    enabled = vault / ".obsidian" / "community-plugins.json"
    seeded = enabled.read_text()
    enabled.write_text("{}")
    probe = doctor._obsidian_probe(vault, {})
    fact = "community-plugins.json malformed (expected a JSON list)"
    assert probe == doctor.Probe(
        "obsidian", Result.UNMATCHED, f"Core {fact}", facts=(("core", (fact,)),)
    )
    config = {}
    assert doctor._excluded_obsidian_plugins(vault, config) is None  # unread
    enabled.write_text(seeded)
    (vault / ".obsidian" / "plugins" / "dataview" / "manifest.json").write_text("[]")
    probe = doctor._obsidian_probe(vault, {})
    fact = "plugins/dataview/manifest.json malformed (expected a JSON dict)"
    assert probe == doctor.Probe(
        "obsidian", Result.UNMATCHED, f"Dataview {fact}", facts=(("dataview", (fact,)),)
    )


_LINK_FACT = 'app.json newLinkFormat not accepted ("absolute")'
_LINK_SHOWN = 'app.json newLinkFormat="shortest" (accepted "absolute")'


def _with_a_core_failure(vault):
    app = vault / ".obsidian" / "app.json"
    app.write_text(
        json.dumps({**json.loads(app.read_text()), "newLinkFormat": "shortest"})
    )


@pytest.mark.parametrize(
    "relative",
    [
        "community-plugins.json",
        "core-plugins.json",
        "plugins/dataview/manifest.json",
        "plugins/dataview/data.json",
    ],
)
def test_obsidian_probe_keeps_a_failure_beside_an_unreadable_file(tmp_path, relative):
    """The outage is `unread`, its text what the UNREACHABLE row alone would
    say, so an ack of it is the same ack with or without the failure."""
    vault = _seeded_vault(tmp_path)
    (vault / ".obsidian" / relative).write_text('{"a":')
    alone = doctor._obsidian_probe(vault, {})
    assert alone.result is Result.UNREACHABLE
    assert alone.reason.count(relative) == 1
    _with_a_core_failure(vault)
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian",
        Result.UNMATCHED,
        f"Core {_LINK_SHOWN}",
        facts=(("core", (_LINK_FACT,)),),
        unread=(alone.reason,),
    )


def test_obsidian_probe_names_every_file_it_could_not_read(tmp_path):
    vault = _seeded_vault(tmp_path)
    plugins = vault / ".obsidian" / "plugins"
    (plugins / "calendar" / "manifest.json").write_text("")
    (plugins / "dataview" / "data.json").write_text("")
    fault = "Expecting value: line 1 column 1 (char 0)"
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian",
        Result.UNREACHABLE,
        (
            ".obsidian: config unreadable, read again: "
            f"plugins/calendar/manifest.json: {fault}; "
            f"plugins/dataview/data.json: {fault}"
        ),
    )


def test_obsidian_probe_keeps_a_failure_beside_a_misshapen_file(tmp_path):
    vault = _seeded_vault(tmp_path)
    _with_a_core_failure(vault)
    (vault / ".obsidian" / "plugins" / "dataview" / "manifest.json").write_text("[]")
    fact = "plugins/dataview/manifest.json malformed (expected a JSON dict)"
    assert doctor._obsidian_probe(vault, {}).facts == (
        ("dataview", (fact,)),
        ("core", (_LINK_FACT,)),
    )


@pytest.mark.parametrize("broken", ["", "[]"])
def test_obsidian_probe_judges_no_core_plugin_whose_state_it_could_not_read(
    tmp_path, broken
):
    """With `core-plugins.json` unread, whether daily notes is on is unknown:
    neither its settings file nor a key of the broken file is a finding."""
    vault = _seeded_vault(tmp_path)
    folder = vault / ".obsidian"
    (folder / "daily-notes.json").write_text("{}")
    assert doctor._obsidian_probe(vault, {}).facts[0][1][0].startswith("daily-notes")
    (folder / "core-plugins.json").write_text(broken)
    fact = "core-plugins.json malformed (expected a JSON dict)"
    assert doctor._obsidian_probe(vault, {}).facts == (
        (("core", (fact,)),) if broken else ()
    )


def test_obsidian_probe_reads_a_recommended_manifest_for_presence_only(tmp_path):
    vault = _seeded_vault(tmp_path)
    manifest = vault / ".obsidian" / "plugins" / "omnisearch" / "manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text('{"id": "omni')
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.MATCHED
    assert "recommended plugin omnisearch installed" in probe.reason


def test_obsidian_probe_reads_the_configured_folder_and_skips_an_absent_one(tmp_path):
    vault = _seeded_vault(tmp_path)
    (vault / ".obsidian").rename(vault / "obsidian-work")
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian", Result.SKIPPED, ".obsidian absent"
    )
    probe = doctor._obsidian_probe(vault, {"obsidian_config_dir": "obsidian-work"})
    assert probe.result is Result.MATCHED
    assert probe.reason.startswith("obsidian-work:")


def test_obsidian_probe_reports_recommended_and_excluded_plugins_present(tmp_path):
    vault = _seeded_vault(tmp_path)
    (vault / ".obsidian" / "plugins" / "omnisearch" / "manifest.json").write_text(
        json.dumps({"id": "omnisearch", "version": "1.31.0"})
    )
    enabled = vault / ".obsidian" / "community-plugins.json"
    enabled.write_text(
        json.dumps([*json.loads(enabled.read_text()), "omnisearch", "obsidian-git"])
    )
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.MATCHED
    assert "recommended plugin omnisearch installed" in probe.reason
    assert "excluded plugin obsidian-git enabled" in probe.reason


def test_advisory_warns_on_an_enabled_excluded_obsidian_plugin(tmp_path):
    """An excluded plugin in community-plugins.json is an advisory fact,
    whatever the Zotero profile's state; advisory is warn-only and holds
    nothing."""
    vault = _seeded_vault(tmp_path)
    enabled = vault / ".obsidian" / "community-plugins.json"
    enabled.write_text(json.dumps([*json.loads(enabled.read_text()), "obsidian-git"]))
    config, _machine = doctor._machine_config(vault)
    probe = doctor._advisory_probe(doctor._profile_facts(config), vault, config)
    assert probe == doctor.Probe(
        "advisory",
        Result.UNMATCHED,
        # the Zotero half's hold rides along in the reason, never as a fact
        "Git enabled (excluded Obsidian plugin); zotero_profile not configured",
        facts=(("obsidian-git", ("enabled (excluded Obsidian plugin)",)),),
    )
    (vault / ".obsidian").rename(vault / "work")
    config = {**config, "obsidian_config_dir": "work"}
    probe = doctor._advisory_probe(doctor._profile_facts(config), vault, config)
    assert probe.result is Result.UNMATCHED
    enabled = vault / "work" / "community-plugins.json"
    enabled.write_text(
        json.dumps([p for p in json.loads(enabled.read_text()) if p != "obsidian-git"])
    )
    profile = doctor._profile_facts(config)
    # no Obsidian fact left: the Zotero half's row comes back unchanged
    assert doctor._advisory_probe(profile, vault, config) == doctor._advisory_addons(
        profile
    )


def test_obsidian_probe_skips_a_core_plugins_settings_file_while_it_is_off(tmp_path):
    """`<id>.json` is the core plugin `<id>`'s settings (`readConfigJson(
    this.instance.id)`, app.js 1.15.1); while it is off its keys are not judged
    and the drift note names it. `app.json` belongs to no plugin."""
    vault = _seeded_vault(tmp_path)
    folder = vault / ".obsidian"
    (folder / "zk-prefixer.json").write_text(json.dumps({"folder": ""}))
    probe = doctor._obsidian_probe(vault, {})
    assert probe.reason == 'Core zk-prefixer.json folder="" (accepted "inbox")'
    core = folder / "core-plugins.json"
    core.write_text(json.dumps({**json.loads(core.read_text()), "zk-prefixer": False}))
    probe = doctor._obsidian_probe(vault, {})
    assert probe == doctor.Probe(
        "obsidian",
        Result.MATCHED,
        ".obsidian: core-plugins.json drifts: zk-prefixer=false",
    )
    # an id missing from core-plugins.json takes Obsidian's default: the Unique
    # note creator has no defaultOn in 1.15.1, so it is off and not judged;
    # Daily notes defaults on, so its file is judged
    seeded = json.loads(core.read_text())
    del seeded["zk-prefixer"]
    core.write_text(json.dumps(seeded))
    assert doctor._obsidian_probe(vault, {}).result is Result.MATCHED
    del seeded["daily-notes"]
    core.write_text(json.dumps(seeded))
    (folder / "daily-notes.json").write_text(json.dumps({"folder": ""}))
    probe = doctor._obsidian_probe(vault, {})
    assert probe.reason == 'Core daily-notes.json folder="" (accepted "daily")'
    (folder / "daily-notes.json").write_text(json.dumps({"folder": "daily"}))
    (folder / "zk-prefixer.json").write_text(json.dumps({"folder": "inbox"}))
    (folder / "app.json").write_text(json.dumps({"useMarkdownLinks": False}))
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.UNMATCHED
    assert "Core app.json useMarkdownLinks=false (accepted true)" in probe.reason


def test_core_plugin_off_reads_the_stem_against_the_seeds_core_ids():
    seed = {"daily-notes": True, "zk-prefixer": True}
    assert doctor._core_plugin_off("daily-notes.json", seed, {"daily-notes": False})
    assert not doctor._core_plugin_off("daily-notes.json", seed, {"daily-notes": True})
    assert not doctor._core_plugin_off("daily-notes.json", seed, {})  # defaultOn
    assert doctor._core_plugin_off("zk-prefixer.json", seed, {})  # no defaultOn
    assert not doctor._core_plugin_off("zk-prefixer.json", seed, {"zk-prefixer": True})
    assert not doctor._core_plugin_off("app.json", seed, {"app": False})
    assert not doctor._core_plugin_off("core-plugins.json", seed, {})


@pytest.mark.parametrize(
    ("core_id", "result"),
    [
        # Obsidian 1.15.1: publish has no defaultOn, markdown-importer is no
        # longer a core plugin; sync, canvas and properties default on
        ("publish", Result.MATCHED),
        ("markdown-importer", Result.MATCHED),
        ("sync", Result.UNMATCHED),
        ("canvas", Result.UNMATCHED),
        ("properties", Result.UNMATCHED),
    ],
)
def test_a_core_row_accepts_unset_only_where_obsidians_default_is_off(
    tmp_path, core_id, result
):
    vault = _seeded_vault(tmp_path)
    core = vault / ".obsidian" / "core-plugins.json"
    seeded = json.loads(core.read_text())
    del seeded[core_id]
    core.write_text(json.dumps(seeded))
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is result
    if result is Result.UNMATCHED:
        assert (
            probe.reason == f"Core core-plugins.json {core_id}=unset (accepted false)"
        )


def test_obsidian_probe_reads_no_manifest_behind_a_disabled_seeded_plugin(tmp_path):
    """A seeded plugin that is off is skipped whole, its manifest too: a
    corrupt manifest is judged only when the plugin is enabled."""
    vault = _seeded_vault(tmp_path)
    folder = vault / ".obsidian"
    (folder / "plugins" / "dataview" / "manifest.json").write_text('{"id": "data')
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.UNREACHABLE
    assert "plugins/dataview/manifest.json" in probe.reason
    enabled = folder / "community-plugins.json"
    enabled.write_text(
        json.dumps([p for p in json.loads(enabled.read_text()) if p != "dataview"])
    )
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian",
        Result.MATCHED,
        ".obsidian: every declared key holds; no drift from the seed",
    )
    (folder / "plugins" / "dataview" / "manifest.json").write_text(
        json.dumps({"id": "dataview", "version": "0.0.1"})
    )
    assert "dataview pinned" not in doctor._obsidian_probe(vault, {}).reason


@pytest.mark.parametrize("unread", ["", "{}"])
def test_advisory_claims_nothing_of_an_obsidian_half_it_could_not_read(
    tmp_vault, tmp_path, monkeypatch, unread
):
    """An unreadable or misshapen community-plugins.json is the obsidian
    row's finding; advisory's MATCHED reason says it did not read that half."""
    profile = _profile_with(tmp_path, [_addon(BBT, "9.0.68")], [])
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    (vault / ".obsidian").mkdir(exist_ok=True)
    (vault / ".obsidian" / "community-plugins.json").write_text(unread)
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["advisory"] == doctor.Probe(
        "advisory",
        Result.MATCHED,
        "no appDisabled recommended add-on, no active excluded add-on; "
        "Obsidian half not read, see the obsidian row",
    )
    assert by["obsidian"].result in {Result.UNREACHABLE, Result.UNMATCHED}
    (vault / ".obsidian" / "community-plugins.json").write_text("[]")
    by = {p.check: p for p in doctor.doctor(vault, client=_ready_client(monkeypatch))}
    assert by["advisory"].reason.endswith(", no enabled excluded Obsidian plugin")


def test_advisory_marks_a_held_zotero_half_when_the_obsidian_half_is_unread(
    tmp_path,
):
    vault = _seeded_vault(tmp_path)
    (vault / ".obsidian" / "community-plugins.json").write_text("")
    config, _machine = doctor._machine_config(vault)
    probe = doctor._advisory_probe(doctor._profile_facts(config), vault, config)
    held = doctor._advisory_addons(doctor._profile_facts(config))
    assert probe == held._replace(
        reason=held.reason + "; Obsidian half not read, see the obsidian row"
    )


def test_compile_tool_probe_reads_the_vaults_mode(tmp_vault, monkeypatch):
    monkeypatch.setattr(
        doctor,
        "_installed_plugins",
        lambda: {COMPILE_PLUGIN: [{"gitCommitSha": "32ac5a02c4e0"}]},
    )
    assert (
        doctor._compile_tool_probe(tmp_vault).reason
        == f"{COMPILE_PLUGIN} at 32ac5a0; mode generic (no .vault-meta/mode.json)"
    )
    meta = tmp_vault / ".vault-meta"
    meta.mkdir()
    (meta / "mode.json").write_text(json.dumps({"mode": "generic"}))
    assert doctor._compile_tool_probe(tmp_vault) == doctor.Probe(
        "compile-tool", Result.MATCHED, f"{COMPILE_PLUGIN} at 32ac5a0; mode generic"
    )
    # wiki-mode.py:156,160 reads a missing key as generic
    (meta / "mode.json").write_text("{}")
    assert doctor._compile_tool_probe(tmp_vault) == doctor.Probe(
        "compile-tool", Result.MATCHED, f"{COMPILE_PLUGIN} at 32ac5a0; mode generic"
    )
    (meta / "mode.json").write_text(json.dumps({"mode": "lyt"}))
    probe = doctor._compile_tool_probe(tmp_vault)
    assert probe.result is Result.UNMATCHED
    assert "mode lyt, the vault runs generic" in probe.reason
    # The fact names generic, never the mode found.
    assert probe.facts == ((COMPILE_PLUGIN, ("mode not generic",)),)
    (meta / "mode.json").write_text("{bad")
    probe = doctor._compile_tool_probe(tmp_vault)
    assert probe.result is Result.UNMATCHED
    assert probe.facts == ((COMPILE_PLUGIN, ("mode.json unreadable",)),)
    monkeypatch.setattr(
        doctor,
        "_installed_plugins",
        lambda: {COMPILE_PLUGIN: [{"gitCommitSha": "deadbeef"}]},
    )
    probe = doctor._compile_tool_probe(tmp_vault)
    assert probe.reason == (
        f"{COMPILE_PLUGIN} at deadbee, pin is 32ac5a0; mode.json unreadable"
    )
    assert probe.facts == (
        (COMPILE_PLUGIN, ("off pin 32ac5a0", "mode.json unreadable")),
    )


def _declined_vault(tmp_path):
    """A vault scaffolded without the seed, then opened in Obsidian, which wrote
    its own `.obsidian/`: an empty `app.json` and a minimal `core-plugins.json`."""
    vault = tmp_path / "vault"
    scaffold.scaffold_vault(vault)
    (vault / ".research-vault" / "machine.json").write_text(
        json.dumps({"mailto": "e@example.edu"})
    )
    (vault / ".obsidian").mkdir()
    (vault / ".obsidian" / "app.json").write_text("{}")
    (vault / ".obsidian" / "core-plugins.json").write_text(
        json.dumps({"file-explorer": True, "sync": True})
    )
    return vault


def test_obsidian_probe_skips_core_rows_when_the_seed_was_declined(
    tmp_path, monkeypatch
):
    """#314: with no seed record, Obsidian's own Core settings are not a
    finding. Doctor exits 0 and capture files no `obsidian` record."""
    import research_vault.__main__ as cli
    from research_vault import capture

    vault = _declined_vault(tmp_path)
    probe = doctor._obsidian_probe(vault, {})
    assert probe == doctor.Probe(
        "obsidian", Result.SKIPPED, ".obsidian: seed declined, Core settings not judged"
    )
    monkeypatch.setattr(
        cli, "doctor", lambda vault_root, client: [doctor._obsidian_probe(vault, {})]
    )
    assert cli.main(["doctor", "--vault", str(vault)]) == 0
    assert [
        row for row in capture._component_findings(vault) if row.check == "obsidian"
    ] == []
    # the same files in a seeded vault are findings
    (vault / scaffold.OBSIDIAN_SEED_RECORD).write_text("{}\n")
    assert doctor._obsidian_probe(vault, {}).result is Result.UNMATCHED


def test_a_declined_seed_still_judges_an_installed_plugin(tmp_path):
    """Plugin rows are judged whenever the plugin is installed."""
    vault = _declined_vault(tmp_path)
    folder = vault / ".obsidian"
    (folder / "community-plugins.json").write_text(json.dumps(["dataview"]))
    plugin = folder / "plugins" / "dataview"
    plugin.mkdir(parents=True)
    (plugin / "manifest.json").write_text(
        json.dumps({"id": "dataview", "version": "0.5.68"})
    )
    (plugin / "data.json").write_text(json.dumps({"enableDataviewJs": True}))
    probe = doctor._obsidian_probe(vault, {})
    assert probe.result is Result.UNMATCHED
    assert probe.facts == (
        ("dataview", ("data.json enableDataviewJs not accepted (false, unset)",)),
    )
    (plugin / "data.json").write_text("{}")
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian",
        Result.MATCHED,
        ".obsidian: seed declined, Core settings not judged",
    )


def test_cold_rows_carry_the_obsidian_row_capture_files(tmp_path):
    """`obsidian` is a cold component row, read from machine.json's folder."""
    from research_vault import inbox

    vault = _seeded_vault(tmp_path)
    data = vault / ".obsidian" / "plugins" / "dataview" / "data.json"
    data.write_text(json.dumps({"enableDataviewJs": True}))
    (row,) = [p for p in doctor.cold_rows(vault) if p.check == "obsidian"]
    assert row.result is Result.UNMATCHED
    assert row.facts[0][0] == "dataview"
    assert "obsidian" in inbox.COMPONENT_CHECKS


# The probes' outage rows, ids and joins, read directly.


def _facts(profile):
    return doctor._ProfileFacts(
        profile, addons.read_prefs(profile), addons.unreadable_pref_lines(profile)
    )


def _bbt_profile(tmp_path, prefs_lines=(), extra="", xpis=()):
    profile = _profile_with(
        tmp_path / "bbt", [_addon(BBT, "9.0.77")], list(prefs_lines), xpis
    )
    if extra:
        with (profile / "prefs.js").open("a") as prefs:
            prefs.write(extra)
    return _facts(profile)


def test_bbt_git_names_an_unreadable_prefs_js_line_naming_the_key(tmp_path):
    facts = _bbt_profile(tmp_path, extra=f"user_pref({BBT_GIT}, 'off');\n")
    assert doctor._bbt_git_probe(facts, tmp_path) == doctor.Probe(
        "bbt-git", Result.UNREACHABLE, f"prefs.js line naming {BBT_GIT} unreadable"
    )
    # the key minus Better BibTeX's prefix names it too
    facts = _bbt_profile(tmp_path / "rel", extra="user_pref(git, 'off');\n")
    assert doctor._bbt_git_probe(facts, tmp_path) == doctor.Probe(
        "bbt-git", Result.UNREACHABLE, f"prefs.js line naming {BBT_GIT} unreadable"
    )


def test_bbt_git_reads_past_an_unreadable_line_that_names_no_git_key(tmp_path):
    facts = _bbt_profile(tmp_path, extra="user_pref(garbage, 1);\n")
    assert doctor._bbt_git_probe(facts, tmp_path) == doctor.Probe(
        "bbt-git", Result.MATCHED, "git unset"
    )


def test_bbt_git_reads_a_known_value_beside_an_unreadable_line_naming_it(tmp_path):
    facts = _bbt_profile(
        tmp_path, [(BBT_GIT, '"off"')], extra=f"user_pref({BBT_GIT}, 'x');\n"
    )
    assert doctor._bbt_git_probe(facts, tmp_path) == doctor.Probe(
        "bbt-git", Result.MATCHED, "git=off"
    )


def test_bbt_git_reads_the_default_through_the_prefix_and_names_only_its_own_line(
    tmp_path,
):
    """A broken xpi line naming `git` minus the prefix is an outage; a broken
    line about another key costs nothing."""
    facts = _bbt_profile(tmp_path, xpis=[(BBT, {"prefs.js": "pref(git, 'off')\n"})])
    probe = doctor._bbt_git_probe(facts, tmp_path)
    assert (probe.check, probe.result) == ("bbt-git", Result.UNREACHABLE)
    assert probe.reason.startswith("Better BibTeX defaults unreadable: ")
    facts = _bbt_profile(
        tmp_path / "other",
        xpis=[(BBT, {"prefs.js": 'pref(other, 1)\npref("git", "off")\n'})],
    )
    assert doctor._bbt_git_probe(facts, tmp_path) == doctor.Probe(
        "bbt-git", Result.MATCHED, "git=off"
    )


def test_bbt_git_config_without_a_git_config_file_passes_and_says_so(tmp_path):
    facts = _bbt_profile(tmp_path, [(BBT_GIT, '"config"')])
    plain = tmp_path / "plain"
    plain.mkdir()
    assert doctor._bbt_git_probe(facts, plain) == doctor.Probe(
        "bbt-git",
        Result.MATCHED,
        "git=config, no Better BibTeX opt-in in .git/config",
    )


def test_bbt_git_names_a_git_config_it_cannot_read(tmp_path):
    facts = _bbt_profile(tmp_path, [(BBT_GIT, '"config"')])
    vault = tmp_path / "v"
    (vault / ".git" / "config").mkdir(parents=True)
    try:
        (vault / ".git" / "config").read_text(encoding="utf-8")
    except OSError as error:
        expected = f".git/config unreadable: {error}"
    assert doctor._bbt_git_probe(facts, vault) == doctor.Probe(
        "bbt-git", Result.UNREACHABLE, expected
    )


def _gitfile_vault(tmp_path, kind):
    """A vault whose `.git` is a file, and the config git reads there."""

    def git(cwd, *args):
        subprocess.run(
            ["git", "-c", "protocol.file.allow=always", *args], cwd=cwd, check=True
        )

    main = tmp_path / "main"
    scaffold.scaffold_vault(main)
    if kind == "separate":
        git(main, "init", "-q", "--separate-git-dir", str(tmp_path / "gitdir"))
        return main, tmp_path / "gitdir" / "config"
    if kind == "linked":
        git(main, "worktree", "add", "-q", "-b", "side", str(tmp_path / "linked"))
        return tmp_path / "linked", main / ".git" / "config"
    parent = tmp_path / "parent"
    parent.mkdir()
    git(parent, "init", "-q")
    git(parent, "submodule", "--quiet", "add", str(main), "v")
    return parent / "v", parent / ".git" / "modules" / "v" / "config"


@pytest.mark.parametrize("kind", ["linked", "submodule", "separate"])
def test_bbt_git_judges_the_config_git_uses_when_dot_git_is_a_file(tmp_path, kind):
    """A linked worktree, a submodule and a separate git directory hold no
    `.git/config`; git reads the common directory's."""
    facts = _bbt_profile(tmp_path, [(BBT_GIT, '"config"')])
    vault, config = _gitfile_vault(tmp_path, kind)
    assert (vault / ".git").is_file()
    assert doctor._bbt_git_probe(facts, vault) == doctor.Probe(
        "bbt-git",
        Result.MATCHED,
        f"git=config, no Better BibTeX opt-in in {config}",
    )
    with config.open("a") as opened:
        opened.write(BBT_OPT_IN)
    assert doctor._bbt_git_probe(facts, vault) == doctor.Probe(
        "bbt-git",
        Result.UNMATCHED,
        "git=config — Better BibTeX may run git inside an export target",
        facts=((BBT, ("git not accepted",)),),
    )


def test_bbt_git_is_an_outage_when_git_cannot_follow_the_git_file(
    tmp_path, monkeypatch
):
    """Neither a dangling `.git` file nor a missing git reads as no opt-in."""
    facts = _bbt_profile(tmp_path, [(BBT_GIT, '"config"')])
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / ".git").write_text(f"gitdir: {tmp_path / 'gone'}\n")
    probe = doctor._bbt_git_probe(facts, vault)
    assert probe.result is Result.UNREACHABLE
    assert probe.reason.startswith(".git/config unreadable: fatal: not a git repo")

    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(doctor, "_git", no_git)
    assert doctor._bbt_git_probe(facts, vault) == doctor.Probe(
        "bbt-git", Result.UNREACHABLE, ".git/config unreadable: git"
    )


def _ascii_locale(monkeypatch):
    """A host whose locale codec is ASCII, in process: pathlib resolves an
    omitted encoding through io.text_encoding, so a reader that names none
    reads ASCII and a non-ASCII byte raises."""
    import io

    real = io.text_encoding
    monkeypatch.setattr(
        io,
        "text_encoding",
        lambda encoding, *a: "ascii" if encoding is None else real(encoding),
    )


def test_git_config_prefs_js_and_settings_are_read_as_utf8_under_an_ascii_locale(
    tmp_path, tmp_vault, monkeypatch
):
    """Each file is UTF-8 whatever the host locale."""
    profile = _profile_with(tmp_path / "p", [_addon(BBT, "9.0.77")], [])
    (profile / "prefs.js").write_bytes(
        f'// café\nuser_pref("{BBT_GIT}", "config");\n'.encode()
    )
    vault = tmp_path / "v"
    (vault / ".git").mkdir(parents=True)
    (vault / ".git" / "config").write_bytes(f"# café\n{BBT_OPT_IN}".encode())
    settings = tmp_vault / ".claude" / "settings.json"
    settings.parent.mkdir()
    roster = doctor.expected_deny_rules()
    settings.write_bytes(
        json.dumps(
            {"permissions": {"deny": [*roster[:-1], "Edit(/café/**)"]}},
            ensure_ascii=False,
        ).encode()
    )
    _ascii_locale(monkeypatch)
    facts = doctor._ProfileFacts(
        profile, addons.read_prefs(profile), addons.unreadable_pref_lines(profile)
    )
    assert doctor._bbt_git_probe(facts, vault).result is Result.UNMATCHED
    assert doctor._deny_rules_probe(tmp_vault) == doctor.Probe(
        "deny-rules",
        Result.UNMATCHED,
        f"missing {roster[-1]}; extra Edit(/café/**)",
    )


def _declaring(monkeypatch, *rows):
    """A declaration with only these (name, id, need) add-ons and no settings."""
    declaration = addons.Declaration(
        [
            addons.Addon(name, addon_id, need, None, None, "w")
            for name, addon_id, need in rows
        ],
        [],
    )
    monkeypatch.setattr(addons, "declared", lambda: declaration)


def test_plugins_skips_an_excluded_row_wherever_it_sits_in_the_table(
    tmp_path, monkeypatch
):
    _declaring(
        monkeypatch,
        ("Gone", "gone@x", "excluded"),
        ("Better BibTeX", BBT, "required"),
    )
    facts = _facts(_profile_with(tmp_path / "a", [_addon(BBT, "9.0.77")], []))
    assert doctor._plugins_probe(facts, tmp_path) == doctor.Probe(
        "plugins", Result.MATCHED, f"{BBT} active"
    )
    facts = _facts(_profile_with(tmp_path / "b", [], []))
    assert doctor._plugins_probe(facts, tmp_path) == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        "Better BibTeX missing",
        facts=((BBT, ("missing",)),),
    )


def test_plugins_joins_two_failures_and_two_outages_with_a_semicolon(
    tmp_path, monkeypatch
):
    _declaring(
        monkeypatch,
        ("Better BibTeX", BBT, "required"),
        ("Other", "other@x", "required"),
    )
    facts = _facts(_profile_with(tmp_path / "a", [], []))
    assert doctor._plugins_probe(facts, tmp_path).reason == (
        "Better BibTeX missing; Other missing"
    )
    monkeypatch.undo()
    profile = _profile_with(
        tmp_path / "b",
        [_addon(BBT, "9.0.77"), _addon("zoteroshortdoi@wiernik.org", "2.2.0")],
        [],
    )
    with (profile / "prefs.js").open("a") as prefs:
        prefs.write(
            "user_pref(extensions.shortdoi.autoretrieve, 'none');\n"
            "user_pref(extensions.shortdoi.monthly_verify, false);\n"
        )
    assert doctor._plugins_probe(_facts(profile), tmp_path) == doctor.Probe(
        "plugins",
        Result.UNREACHABLE,
        "DOI Manager: prefs.js line naming extensions.shortdoi.autoretrieve "
        "unreadable; DOI Manager: prefs.js line naming "
        "extensions.shortdoi.monthly_verify unreadable",
    )


def test_a_setting_out_of_reach_does_not_end_the_add_ons_other_settings(tmp_path):
    """An unreadable line, or a default that will not read, puts that one
    setting out of reach; the add-on's next setting is still judged."""
    doi = "zoteroshortdoi@wiernik.org"
    profile = _profile_with(
        tmp_path / "a",
        [_addon(BBT, "9.0.77"), _addon(doi, "2.2.0")],
        [("extensions.shortdoi.monthly_verify", "true")],
    )
    with (profile / "prefs.js").open("a") as prefs:
        prefs.write("user_pref(extensions.shortdoi.autoretrieve, 'none');\n")
    assert doctor._plugins_probe(_facts(profile), tmp_path) == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        "DOI Manager extensions.shortdoi.monthly_verify=true (accepted false)",
        facts=((doi, ("extensions.shortdoi.monthly_verify not accepted (false)",)),),
        unread=(
            (
                "DOI Manager: prefs.js line naming "
                "extensions.shortdoi.autoretrieve unreadable"
            ),
        ),
    )
    pmcid = "zotero-pmcid-fetcher@iris-advies.com"
    profile = _profile_with(
        tmp_path / "b",
        [_addon(BBT, "9.0.77"), _addon(pmcid)],
        [("extensions.zotero.pmcid.tags", "true")],
    )
    (profile / "extensions").mkdir()
    (profile / "extensions" / f"{pmcid}.xpi").write_bytes(b"not a zip")
    probe = doctor._plugins_probe(_facts(profile), tmp_path)
    assert (probe.result, probe.facts) == (
        Result.UNMATCHED,
        ((pmcid, ("extensions.zotero.pmcid.tags not accepted (false)",)),),
    )


def test_plugins_names_every_accepted_literal_of_a_failing_setting(tmp_path):
    counts = "zotero-citation-counts@tangzhao20"
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.77"), _addon(counts)],
        [("extensions.citationcounts.autoretrieve", '"long"')],
    )
    assert doctor._plugins_probe(_facts(profile), tmp_path).reason == (
        'Citation counts extensions.citationcounts.autoretrieve="long" '
        '(accepted "none", unset)'
    )


def test_plugins_reads_a_default_past_a_broken_line_about_another_key(tmp_path):
    pmcid = "zotero-pmcid-fetcher@iris-advies.com"
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.77"), _addon(pmcid)],
        [("extensions.zotero.pmcid.tags", "false")],
        xpis=[
            (
                pmcid,
                {
                    "prefs.js": "pref(extensions.other.x, 1);\n"
                    'pref("extensions.zotero.pmcid.auto", false);\n'
                },
            )
        ],
    )
    assert doctor._plugins_probe(_facts(profile), tmp_path).result is Result.MATCHED


def test_advisory_names_the_plugins_rows_fault_when_extensions_json_is_malformed(
    tmp_path,
):
    profile = _profile(tmp_path)
    (profile / "extensions.json").write_text("{not json")
    try:
        json.loads("{not json")
    except ValueError as error:
        expected = f"plugins row carries the fault: {error}"
    assert doctor._advisory_addons(_facts(profile)) == doctor.Probe(
        "advisory", Result.SKIPPED, expected
    )


def test_an_export_path_that_is_not_a_string_is_no_hit(tmp_path):
    assert doctor._export_targets_vault({"path": 5}, tmp_path) is None
    assert doctor._export_targets_vault({"path": ""}, tmp_path) is None


def test_an_unresolvable_export_path_names_the_path(tmp_path, monkeypatch):
    def refuse(raw, vault):
        raise paths.PathError("no mapping")

    monkeypatch.setattr(paths, "to_local", refuse)
    raw = "Q:\\x\\a.bib"
    with pytest.raises(paths.PathError) as raised:
        doctor._export_targets_vault({"path": raw}, tmp_path)
    assert str(raised.value) == f"{raw!r}: no mapping"


def test_cold_rows_pass_each_probe_its_inputs_and_name_a_raising_probe(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile(tmp_path)
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    seen = {}

    def record(check):
        def probe(*args):
            seen[check] = args
            return doctor.Probe(check, Result.MATCHED, "ok")

        return probe

    for name, check in (
        ("_fulltext_sync_probe", "fulltext-sync"),
        ("_bbt_git_probe", "bbt-git"),
        ("_plugins_probe", "plugins"),
        ("_advisory_probe", "advisory"),
        ("_compile_tool_probe", "compile-tool"),
        ("_obsidian_probe", "obsidian"),
    ):
        monkeypatch.setattr(doctor, name, record(check))
    rows = doctor.cold_rows(vault)
    assert [row.check for row in rows] == [
        "fulltext-sync",
        "bbt-git",
        "plugins",
        "advisory",
        "compile-tool",
        "obsidian",
    ]
    facts = seen["fulltext-sync"][0]
    assert isinstance(facts, doctor._ProfileFacts)
    assert facts.path == profile
    assert seen["bbt-git"] == (facts, vault)
    assert seen["plugins"] == (facts, vault)
    assert seen["advisory"][:2] == (facts, vault)
    assert seen["compile-tool"] == (vault,)
    assert seen["obsidian"][0] == vault

    def boom(*args):
        raise RuntimeError("x")

    for name in (
        "_fulltext_sync_probe",
        "_bbt_git_probe",
        "_plugins_probe",
        "_advisory_probe",
        "_compile_tool_probe",
        "_obsidian_probe",
    ):
        monkeypatch.setattr(doctor, name, boom)
    assert [row.check for row in doctor.cold_rows(vault)] == [
        "fulltext-sync",
        "bbt-git",
        "plugins",
        "advisory",
        "compile-tool",
        "obsidian",
    ]


def test_a_prefixed_add_ons_setting_is_read_and_named_through_its_prefix(
    tmp_path, monkeypatch
):
    """Only Better BibTeX carries a key prefix today and the declaration gives
    it no settings row; the settings walk still reads a prefixed add-on's
    relative default, and names a broken line in the xpi or prefs.js that
    spells the key minus the prefix."""
    key = addons.BBT_PREFIX + "citekeyFormat"
    bbt = addons.Addon("Better BibTeX", BBT, "required", None, addons.BBT_PREFIX, "w")
    declaration = addons.Declaration(
        [bbt], [addons.Setting("Better BibTeX", key, ('"auth"',))]
    )
    monkeypatch.setattr(addons, "declared", lambda: declaration)

    def probe(name, xpi_text, extra=""):
        facts = _bbt_profile(
            tmp_path / name, extra=extra, xpis=[(BBT, {"prefs.js": xpi_text})]
        )
        return doctor._plugins_probe(facts, tmp_path)

    assert probe("default", 'pref("citekeyFormat", "auth")\n').result is Result.MATCHED
    broken = probe("xpi", "pref(citekeyFormat, 1)\n")
    assert broken.result is Result.UNREACHABLE
    assert "citekeyFormat" in broken.reason
    assert probe(
        "prefs", 'pref("citekeyFormat", "auth")\n', "user_pref(citekeyFormat, 1);\n"
    ) == doctor.Probe(
        "plugins",
        Result.UNREACHABLE,
        f"Better BibTeX: prefs.js line naming {key} unreadable",
    )


def test_a_push_line_before_any_section_is_no_opt_in():
    """Only `push = true` under `[zotero "betterbibtex"]` opts in; a line
    before the first section header belongs to no section."""
    assert not doctor._bbt_opts_in("\tpush = true\n[core]\n")
    assert doctor._bbt_opts_in(BBT_OPT_IN)


def test_plugins_judges_the_next_add_on_after_one_that_is_absent(tmp_path, monkeypatch):
    _declaring(
        monkeypatch,
        ("Other", "other@x", "optional"),
        ("Better BibTeX", BBT, "required"),
    )
    facts = _facts(_profile_with(tmp_path, [], []))
    assert doctor._plugins_probe(facts, tmp_path) == doctor.Probe(
        "plugins",
        Result.UNMATCHED,
        "Better BibTeX missing",
        facts=((BBT, ("missing",)),),
    )


@pytest.mark.parametrize(
    "line", ["\tpush\n", "\tpush = 'true'\n", '\tpush = "true"\n', "\tPUSH=TRUE ; on\n"]
)
def test_every_push_spelling_better_bibtexs_ini_reads_as_true_opts_in(line):
    """Better BibTeX 9.0.77's ini reader (better-bibtex.js) takes a bare key as
    true and unquotes 'true' or "true"; each is an opt-in, never a pass."""
    assert doctor._bbt_opts_in('[zotero "betterbibtex"]\n' + line)
    assert not doctor._bbt_opts_in('[zotero "betterbibtex"]\n\tpush = false\n')


@pytest.mark.parametrize(
    "target",
    [
        "D:\\Zotero\\system\\compiled-pages.json",
        "D:\\Zotero\\.vault-meta\\research-vault\\seals.bib",
    ],
)
def test_an_auto_export_into_any_roster_surface_fails(
    tmp_vault, tmp_path, monkeypatch, target
):
    """The guard's roster of machine surfaces holds the compiled-page record
    and the seal store, so an export must not target them."""
    probe = _exports_probe(tmp_vault, tmp_path, monkeypatch, target)
    assert probe.result is Result.UNMATCHED, probe


def test_a_machine_json_that_exists_but_will_not_parse_holds_the_profile_rows(
    tmp_vault, tmp_path
):
    """An unread zotero_profile is never `not configured`: each profile row
    carries the machine-config fault, so capture files it; an absent
    machine.json is still SKIPPED."""
    profile = _profile(tmp_path)
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    machine = vault / ".research-vault" / "machine.json"
    machine.write_text(f'{{"zotero_profile": "{profile}",}}')
    by = {p.check: p for p in doctor.cold_rows(vault)}
    for check in ("fulltext-sync", "bbt-git", "plugins", "advisory"):
        assert by[check].result is Result.UNMATCHED, by[check]
        assert by[check].reason.startswith("machine config unreadable: "), by[check]
    machine.unlink()
    by = {p.check: p for p in doctor.cold_rows(vault)}
    assert by["plugins"] == doctor.Probe(
        "plugins", Result.SKIPPED, "zotero_profile not configured"
    )


def test_an_unresolvable_auto_export_still_lets_the_next_one_be_judged(
    tmp_vault, tmp_path, monkeypatch
):
    """One export whose path cannot be resolved is an outage for that export
    alone; the next export that targets a machine surface is still a failure."""

    real_run = subprocess.run

    def no_wslpath(argv, *args, **kwargs):
        if argv[0] == "wslpath":
            raise FileNotFoundError("wslpath")
        return real_run(argv, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", no_wslpath)
    probe = _exports_probe(
        tmp_vault, tmp_path, monkeypatch, "Q:\\elsewhere\\a.bib", "D:\\Zotero\\log.md"
    )
    assert probe.result is Result.UNMATCHED, probe
    assert probe.facts == ((BBT, ("auto-export targets log.md",)),)


def _enable(vault, *, add=(), drop=()):
    enabled = vault / ".obsidian" / "community-plugins.json"
    current = json.loads(enabled.read_text()) if enabled.is_file() else []
    current = [p for p in current if p not in drop] + list(add)
    enabled.write_text(json.dumps(current))


def _install(vault, plugin_id, version, data=None):
    plugin = vault / ".obsidian" / "plugins" / plugin_id
    plugin.mkdir(parents=True, exist_ok=True)
    (plugin / "manifest.json").write_text(
        json.dumps({"id": plugin_id, "version": version})
    )
    if data is not None:
        (plugin / "data.json").write_text(json.dumps(data))


def test_obsidian_probe_reads_every_plugin_past_a_skipped_one(tmp_path):
    """Each skip in the plugin walk passes over one plugin, never ends the
    walk: an off seeded plugin, an enabled one without a manifest, a
    recommended one and an excluded one each come before a plugin still
    read, and every note joins in declaration order."""
    vault = _seeded_vault(tmp_path)
    _enable(vault, add=["deep-sit"], drop=["dataview"])
    (vault / ".obsidian" / "plugins" / "calendar" / "manifest.json").unlink()
    _install(vault, "zotero-annotation-to-pandoc", "9.9.9")
    _install(vault, "zotero-deep-linker", "0.2.0")
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian",
        Result.MATCHED,
        ".obsidian: zotero-annotation-to-pandoc pinned 1.0.3, installed 9.9.9; "
        "recommended plugin zotero-deep-linker installed; "
        "excluded plugin deep-sit enabled",
    )


def test_obsidian_probe_reads_every_setting_past_a_skipped_one(tmp_path):
    """Each skip in the settings walk passes over one setting, never ends the
    walk: a core plugin that is off, a plugin that is off, and the
    recommended Citations (off in the seed) each come before a key judged."""
    vault = _seeded_vault(tmp_path)
    core = vault / ".obsidian" / "core-plugins.json"
    core.write_text(json.dumps({**json.loads(core.read_text()), "daily-notes": False}))
    _enable(vault, drop=["dataview"])
    mover = vault / ".obsidian" / "plugins" / "auto-note-mover" / "data.json"
    mover.write_text(
        json.dumps(
            {
                **json.loads(mover.read_text()),
                "use_regex_to_check_for_excluded_folder": False,
            }
        )
    )
    probe = doctor._obsidian_probe(vault, {})
    assert probe.reason == (
        "Auto Note Mover data.json use_regex_to_check_for_excluded_folder=false "
        "(accepted true)"
    )
    mover.write_text(
        json.dumps(
            {
                **json.loads(mover.read_text()),
                "use_regex_to_check_for_excluded_folder": True,
            }
        )
    )
    _enable(vault, add=["tasknotes"])
    tasknotes = vault / ".obsidian" / "plugins" / "tasknotes" / "data.json"
    tasknotes.write_text(
        json.dumps({**json.loads(tasknotes.read_text()), "enableAPI": True})
    )
    probe = doctor._obsidian_probe(vault, {})
    assert probe.reason == "TaskNotes data.json enableAPI=true (accepted false)"


def test_obsidian_probe_joins_every_failing_key(tmp_path):
    vault = _seeded_vault(tmp_path)
    data = vault / ".obsidian" / "plugins" / "dataview" / "data.json"
    data.write_text(
        json.dumps({"enableDataviewJs": True, "enableInlineDataviewJs": True})
    )
    assert doctor._obsidian_probe(vault, {}).reason == (
        "Dataview data.json enableDataviewJs=true (accepted false, unset); "
        "Dataview data.json enableInlineDataviewJs=true (accepted false, unset)"
    )


def test_obsidian_probe_fails_a_malformed_declaration(tmp_path, monkeypatch):
    vault = _seeded_vault(tmp_path)

    def malformed():
        raise ValueError("a plugin has no pin")

    monkeypatch.setattr(doctor.obsidian_plugins, "declared", malformed)
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian",
        Result.UNMATCHED,
        "plugin declaration malformed: a plugin has no pin",
    )


def test_a_declined_seed_is_judged_by_a_manifest_or_a_setting_alone(tmp_path):
    """In a declined vault, one installed plugin read makes the row
    MATCHED, whether it was read for its manifest (Calendar declares no key)
    or for its keys (Dataview with no manifest)."""
    declined = f".obsidian: {doctor.SEED_DECLINED}"
    vault = _declined_vault(tmp_path)
    _enable(vault, add=["calendar"])
    _install(vault, "calendar", "1.5.10")
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian", Result.MATCHED, declined
    )
    vault = _declined_vault(tmp_path / "second")
    _enable(vault, add=["dataview"])
    data = vault / ".obsidian" / "plugins" / "dataview"
    data.mkdir(parents=True)
    (data / "data.json").write_text("{}")
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian", Result.MATCHED, declined
    )


def test_a_declined_seed_with_nothing_judged_is_skipped_with_its_notes(tmp_path):
    vault = _declined_vault(tmp_path)
    _enable(vault, add=["deep-sit"])
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian",
        Result.SKIPPED,
        f".obsidian: excluded plugin deep-sit enabled; {doctor.SEED_DECLINED}",
    )


def test_cold_rows_name_a_raising_probe_and_pass_it_the_profile(
    tmp_vault, tmp_path, monkeypatch
):
    profile = _profile(tmp_path)
    vault = _profiled_vault(tmp_vault, tmp_path, profile)
    seen = []

    def advisory(profile_facts, vault, config):
        seen.append(profile_facts)
        raise RuntimeError("advisory down")

    def obsidian(vault, config):
        raise RuntimeError("obsidian down")

    monkeypatch.setattr(doctor, "_advisory_probe", advisory)
    monkeypatch.setattr(doctor, "_obsidian_probe", obsidian)
    rows = {p.check: p for p in doctor.cold_rows(vault)}
    assert rows["advisory"].reason == "probe raised RuntimeError: advisory down"
    assert rows["obsidian"].reason == "probe raised RuntimeError: obsidian down"
    assert seen == [doctor._profile_facts({"zotero_profile": str(profile)})]


def test_compile_tool_shows_a_non_string_mode_as_json(tmp_vault, monkeypatch):
    meta = tmp_vault / ".vault-meta"
    meta.mkdir(exist_ok=True)
    (meta / "mode.json").write_text(json.dumps({"mode": ["lyt"]}))
    assert doctor._compile_mode(tmp_vault) == (
        'mode ["lyt"], the vault runs generic (CONTEXT.md\'s paths)',
        "mode not generic",
    )


def test_a_seeded_vault_with_no_plugin_installed_is_still_judged(tmp_path):
    """A seeded vault's Core rows are read, so its row is MATCHED with no
    community plugin enabled at all, never SKIPPED."""
    vault = _seeded_vault(tmp_path)
    _enable(
        vault,
        drop=json.loads((vault / ".obsidian" / "community-plugins.json").read_text()),
    )
    assert doctor._obsidian_probe(vault, {}) == doctor.Probe(
        "obsidian",
        Result.MATCHED,
        ".obsidian: every declared key holds; no drift from the seed",
    )


def test_a_config_file_that_is_not_utf_8_is_unreachable(tmp_path):
    vault = _seeded_vault(tmp_path)
    (vault / ".obsidian" / "app.json").write_bytes(b'{"a": "\xff"}')
    assert doctor._obsidian_probe(vault, {}).result is Result.UNREACHABLE


def test_a_multi_line_shipped_default_off_its_declared_value_fails_plugins(tmp_path):
    """#364: Citation counts shipping auto-retrieve on over several lines read
    as `unset`, which its row accepts."""
    counts = "zotero-citation-counts@tangzhao20"
    key = "extensions.citationcounts.autoretrieve"
    profile = _profile_with(
        tmp_path,
        [_addon(BBT, "9.0.77"), _addon(counts)],
        [],
        xpis=[(counts, {"prefs.js": f'pref(\n  "{key}",\n  "yes"\n);\n'})],
    )
    probe = doctor._plugins_probe(_facts(profile), tmp_path)
    assert (probe.result, probe.reason) == (
        Result.UNMATCHED,
        f'Citation counts {key}="yes" (accepted "none", unset)',
    )


@pytest.mark.parametrize("live", [True, False])
def test_a_commented_out_value_behind_a_torn_quote_never_passes_plugins(tmp_path, live):
    """#364: the accepted value inside the comment overrode the live one."""
    counts = "zotero-citation-counts@tangzhao20"
    key = "extensions.citationcounts.autoretrieve"
    profile = _profile_with(tmp_path, [_addon(BBT, "9.0.77"), _addon(counts)], [])
    text = f'var r = /\'/; /* old\nuser_pref("{key}", "none");\n*/\n'
    if live:
        text = f'user_pref("{key}", "yes");\n{text}'
    with (profile / "prefs.js").open("a") as prefs:
        prefs.write(text)
    probe = doctor._plugins_probe(_facts(profile), tmp_path)
    expected = (
        (Result.UNMATCHED, f'Citation counts {key}="yes" (accepted "none", unset)')
        if live
        else (
            Result.UNREACHABLE,
            f"Citation counts: prefs.js line naming {key} unreadable",
        )
    )
    assert (probe.result, probe.reason) == expected
