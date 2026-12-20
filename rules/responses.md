# Responses

`responses.md` in the review workspace records the answers to a report's F, Q and S ids, so the next round can check each one. One line per id:

```
<id>: <status>: <detail>
```

## Statuses

Two people answer, and each has their own statuses.

**The author** (the user deciding what the code should do) answers questions:

- **decided**: the author's decision, in their words, with the date. Record it only from what the author actually said about that id. A recommendation they did not reply to, silence, or an answer about other ids is not a decision.

**The implementer** (whoever fixes the code) answers findings, challenges and decided questions:

- **fixed**: the code changed; name the file and function.
- **accepted**: a simplification challenge was applied.
- **defended**: the code stays as it is; cite evidence it is needed now (a requirement line, an ADR, a caller at `file:line`, a `decided` line). Without evidence it stays open.

**Either**:

- **open**: not answered yet, or left on purpose (say which). Write unanswered ids as `open` rather than leaving them out.

## Rules

- One question per id. A report that needs two answers gives them two ids.
- Ids are unique across rounds: round 1 ids are bare (`F-U3-1`, `Q-I2`, `S1`), and ids first raised in round N carry `R<N>-` in front (`R2-F-U3-1`; `R2-F-D1` for a finding the fix check raises on the delta).
- The orchestrator writes `decided` lines when the author answers in the conversation; the implementer writes `fixed`, `accepted` and `defended` lines.
- Append each round under its own heading (`## Round <N>`); never rewrite an earlier round's lines.

## Ruling on an earlier round

The verifier rules each earlier id that is not marked `settled`:

- **resolved**: the new code no longer has the problem, whether or not a `fixed` or `accepted` line claims it; or `decided`, and the new code does what was decided.
- **defended**: `defended`, and the evidence holds.
- **open**: the problem is still in the code and nothing defends it: no answer, a defense without evidence, a claimed fix the code does not show, or a decision the code does not implement.

## Later rounds

A round above 1 exists to close the earlier report. Hunting the whole diff again finds a new list every time and never ends, so a later round runs one step in place of the Intent, Unit and Simplifier steps: the **fix check**, the verifier with assignment "fix check", on `delta.patch`. It rules every earlier id not yet `settled`, checks what each changed hunk breaks, and names **new work**: hunks that answer no earlier id.

The round ends in one of two results:

- **Not done**: an earlier id still **open** that was blocking or has a `decided` line (the verifier's Blocked column says `yes`); a delta finding of blocker or major severity; a check failure marked **introduced**; or new work, which no round has reviewed.
- **Done**: none of these.

Everything else still open (minor and nit ids, unanswered questions, backlog lines) goes under `## Backlog` and does not call for another round. New work is reviewed by running the skill again with "full review".

The user can say "full review" in any later round: every step then runs on the whole diff as in round 1, the verifier also gets "fix check", and the result above is added to the report.

Report of a later round:

```markdown
# Fix check: <head> → <base>, round <N>

**Result: <Done | Not done>**: <one line: the main reason>

## Earlier round
<the verifier's table: every earlier id not yet `settled`, with its status>

## Delta findings
<R<N>-F-D ids, each with its label from `labels.md`: what the fix broke, file:line, suggestion>

## New work
<hunks that answer no earlier id; "none" when there are none>

## Checks
<pass/fail per command; each failure introduced, pre-existing or not compared>

## Backlog
<ids still open that do not block, each with its label from `labels.md`, unanswered blocker and major questions first; then the verifier's backlog lines>

## Manual test plan
<numbered checks: action → expected result; one per id ruled resolved, one per delta finding>
```
