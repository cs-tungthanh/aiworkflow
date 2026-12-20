# Gather the review context

How an orchestrator builds the **workspace**: the set of files every persona reads instead of the conversation. Gathering is mechanical. Collect and record; leave every judgement to the personas.

## Workspace

`.scratch/reviews/<kind>-<slug>/` in the reviewed repo.

- `<kind>` is the skill: `review` (review-pr), `hunt` (hunt-issues) or `simplify` (simplify-check), so one skill never reads another's files.
- `<slug>` is the head branch name with `/` replaced by `-`. In WIP mode it is `wip-<branch>` (`wip-<short sha>` on a detached head).

Before writing, run `git check-ignore -q .scratch/reviews`. When the folder is not ignored, tell the user and ask whether to add `.scratch/` to `.git/info/exclude` (local only) or keep going.

When the folder already holds files from an earlier run, move them aside before writing anything, keeping `responses.md`, `round-*/` and `old-*/` where they are:

- **With a `report.md`** (a finished run): move the rest into `round-<N>/`, where N is one more than the highest `round-<N>/` already there, else 1.
- **Without a `report.md`** (a run that stopped part-way, or a simplify-check run, which writes no report): first remove every worktree the leftover `context.md` lists (`git worktree remove --force <path>`), then move the rest into `old-<date>-<time>/`. Keep it for manual recovery only.

The round of the new run is one more than the highest `round-<N>/` after the move, else 1. It comes from the folders, not from `report.md`, so a run that stopped part-way keeps its place. Any round above 1 is a **later round** (a re-review): it closes the earlier report and does not hunt again (`references/responses.md`, Later rounds).

