# An MCP server for external vault clients

This project will not ship an MCP server that lets Claude Desktop or other
hosts query a vault without the plugin.

## Why this is out of scope

Nobody needs it. A vault is reached through the plugin, Obsidian and git, and
no user has asked to reach one from a host that cannot run the plugin.

A shipped server would carry real, ongoing costs:

- a long-running surface that reads a private vault, with its attack surface
- maintenance
- a sourcing screen for its SDK before any code (`docs/agents/sourcing.md`)

That would be paid for no reader. The design discipline puts building a
mechanism after showing that a problem exists, and here no problem has been
shown.

## What would reopen this

A real vault whose user needs to query it from a host that cannot run the
plugin. A build would then:

- run the sourcing screen first
- expose read-only verbs only
- take the vault as an explicit path and never derive it from the plugin cache

## Prior requests

- [#154 — MCP wrapper for external vault clients](https://github.com/eranroseman/research-vault/issues/154)
