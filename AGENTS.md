# Working on aiworkflow

Use [GitHub Issues](https://github.com/cs-tungthanh/aiworkflow/issues) for tickets. These instructions govern work on this repository. Keep them separate from the skills, personas and rules distributed by the build.

## Mira workflow

- Start tickets only when Tung asks. Keep the daily sweep off. Check [eligibility](docs/mira-workflow.md#ticket-selection) before starting.
- Run at most three independent Builders at once. Give each ticket and each review its own worktree. Sequence changes that overlap or depend on each other.
- Open one issue-closing PR per ticket. Rebase on the latest `origin/main` before review. Never push directly to `main`.
- Follow the [review and merge process](docs/mira-workflow.md#review-and-merge) after every push for review. A Reviewer posts findings, a separate read-only Codex Triager checks them, and the coordinator sends Tung one decision card.
- Only Tung can authorize a merge. Fix only approved findings and file only selected follow-ups.
