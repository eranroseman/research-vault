# Issue tracker: GitHub

Issues and specs for this repo live as GitHub issues. Use the `gh` CLI for all operations.

## Conventions

Use the repository named in the request or verify the intended owner and repository with `git remote -v`. Pass `--repo OWNER/REPO` explicitly on `gh issue` and `gh pr` write commands. For `gh api` writes, put that owner and repository in the endpoint path.

- **Create an issue** with `gh issue create --repo OWNER/REPO --title "..." --body "..."`. Use `--body-file` for a multiline body.
- **List issues** with `gh issue list --repo OWNER/REPO --state open --label LABEL_A --label LABEL_B --json number,title,labels,url --jq '[.[] | {number,title,labels: [.labels[].name],url}]'`. Repeat `--label` to require every listed label. Use `--limit <count>` if you need more than the default 30 results.
- **Read an issue** with `gh issue view <number> --repo OWNER/REPO --json number,title,body,labels,comments`. When a list appears stale after a write, read the affected issue directly with `gh issue view <number> --repo OWNER/REPO --json state,stateReason,labels,comments`.
- **Comment on an issue** with `gh issue comment <number> --repo OWNER/REPO --body "..."` or use `--body-file` for a multiline comment.
- **Apply or remove labels** with `gh issue edit <number> --repo OWNER/REPO --add-label "..."` or `--remove-label "..."`.

## Ticket closeout

For code and documentation changes, confirm the commit is on remote `main` before closing tickets. Complete these steps for every issue worked on before reporting the task complete. Closing intent goes in the pull request body, never in a commit message, and the `quality` job fails a branch that does otherwise.

1. Post an update with the outcome, the merged commit when applicable, the verification results, and any remaining findings or follow-up issues. Post the update as its own comment so you can confirm that it is visible.
2. If the issue's full scope is resolved and the merged pull request's body did not name it with `Closes #N`, run `gh issue close <number> --repo OWNER/REPO --reason completed`. GitHub closes an issue the body names when the pull request merges to `main`. Keep partial fixes open and record the remaining work in the update.
3. Read back the issue with `gh issue view <number> --repo OWNER/REPO --json state,stateReason,comments`. Verify the update is present and the issue has the intended state. If a step was interrupted or failed, read the current state and retry the missing action.

Before landing a batch, record each affected issue and its intended outcome. For the readback in step 3, pass one `--issue` entry per affected ticket to `scripts/check_issue_closeout.py`. Take each comment ID from the `#issuecomment-` fragment of the posted update's link. Supply the intended outcome (`open` or `completed`), the full landed commit SHA (`-` when no commit applies), and a literal excerpt of the verification result from the posted update. The GitHub checks are read-only and report unmet outcomes by issue with a nonzero exit. The update may cite a shortened SHA of at least seven characters.

```bash
python scripts/check_issue_closeout.py --repo OWNER/REPO \
  --issue 123 987654321 completed 0123456789abcdef0123456789abcdef01234567 "42 tests passed" \
  --issue 124 987654322 open - "Reproduced with the synthetic fixture"
```

## Sub-issues and dependencies

- **Link a sub-issue** at creation with `gh issue create --repo OWNER/REPO --parent <parent> ...` or afterward with `gh issue edit <parent> --repo OWNER/REPO --add-sub-issue <child>`. For a CLI without these flags, run `gh api --method POST repos/OWNER/REPO/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>`. Where sub-issues are unavailable, put `Part of #<parent>` at the top of the child body.
- **Add a blocker** at creation with `gh issue create --repo OWNER/REPO --blocked-by <blocker>[,<blocker>] ...` or afterward with `gh issue edit <child> --repo OWNER/REPO --add-blocked-by <blocker>`. For a CLI without these flags, run `gh api --method POST repos/OWNER/REPO/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`. Where native dependencies are unavailable, put `Blocked by: #<n>, #<n>` at the top of the issue body.
- **Get a database ID** for either REST write with `gh api repos/OWNER/REPO/issues/<number> --jq .id`. Use the numeric `id` from the response.
- **Count open blockers** with `gh api repos/OWNER/REPO/issues/<number> --jq .issue_dependencies_summary.blocked_by`. A count of zero clears the dependency check. When reading `gh issue view <number> --repo OWNER/REPO --json blockedBy`, use `--jq '[.blockedBy.nodes[] | select(.state == "OPEN")] | length'` because the relationship also contains closed issues. If the REST summary is absent, use `gh api --paginate repos/OWNER/REPO/issues/<number>/dependencies/blocked_by` and check for issues with `state: "open"`.

After an error creating a ticket with a parent or blockers, check whether the issue was created. If it exists, use `gh issue edit` to add any missing links.

## What belongs here

**Every finding without a fix in hand is an issue.** Specs are not living documents: a finding is never appended to a written spec. A spec claims issues when it is written: it pulls in the open issues in its scope, so the reasoning and the defects are read together.

A fix that converts one failure mode into another does not close the issue describing the first: comment with the new mode's shape and keep it open (or open a successor and cross-link) — the record tracks the position, not just the outcome.

## Findings raised while a plan runs

A plan claims scope, not findings. A review finding a task will not fix becomes an issue when it is deferred, titled with its plan and task. The plan's whole-branch review walks those open issues; its workspace closes when every Concern in its reports is a commit or an issue.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats external PRs as feature requests; `/triage` reads this flag.)_

When set to `yes`, PRs run through the same labels and states as issues, using the `gh pr` equivalents:

- **Read a PR**: `gh pr view <number> --comments` and `gh pr diff <number>` for the diff.
- **List external PRs for triage**: `gh pr list --state open --json number,title,body,labels,author,authorAssociation,comments` then keep only `authorAssociation` of `CONTRIBUTOR`, `FIRST_TIME_CONTRIBUTOR`, or `NONE` (drop `OWNER`/`MEMBER`/`COLLABORATOR`).
- **Comment / label / close**: `gh pr comment`, `gh pr edit --add-label`/`--remove-label`, `gh pr close`.

GitHub shares one number space across issues and PRs, so a bare `#42` may be either — resolve with `gh pr view 42` and fall back to `gh issue view 42`.

## When a skill says "publish to the issue tracker"

Create a GitHub issue.

## When a skill says "fetch the relevant ticket"

Use **Read an issue** under [Conventions](#conventions).

## Wayfinding operations

Used by `/wayfinder`. The **map** is a single issue with **child** issues as tickets.

- **Map**: a single issue labelled `wayfinder:map`, holding the Notes / Decisions-so-far / Fog body. `gh issue create --repo OWNER/REPO --label wayfinder:map`.
- **Child ticket**: link it to the map as a sub-issue. Where sub-issues are unavailable, add it to the map's task list and put `Part of #<map>` at the top of its body. Labels: `wayfinder:<type>` (`research`/`prototype`/`grilling`/`task`). Once claimed, the ticket is assigned to the driving dev.
- **Frontier query**: list the map's sub-issues with `gh api --paginate repos/OWNER/REPO/issues/<map>/sub_issues`, or read its task list when using the fallback. In map order, pick the first open child with no assignee and zero open blockers. Use [Sub-issues and dependencies](#sub-issues-and-dependencies) to check blockers.
- **Claim**: `gh issue edit <n> --repo OWNER/REPO --add-assignee @me` is the session's first write.
- **Resolve**: follow [Ticket closeout](#ticket-closeout), then append a context pointer (gist + link) to the map's Decisions-so-far.
