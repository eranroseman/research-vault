"""Static acceptance checks for user-invoked skill files."""

from pathlib import Path

from research_vault import scaffold

REPOSITORY = Path(__file__).resolve().parents[1]
SKILL = REPOSITORY / "skills" / "setup-vault" / "SKILL.md"


def _skill_text() -> str:
    return SKILL.read_text(encoding="utf-8")


def test_setup_vault_frontmatter_is_user_invoked_and_discoverable():
    """Removing the user-only setup-vault frontmatter must fail."""
    text = _skill_text()

    assert text.startswith("---\nname: setup-vault\ndescription: Use when ")
    assert "disable-model-invocation: true\n---\n" in text


def test_setup_vault_uses_scaffold_with_separate_ci_consents():
    """Hand-building a vault or coupling the two CI permissions must fail."""
    text = _skill_text()

    assert "Ask together:" in text
    assert "destination" in text
    assert "read-only CI" in text
    assert "Ask separately:" in text
    assert "scheduled write-capable RW workflow" in text
    assert "python3 -m research_vault scaffold --vault PATH" in text
    assert "--with-ci" in text
    assert "--with-rw-ci" in text
    assert "only the flags the user consented to" in text
    assert "Do not create directories or files by hand" in text
    assert "use `git add .`" in text


def test_setup_vault_fails_closed_on_an_ambiguous_vault_selection():
    """`scaffold` writes into whatever tree it is handed, so a guessed
    destination is a write nobody consented to, into a repo nobody named.
    The rule has to stop the flow on ambiguity rather than resolve it from
    context, and it has to sit in the scaffold section — after the command
    runs, the wrong tree already has files in it.
    """
    text = _skill_text()
    scaffold_section = text[text.index("## Scaffold") : text.index("## Diagnose")]

    assert "Fail closed on an ambiguous vault." in scaffold_section
    assert "stop and ask which" in scaffold_section
    assert "Never resolve it yourself" in scaffold_section


def test_setup_vault_documents_doctor_routing_and_complete_reporting():
    """Wrong base-URL placement or partial doctor reporting must fail."""
    text = _skill_text()

    assert "python3 -m research_vault --base URL doctor --vault PATH" in text
    assert "python3 -m research_vault doctor --base URL --vault PATH" in text
    assert "every doctor probe" in text
    assert "inbox count" in text
    assert "oldest age" in text


def test_setup_vault_names_probe_as_the_vault_less_reachability_instrument():
    """Losing the probe verb's naming, or claiming doctor has a vault-less mode, must fail."""
    text = _skill_text()

    assert "`doctor` always requires `--vault`; it has no vault-less mode." in text
    assert "python3 -m research_vault probe [--base URL]" in text
    assert "vault-less reachability instrument" in text
    assert "takes no `--vault` flag" in text


def test_setup_vault_provisions_each_companion_only_after_item_consent():
    """Installing companions before consent or automating Zotero must fail."""
    text = _skill_text()

    sequence = [
        "Detect",
        "Report",
        "per-item consent",
        "Install or guide",
        "Verify",
    ]
    companion_section = text[text.index("## Provision companions") :]
    positions = [companion_section.index(step) for step in sequence]
    assert positions == sorted(positions)
    assert companion_section.index("per-item consent") < companion_section.index(
        "claude plugin install"
    )
    assert (
        "claude plugin marketplace add AgriciDaniel/claude-obsidian"
        in companion_section
    )
    assert (
        "claude plugin install claude-obsidian@agricidaniel-claude-obsidian"
        in companion_section
    )
    assert "installed_plugins.json" in companion_section
    assert "claude_obsidian_root" in companion_section
    # Review I1: the approval hash covers the dry run's generated_at and
    # operation_id, both regenerated from the clock on an apply run, so an
    # apply that names only the hash answers PLAN_CHANGED — the four-flag
    # form is the actionable one.
    assert "--operation-id <operation.operation_id>" in companion_section
    assert "--generated-at <generated_at>" in companion_section
    assert "restart-to-activate" in text
    assert "Zotero .xpi installs are human-only wizard steps" in text
    for forbidden in ("download", "click", "close Zotero"):
        assert f"never {forbidden}" in text
    assert "Zotero .xpi installs are human-only wizard steps" in companion_section
    assert "research_vault/templates/zotero-addons.md" in companion_section
    assert "README" in companion_section
    assert "zotero_profile" in companion_section


