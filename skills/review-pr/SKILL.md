---
name: review-pr
description: Clean-room review of a branch or PR against its requirement, ending in a merge / request changes / discuss recommendation.
disable-model-invocation: true
metadata:
  author: tungthanh
---

# Review PR

Review the changes on a branch against the requirement they implement, through four personas, and recommend a decision. You are the **orchestrator**: you gather, delegate, save, and assemble. Every judgement comes from a persona (see `references/delegate.md`, the clean room). The decision itself stays with the user; you recommend and never post comments or merge.

**Opt-outs.** Run every step by default. Skip a step only when the user says so in words ("skip simplifier", "no checks", "no checkpoint", "skip verifier"), and list skipped steps at the top of the report.

## 1. Gather

Follow `references/gather.md` to pin the diff, find the requirement, build the rulebook, and run the checks. When this branch fixes an earlier review (a later round, or a **follow-up review** on a new branch), gathering also carries the earlier round over. Done when the workspace holds `context.md`, `diff.patch`, `commits.txt`, `files.txt`, `requirement.md`, `rulebook.md`, `checks.md`.

## 2. Intent

Delegate to `review-intent` (mode `review`, assignment "whole diff", output file `intent.md`).

## 3. Checkpoint

Show the user, from `intent.md`: Purpose, Behavior map, New / Changed / Broken, the Scope table, and the number of change units. Ask them to confirm or correct. Record any correction under a `## Reviewer note` heading at the end of `intent.md`, then continue. From here on, a **finding** is an F id (❌), a **question** is a Q id (❓) and a **challenge** is an S id; `intent.md` already holds the first ones (`F-I…`, `Q-I…`).

## 4. Units and Simplifier, in parallel

Start these together:

- `review-unit` personas: group the change units by area into batches of 3–5 units (at most 6 batches; make batches bigger before adding a seventh). One persona per batch, each with its own output file; merge them into `units.md` (see `references/delegate.md`).
- One `review-simplifier` (assignment "all change units"). Save to `simplifier.md`.

Done when every change unit in `intent.md` has a block in `units.md`.

## 5. Verify

Delegate to `review-verifier` (assignment "all findings and all blocker and major questions in intent.md and units.md, all challenges", plus "fix check" in a later round). Save to `verifier.md`.

## 6. Decide and report

Apply this rule mechanically. Every id takes its ruling and final severity from `verifier.md`; a minor or nit question, which the verifier does not rule on, counts as it was raised. **Rejected** ids count for nothing, and an **upgraded** question counts as a finding. When the verifier was skipped there is no `verifier.md`: every id counts as it was raised, at its raised severity, and the report's first line says the findings are unverified.

- **Request changes**: any **confirmed**, **downgraded** or **upgraded** finding whose final severity is blocker or major, any check failure that `checks.md` marks **introduced**, or, in a later round, a **Not done** result for any reason but new work.
- **Discuss**: otherwise, any question, any **unproven** finding, any confirmed challenge, any check failure marked **not compared**, or, in a later round, new work or an earlier blocker or major question still without an answer.
- **Merge**: none of the above. In a later round that is a **Done** result; what is left sits in the Backlog.

A missing or partial requirement item, a broken contract and a not-asked behavior need no rule of their own: `intent.md` raises each as a finding or question, and the verifier rules on it like any other.

Write `report.md` with the template below, labelling every finding, question, challenge and runtime-check claim as `references/labels.md` says. Then show the user the decision line, the blocking list, and the path to `report.md`. Then run `python3 scripts/report.py <workspace>` from this skill's folder. It writes `report.html` beside `report.md`: the same ids, labels, severities and rulings as one page a person can read, filter and answer in. Give the user both paths; when the script fails, say so and carry on with `report.md`.

Build the **Manual test plan** mechanically: one check per New and Changed behavior in `intent.md`, one per finding or question, and one per claim a persona tagged `needs runtime check`. Each check says what to do and what should happen.

Last, remove every worktree `context.md` lists (`git worktree remove --force <path>`), also when the review stops early.

```markdown
# Review: <head> → <base>

**Recommendation: <Merge | Request changes | Discuss>**: <one line: the main reason>
Requirement: <source>   Skipped: <steps or "none">   Round: <N>

## Purpose
## Behavior change
<behavior map table + New / Changed / Broken + blast radius, from intent.md>

## Scope
<scope table, not asked, done-but-wrong>

## Checks
<pass/fail per command; each failure introduced, pre-existing or not compared>

## Blocking
<F-ids: confirmed, downgraded and upgraded blocker and major findings, each: id, `issue (blocking)`, unit, file:line, what, suggestion; then earlier-round ids still open that were blocking or decided; then introduced check failures>

## Non-blocking
<F-ids: minor and nit findings, each with its `suggestion` or `nit` label>

## Questions for the author
<Q-ids not rejected, one question per id, each labelled `question (blocking)` or `question (non-blocking)`, blocker first; then unproven findings, each with what would settle it>

## Simplification challenges
<S-ids: confirmed challenges, in the Challenge format, each labelled `suggestion (non-blocking)`>

## Change units
| ID | Intent | Verdict |

## Earlier round      (later rounds only)

## Needs runtime check
<`FYI` claims personas tagged `needs runtime check`, each with its unit and why the code alone can't settle it>

## Manual test plan
<numbered checks: action → expected result; grouped by area>

## Draft review comments
<one per finding, question and challenge: `file:line`, then the comment text starting with its bold label (`**issue (blocking):**`), written as a colleague's question or request>

---
Responding: record an answer for every F/Q/S id in `responses.md` in this folder, using the statuses in `references/responses.md` (`decided` for the author; `fixed`, `accepted`, `defended` for the implementer; `open` otherwise). A defense without evidence stays open. Claims under "Needs runtime check" are unverified: confirm them before documenting or relying on them. Then run the review again.
```

Rejected findings go nowhere in the report except a count line under Change units ("Verifier rejected N findings").

## Later rounds

When gathering finds an earlier report (round 2 or later), the run closes that report and does not hunt again. Follow **Later rounds** in `references/responses.md`: after step 1, delegate the fix check to `review-verifier` (assignment "fix check", output file `verifier.md`), then write `report.md` with the template there, adding a `**Recommendation: …**` line from the rule in step 6, and render `report.html` as in step 6. Steps 2 to 5 run only when the user says "full review" or gathering wrote no `delta.patch`. A later round cannot skip the verifier.

## 7. Record the author's answers

When the user answers questions from the report in the conversation, write each answer to `responses.md` as a `decided` line for that id only, with the date, in their words (`references/responses.md`). Ids they did not answer stay `open`, even when you recommended something.
