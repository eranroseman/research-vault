# A Stop hook that runs factored verification

This project will not add a Stop hook, opt-in or otherwise, that runs
`factcheck-draft` before a session ends the way `hooks/stop_publish_gate.py`
holds a session on the publish gate.

## Why this is out of scope

Factored verification is LLM judgment, and it never blocks. The skill says so
in its own words: "not a commit, not a publish attempt, nothing"
(`skills/factcheck-draft/SKILL.md`, "This never blocks").

A Stop hook is a command hook. It cannot run an LLM skill. All it can do is
return `decision: block` with a reason that asks the model to run the skill.
That holds the session on LLM judgment, which the skill forbids. The model
could not follow the request anyway. The skill is
`disable-model-invocation: true`, so only a person can invoke it.

Nor is there a deterministic signal to gate on. A MATCHED result writes
nothing; only non-MATCHED results file findings. No durable state says that
factcheck ran on a draft, so a hook cannot tell a checked draft from an
unchecked one.

The publish gate differs in kind. A pending publish arms it, and it runs
deterministic checks only. `docs/research/prior-art/trust-gates-prior-art.md`
listed an "opt-in Stop press-check analog" as a candidate surface for factored
verification, marked the row Open, and ruled out always-on hooks. This record
settles that row.

We also considered a non-blocking variant and did not take it. That variant
was a Stop hook that only emits a message naming drafts whose deterministic
`factcheck` selection is non-empty. It is a reminder with nothing behind it.
It also repeats a choice the person already makes by running
`/factcheck-draft`.

## What would reopen this

Either of these:

- factored verification gains a deterministic, recorded result that a hook
  could read
- a recorded decision removes the skill's never-blocks rule

## Prior requests

- [#150 — Press-check Stop hook opt-in for factored verification](https://github.com/eranroseman/research-vault/issues/150)
