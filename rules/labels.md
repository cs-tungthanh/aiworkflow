# Labels

Every finding, question, challenge and note in a report carries a [Conventional Comments](https://conventionalcomments.org/) label, so a reader sees at a glance what it asks of them. The label is worked out from the id's kind and final severity; nobody picks it, so it can never disagree with the result.

| Item | Final severity | Label |
|---|---|---|
| Finding (F id, or an **upgraded** question) | blocker, major | `issue (blocking)` |
| Finding | minor | `suggestion (non-blocking)` |
| Finding | nit | `nit (non-blocking)` |
| Question (Q id, or an **unproven** finding) | blocker, major | `question (blocking)` |
| Question | minor, nit | `question (non-blocking)` |
| Simplification challenge (S id) | — | `suggestion (non-blocking)` |
| Claim tagged `needs runtime check`, or any note that asks nothing | — | `FYI` |

The final severity is the one `verifier.md` gives, or the raised one when the verifier did not rule on the id. Use `## Blocking` for blocking findings and introduced check failures. Keep questions in Questions. Earlier ids retain their original labels in Earlier round, even when an unimplemented decision prevents closure.

Write the label right after the id in report lines, and at the start of each draft review comment:

```
- F-U2-1 issue (blocking): retry hides a deterministic failure, at `api.py:40`. Suggestion: fix the caller.

`api.py:40`
**issue (blocking):** This retry wraps a call that fails the same way every time. Could we fix the caller instead?
```
