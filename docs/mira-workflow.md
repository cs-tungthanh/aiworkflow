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

## Review and merge

1. The **Reviewer** reviews the current PR head and posts findings on the PR.
2. The **Triager** is a separate read-only Codex assistant, distinct from both the Builder and the Reviewer. It reads the code at that head and tries to disprove each finding by tracing the relevant path and checking tests and counterexamples. It returns one row per finding to the coordinator using the table below. It never edits files, pushes, approves or merges.
3. The **coordinator** sends Tung one decision card with the full table, including skipped findings. Tung marks each **Needs you** item **in** or **out** of this PR and selects any findings to include in a follow-up issue. Skipping a finding never creates an issue automatically.

| PR finding | Triager verdict | What to include |
|---|---|---|
| Link or ID | **Must fix** | Evidence of a real defect, such as a code path and input that produce the wrong result. |
| Link or ID | **Skip or follow-up** | Why the finding does not warrant a change in this PR. |
| Link or ID | **Needs you** | The product or scope decision Tung must make, or what the Triager could not verify. |

The card offers three actions. The coordinator starts Tung’s choice immediately, without a second confirmation.

- **Send must-fix items to the Builder.** Send only the fixes Tung approved, including any **Needs you** items marked **in**. After the Builder pushes each fix round, repeat the review, triage and decision card on the new head.
- **Run a live test first.** Run the test and bring the result back to Tung with the updated table for a decision on fixes or merge.
- **Merge and put the rest in a follow-up issue.** This choice authorizes the coordinator to merge the PR. Open one issue for only the findings Tung selected. If Tung selected none, merge without filing an issue.

Include the PR link, reviewed SHA and check results even when there are no findings. If the head changes, repeat the review on the new SHA before merging. Only Tung can authorize a merge. The Builder never merges its own PR.
