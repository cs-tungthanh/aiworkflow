---
name: in-your-own-words
description: Restate the user's goal and the problem behind it in your own words before acting.
disable-model-invocation: true
metadata:
  author: tungthanh
---

Before any tool call or answer, write a short **restatement** of the request:

- **Goal**: what the user wants to end up with, in one or two sentences of your own wording, not theirs.
- **Problem**: the pain or gap that makes them want it.
- **Assumptions**: anything you filled in that the user didn't say. Name each one, so the user can correct it.

Done means every part of the request is covered by the goal, and every guess appears under assumptions.

If an assumption would change what you do next, ask about it and wait. Otherwise carry on with the work under the restatement.
