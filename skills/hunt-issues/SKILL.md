---
name: hunt-issues
description: Summarize what a set of changes does, whether each change is needed, and hunt the issues it can cause. No requirement needed, no decision.
disable-model-invocation: true
metadata:
  author: tungthanh
---

# Hunt issues

Fetch a set of changes, explain what they do, question whether each is needed, and hunt the issues they can cause. Same clean room and personas as a full review, without the merge decision. You are the **orchestrator**: you gather, delegate, save, and assemble; every judgement comes from a persona (see `references/delegate.md`).

**Which changes.** The current branch against its base by default. The user may instead name a branch, a commit range (`a1b2c3..HEAD`), or "uncommitted" (WIP mode in `references/gather.md`).

**Opt-outs.** Run every step by default. Skip a step only when the user says so in words, and list skipped steps at the top of the report.

## 1. Gather

Follow `references/gather.md`. A requirement is optional here: use one when step 2 of gathering finds it without asking; otherwise record "no requirement" and move on without asking the user.

## 2. Intent

Delegate to `review-intent` (mode `hunt`, assignment "whole diff", output file `intent.md`).

## 3. Checkpoint

Show the user Purpose, Behavior map, New / Changed / Broken, the Needed? section, and the number of change units. Ask them to confirm or correct. Record corrections under `## Reviewer note` in `intent.md`.

## 4. Units and Simplifier, in parallel

- `review-unit` personas in batches of 3–5 units by area (at most 6 batches), mode `hunt`, each with its own output file; merge them into `units.md`.
- One `review-simplifier`, mode `hunt`. Save to `simplifier.md`.

Done when every change unit has a block in `units.md`.

## 5. Verify

Delegate to `review-verifier` (mode `hunt`, assignment "all findings and all blocker and major questions in intent.md and units.md, all challenges", plus "fix check" in a later round). Save to `verifier.md`.

## Later rounds

When gathering finds an earlier report (round 2 or later), the run closes that report and does not hunt again. Follow **Later rounds** in `references/responses.md`: after step 1, delegate the fix check to `review-verifier` (assignment "fix check", output file `verifier.md`), then write `report.md` with the template there and render `report.html` as in step 6. Steps 2 to 5 run only when the user says "full review" or gathering wrote no `delta.patch`. A later round cannot skip the verifier.

## 6. Report

Write `report.md`, labelling every finding, question, challenge and runtime-check claim as `references/labels.md` says, then show the user the top issues and the path. Then run `python3 scripts/report.py <workspace>` from this skill's folder. It writes `report.html` beside `report.md`: the same ids, labels, severities and rulings as one page a person can read, filter and answer in. Give the user both paths; when the script fails, say so and carry on with `report.md`. Every id takes its ruling and final severity from `verifier.md`; rejected ids appear only in the count line, and an **upgraded** question is listed as a finding. When the verifier was skipped there is no `verifier.md`: every id counts as it was raised, at its raised severity, and the report's first line says the findings are unverified. Last, remove every worktree `context.md` lists (`git worktree remove --force <path>`), also when the review stops early.

```markdown
# Hunt: <head> → <base>

<one paragraph: what these changes do, in plain words>
Requirement: <source or "none">   Skipped: <steps or "none">   Round: <N>

## What changed
<behavior map table + New / Changed / Broken + blast radius>

## Needed?
<changes without evidence of need: dead code, no-ops, duplicates>

## Issues
<confirmed, downgraded and upgraded findings, ranked blocker → nit; each: F-id, label, unit, file:line, what can go wrong, suggestion; then check failures marked introduced>

## Open questions
<Q-ids not rejected, each with its `question` label, blocker first; then unproven findings, each with what would settle it>

## Simplification challenges
<confirmed challenges, each labelled `suggestion (non-blocking)`>

## Checks
<pass/fail per command; each failure introduced, pre-existing or not compared>

## Needs runtime check
<`FYI` claims personas tagged `needs runtime check`, with unit and why>

## Manual test plan
<numbered checks: action → expected result; one per New/Changed behavior, issue, and runtime-check claim>

## Change units
| ID | Intent | Verdict |
Verifier rejected N findings.

---
Responding: record an answer for every id in `responses.md` in this folder, with the statuses in `references/responses.md`. Running the hunt again then checks each one.
```

When the user answers ids in the conversation, write each answer to `responses.md` as a `decided` line for that id only, with the date, in their words.