**Follow-up review**: the head fixes an earlier review that lives in another workspace (the user says so, or the earlier report is for a branch that is now merged and this branch's commits answer its ids). Create this branch's workspace, then copy from the earlier one: `report.md` and any available `context.md`, `intent.md`, `rulebook.md` and `verifier.md` into `round-<N>/` (N = the earlier round number), and `responses.md` beside the new run. Also copy earlier `round-*/` histories so original ids and severities remain available. The requirement for this round is built in step 2.

## 1. Pin the diff

- Head: the ref the user named, else the current branch. Run `git fetch` first when a remote exists.
- Base: the ref the user named, else the remote default branch (`git symbolic-ref refs/remotes/origin/HEAD`), else `main`, else `develop`.
- Already merged head (`git merge-base --is-ancestor <head> <base>` succeeds): the three-dot diff is empty, so use the merge commit's first parent as base (`git log --merges --ancestry-path <head>..<base> --format=%H | tail -1`, then `<merge>^1`), or the commit before a squash.

Resolve both to commits and use the commits from here on, so a branch that moves during the review cannot drift from `diff.patch`: `head_sha` is `git rev-parse <head>`, `base_sha` is `git merge-base <base> <head>` (the merge-base, so other people's commits on base stay out).

The **head state** is the git object every diff is taken against. For a committed head it is `head_sha`. In WIP mode (uncommitted changes are the subject) `head_sha` is `git rev-parse HEAD`, and the head state is a snapshot of the working tree as a tree object, untracked files included, made from the repository root through a throwaway index so the user's index and files are not touched:

```
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -f "$tmp/index" "$tmp/index.lock" && rmdir "$tmp"' EXIT
  export GIT_INDEX_FILE="$tmp/index"
  git read-tree HEAD
  git add -A
  git reset -q HEAD -- .scratch
  git write-tree
)
```

Write:

- `diff.patch`: `git diff <base_sha> <head state>`.
- `commits.txt`: `git log --format='%h %an %s%n%b' <base_sha>..<head_sha>`; in WIP mode it may be empty.
- `files.txt`: `git diff --stat <base_sha> <head state>`.
- `delta.patch`, in a later round only: `git diff <earlier head state> <head state>`, the earlier one read from `round-<N-1>/context.md`. It is what changed since the last report, and it is all a later round reviews. When the earlier head state is not recorded or is gone from the repo (`git cat-file -e <it>` fails), write no `delta.patch` and tell the user that this round runs as a full review.

Stop with a clear message when a ref does not resolve (`git rev-parse --verify`) or `diff.patch` is empty.

**Head and base code.** Personas read the code at `<head>`, so it must be on disk whether or not the checks run:

- `<head>` is the checked-out branch and `git status --porcelain` is empty, or WIP mode: the head code is the repo working tree.
- Otherwise: make a clean copy with `git worktree add --detach <tmp>/head <head_sha>`, where `<tmp>` comes from `mktemp -d`. Never check out over, stash or discard the user's work.
- Base code: personas read it with `git show <base_sha>:<file>`. Step 4 adds a base worktree only when it runs checks on base.

Write `context.md`: the head and base refs, `head_sha`, `base_sha`, the head state, the round number, the head code path, the base code path, and every worktree created. Each persona's task message is filled from it (`references/delegate.md`), and the skill's last step removes the worktrees it lists.

## 2. Find the requirement

On a follow-up review, the requirement is the earlier review itself: list every F, Q and S id from `round-<N>/report.md` that the fix must resolve, every author decision (`decided:` lines in `responses.md`) it must implement, which ids were left open on purpose, and "keep all other behavior in `round-<N>/intent.md` unchanged". Skip the list below.

Otherwise, try in order, stop at the first hit:

1. A path or ticket key the user passed.
2. The repo's tracker setting: an `## Agent skills` or tracker section in `CLAUDE.md` / `AGENTS.md`, or `docs/agents/issue-tracker.md`. Follow what it says.
3. A ticket key in the branch name or commits (`ABC-123`): look for a local file matching it under `.scratch/`, `docs/`, `specs/`, `tickets/`; else fetch it from Jira when a Jira tool is available.
4. A local spec or ticket file whose name matches the branch slug or feature.
5. Ask the user. Before asking, check whether the diff itself edits a domain doc (`CONTEXT.md`, `GLOSSARY.md`, a spec under `docs/`); offer it as the stand-in, labelled as the implementer's stated intent rather than an independent requirement. When they say there is none, record "no requirement" and continue.

Write `requirement.md`: the full ticket text (body, acceptance criteria, comments), with its source path or key on the first line.

In a later round, then append an `## Earlier rounds` section to `requirement.md`, copied from `responses.md` and every `round-<N>/report.md` without rewording, so the personas do not raise a settled item again. An id's status is its latest line in `responses.md` (`open` when it has none), and its severity and summary come from the report that first raised it. Every earlier id stays listed, because the personas hold back only an id they can see:

- every `decided` line, with its id: these are part of the requirement now;
- one line for every other earlier id: the id, its final severity in the earlier report, `blocking` when it stood there as a blocker or major finding or question, its status (`fixed`, `accepted`, `defended`, `open`; or `settled` once an earlier round has ruled it resolved or defended) and the finding's one-line summary.

## 3. Build the rulebook

In a later round, copy `round-<N-1>/rulebook.md` when both files exist and `delta.patch` touches none of the files it names as a source, and skip the rest of this step.

Read every file that says how code in this repo is written or where things may live:

- `CLAUDE.md`, `AGENTS.md`, `.cursor/rules/*`, at the root **and** in every directory on the path to each touched file.
- `CONTRIBUTING*`, `CODING_STANDARDS*`, `docs/adr/**`, `GLOSSARY.md` / `GLOSSARY-MAP.md`, architecture docs.
- Boundary rules enforced by tools:
  - TypeScript: eslint config (`no-restricted-imports`, `import/no-restricted-paths`, boundaries plugins), `.dependency-cruiser*`, `tsconfig` path aliases and project references.
  - Go: `internal/` package layout, `.golangci.*` (`depguard`, `gomodguard`), `go.mod` module splits.

Write `rulebook.md`: one entry per rule, each carrying its **source** (`file:line` or config key), grouped as **Boundaries**, **Style**, **Domain** (glossary terms, ADR decisions), **Process** (tests, migrations, flags). Quote rules; do not paraphrase them into something stricter. Skip what a linter already enforces unless it is a boundary rule.

## 4. Run the checks

The checks produce evidence; failing checks are facts for the personas, not a reason to stop.

- Run the checks where the head code is (step 1): the clean worktree when one was made, otherwise the working tree. A clean worktree keeps the user's WIP out of the results; install dependencies there. In WIP mode the uncommitted changes are the subject, so the working tree is the right place.
- To compare failures against base, add `git worktree add --detach <tmp>/base <base_sha>` and record it in `context.md` as the base code path.
- TypeScript: run the package's `typecheck`/`lint`/`test` scripts from `package.json` (or `tsc --noEmit`) for the packages that own touched files. Use the repo's package manager (lockfile tells which).
- Go: `go build`, `go vet`, `go test` on the touched packages (`./path/to/pkg/...`), not the whole module unless it is small.
- Run anything over ~2 minutes in the background.

Write `checks.md`: each command, its exit code, and the failing output trimmed to the relevant lines. Mark every failure **introduced** (passes on base), **pre-existing** (also fails on base) or **not compared** (running base was not cheap).