def test_setup_vault_states_the_tools_mode_and_routes_to_wiki_lint():
    text = _skill_text()
    companion_section = text[text.index("## Provision companions") :]

    assert "generic" in companion_section
    assert "mode get" in companion_section
    assert "wiki-lint" in companion_section


def test_setup_vault_reports_only_scaffold_created_commit_paths():
    """Claiming unrelated work was committed must fail."""
    text = _skill_text()

    for path in (
        "AGENTS.md",
        "inbox/review-queue.md",
        "system/templates/",
        "system/bases/",
        "system/glossary.md",
        ".git/hooks/pre-commit",
    ):
        assert path in text
    assert "report that list verbatim" in text
    assert "never present a path it did not print as committed" in text


def test_scaffold_provisioning_companions_are_exact_and_current():
    """Changing the companion package spelling must fail."""
    assert scaffold.PROVISION_COMPANIONS == [
        "kepano/obsidian-skills",
        "claude-obsidian@agricidaniel-claude-obsidian",
    ]


def test_no_old_skill_names_survive():
    """Guarding against skill name regressions — old names must not survive."""
    old_names = ["vault-setup", "find-papers", "atlas-conventions"]

    # Glob all SKILL.md files in skills/
    skill_files = list(REPOSITORY.glob("skills/**/SKILL.md"))

    # Must have at least one skill file to guard against
    assert skill_files, "No SKILL.md files found in skills/"

    for skill_file in skill_files:
        file_path = str(skill_file)
        file_content = skill_file.read_text(encoding="utf-8")

        for old_name in old_names:
            assert old_name not in file_path, (
                f"Old skill name '{old_name}' found in path: {file_path}"
            )
            assert old_name not in file_content, (
                f"Old skill name '{old_name}' found in content of {skill_file}"
            )


def test_setup_vault_seeds_obsidian_and_hands_consent_to_the_trust_prompt():
    text = _skill_text()
    assert (
        "python3 -m research_vault scaffold --vault PATH [--with-ci] [--with-rw-ci] [--with-obsidian]"
        in text
    )
    assert "Do you trust the author of this vault?" in text
    assert "Trust author and enable plugins" in text
    assert "eval Object.keys(app.plugins.plugins)" in text
    # a constructor failure: enabled, never loaded (measured 2026-11-27)
    assert 'eval "[...app.plugins.enabledPlugins]"' in text
    # an onload failure: listed as loaded; only Obsidian's notice shows it
    assert "Failed to load plugin “<id>”" in text
    # named as blind to both failures, never as the check
    assert "`obsidian dev:errors` is empty for both" in text
    assert "`dev:errors` must be empty" not in text
    assert "Never run `plugins:restrict on`" in text
    assert "setEnable(false)" in text
    assert (
        "`plugins:enabled`" in text
    )  # named as the command that cannot show whether a plugin loaded
    assert "skipped .obsidian/" in text
    assert "LANG" in text
    # the seeded Novel word count filters that locale's tag since 5.0.1 (#375)
    assert "C.UTF-8" not in text
    assert "python3 -m research_vault seal --vault PATH" in text


def test_setup_vault_says_the_compile_tool_off_pin_or_mode_holds_publish():
    """compile-tool closes publish though doctor's exit stays non-fatal,
    so the skill never calls a finding of that row a warning."""
    from research_vault.__main__ import DOCTOR_WARN_ONLY
    from research_vault.verify import CLOSING_BY_SURFACE

    assert "compile-tool" in CLOSING_BY_SURFACE["publish"]
    assert "compile-tool" in DOCTOR_WARN_ONLY
    text = _skill_text()
    assert "a different commit is a warning" not in text
    assert "a mode other than generic is a warning" not in text
    assert "A different commit holds publish" in text
    assert "a mode other than generic holds publish" in text
    assert "doctor's own exit stays non-fatal" in text
    # Verify re-runs the probe, so either act clears the hold (#313).
    assert "until the pin is restored or the person acknowledges" in text
    assert "until the mode is generic again or the finding is acknowledged" in text
