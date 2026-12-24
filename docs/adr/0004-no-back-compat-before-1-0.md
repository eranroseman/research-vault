# No vault-format backward compatibility before 1.0

Status: accepted (2026-12-23)

While the plugin's major version is zero, vault formats may change without migration. We maintain readers for the shapes current writers produce and remove code whose sole purpose is to read or migrate an obsolete shape. This follows [Semantic Versioning §4](https://semver.org/spec/v2.0.0.html#spec-item-4), which allows changes during initial development.

## Considered Options

Freezing the vault format now would prevent changes during initial development. A probe could inspect one vault, but it cannot tell us who has a vault or which formats they rely on. The support decision therefore lives here. The version in `.claude-plugin/plugin.json` and `test_adr_0004_is_in_force_exactly_while_the_plugin_major_is_zero` enforce the decision's lifetime.

## Consequences

ADR 0003 continues to govern records in a vault. Removing an obsolete reader never authorizes deleting those records. Doctor keeps its rows that report old vault formats so a person can inspect the finding without changing the vault.

At 1.0, supersede this ADR and decide which vault formats receive migration support. The version check fails if this decision still has accepted status.
