# Mira workflow for aiworkflow

## Ticket selection

Start only when Tung asks. Keep the daily sweep off. A label or board move alone never starts a Builder.

Use the project linked to [aiworkflow](https://github.com/cs-tungthanh/aiworkflow/projects). Until a board and the `mira` issue label are available, leave board pickup paused. These rules concern GitHub issues. Labels in generated review reports have no effect on pickup.

When Tung requests work from the queue, consider open issues in issue-number order. Require **Todo**, the **`mira`** label and zero open GitHub blockers. Check the count with the following command, replacing N with the issue number.

```sh
gh api repos/cs-tungthanh/aiworkflow/issues/N --jq '.issue_dependencies_summary.blocked_by'
```

If the count is unavailable, verify dependencies before starting. Leave Backlog and unlabelled issues alone. Remove the label to withdraw a ticket from the queue.

## Parallel work

Check active tasks and open PRs first. Run at most **three Builders** at once in this repository. Only independent tickets in separate areas can run in parallel. If two tickets change the shared build script, for example, wait for the first PR to merge before starting the second.

## One ticket, one branch, one PR

Reserve the main checkout for `main`. If someone is using it on another branch, leave it untouched. From the repository root, create a sibling worktree for each ticket. Substitute the actual issue number and slug.

```sh
git fetch origin main
git worktree add -b mira/N-short-slug ../aiworkflow-wt/issue-N origin/main
cd ../aiworkflow-wt/issue-N
```

Before requesting review, fetch and rebase onto the latest `origin/main`, then rerun relevant checks. Use Conventional Commits for commits and PR titles. Push only the ticket branch. Include `Closes #N`, what changed, why and how it was tested in the PR body.

For each review, fetch the PR head from the main checkout and create a separate detached worktree. Replace P with the PR number and R with the review round. Verify the SHA against GitHub before reviewing.

```sh
git fetch origin pull/P/head
git worktree add --detach ../aiworkflow-wt/review-P-R FETCH_HEAD
git -C ../aiworkflow-wt/review-P-R rev-parse HEAD
```

After merge or closure, check each worktree for local changes. Report and preserve any unsaved work. Ask before removing clean worktrees with `git worktree remove`.

## Board updates

Move only tickets Mira is working on.

| Event | Status |
|---|---|
| Builder starts | In Progress |
| PR opens | In review |
| PR merges | Done |

## Build, test and collect evidence

The Builder owns the ticket through review. Run live checks in the background without taking desktop focus. Never open or drive a desktop app for evidence.

Run `make build` and `make test` in the ticket worktree. Exercise the affected skill, script or generated artifact in the background with a representative input. For example, render a sample review and check the resulting HTML. Capture the command and observed output. Keep the user's installed tools and links untouched.

For docs-only changes, verify the rendered instructions, links and examples. Explain which runtime checks do not apply and why.

Record commands, expected and actual results, and redacted output on the PR for the tested commit. Fix failures and rerun affected checks until they pass, then send the PR directly to the Reviewer. At any stage, pause only for a blocker that requires Tung (see **Needs you** below).

## Review and merge

Run up to **three rounds** without asking Tung to trigger testing, review, triage or fixes.

1. The **Reviewer** checks the current PR head against the ticket and evidence, then posts findings or a clean result on the PR.
2. A **read-only Codex Triager**, separate from the Reviewer and Builder, checks each finding at that SHA against the implementation, tests and counterexamples. Return a verdict with evidence for each finding. Never edit, push, approve or merge as Triager.
3. The **coordinator** routes each verdict immediately.

| Verdict | Action |
|---|---|
| **Must fix** | The Builder fixes every confirmed defect, reruns the affected tests and live checks, updates the evidence and pushes the fix. |
| **Skip or follow-up** | File or link a GitHub issue for each finding, including the reason and a link back to the PR. |
| **Needs you** | Ask Tung to handle a login, Keychain prompt or secret, authorize spending, or make a product or scope decision. Resume once resolved. |

On every new head, repeat verification, review and triage automatically. If round three ends with a blocker or an unreviewed change, keep the PR open and ask Tung to decide whether to narrow scope or authorize further work.

## Definition of Done

Report **ready to merge** only when all of the following hold.

- The current head meets the ticket’s acceptance criteria. Relevant build, tests, live checks, Gitleaks and CI pass, with redacted evidence and any inapplicable checks explained.
- Review and triage cover that SHA. No **Must fix** or human blocker remains. Every skipped or deferred finding has a linked issue.
- The coordinator sends Tung one summary with the PR link, reviewed SHA, evidence, review and triage results, follow-up issues and merge order, including any dependencies.

Only Tung can authorize a merge or deployment. Get explicit approval for each action separately. The Builder never merges its own PR.
