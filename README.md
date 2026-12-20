# ai-workflow

Personal agent skills: a clean-room PR review, an issue hunt and a simplicity check, run by four personas that never change the repository, plus a few helpers.

## Skills

| Skill | Use | What it does |
|---|---|---|
| `review-pr` | `/review-pr [branch]` | Review a branch against its requirement and recommend Merge, Request changes or Discuss |
| `hunt-issues` | `/hunt-issues [branch\|range\|uncommitted]` | Summarize changes, question whether each is needed, and hunt issues; no decision |
| `simplify-check` | `/simplify-check` | Challenge unneeded complexity in work in progress |
| `in-your-own-words` | `/in-your-own-words` | Restate the goal, the problem and any assumptions before acting |
| `mentor-me` | `/mentor-me [topic\|continue\|quiz]` | Trace a PR, design decision or unfamiliar code from input to output, one step at a time |
| `chatgpt-web` (off) | `/chatgpt-web` | Get a second opinion from ChatGPT web through `mcp/chatgpt-web` |
| `chatgpt-review-plan` (off) | `/chatgpt-review-plan <plan> [goal]` | Have ChatGPT web review a plan, with each point checked against the repo |

The review skills only run when you call them. Every step runs by default; say "skip simplifier", "no checks", "no checkpoint" or "skip verifier" to leave one out.

## Learn a code path

Call `/mentor-me` for the current branch, or give it a question. For example, try `/mentor-me Why does the build check which reference a skill names?`

Start with a skill that links only to [its own trace format](skills/mentor-me/references/trace.md). What lands in its installed folder? The mentor shows the expected result, then walks through the build one decision at a time. Say "next" to follow the example, ask about a line, or change the input to a shared rule and see what else gets bundled.

Use `/mentor-me continue` to pick up an unfinished lesson or `/mentor-me quiz` to check what you covered. Notes stay in `.mentor-me/` at the project root. If Git would include them, the mentor asks before adding a local exclusion. Say "no notes" to stay in chat.

## How a review runs

```
gather (diff, requirement, rulebook, checks) → .scratch/reviews/<kind>-<slug>/
   └─► Intent ─► checkpoint (you confirm purpose) ─┬─► Unit reviewers (parallel) ─┬─► Verifier ─► report.md
                                                  └─► Simplifier                 ─┘
```

- **Clean room:** the orchestrator only gathers and assembles. Every judgement comes from a persona that sees the files, never the conversation that wrote the code.
- **Hand-off:** `responses.md` records an answer per finding, and the next run verifies them (`rules/responses.md`).
- **Later rounds close, they do not hunt again:** running a skill again after fixes starts a fix check on what changed since the last report. It rules every earlier id not yet settled, looks for what the fixes broke, and ends **Done** or **Not done**; leftovers that do not block go to a Backlog. Say "full review" to run every step again.
- **Manual test plan:** each report ends with checks for anything that needs a runtime test.
- **Labels:** every finding, question and challenge carries a Conventional Comments label (`issue (blocking)`, `suggestion`, `nit`, `question`, `FYI`), worked out from its kind and severity (`rules/labels.md`).
- **Report for people:** `report.html` beside `report.md` shows the same findings as one page: filter by severity, open the verifier's evidence, tick the test plan, and copy your answers as `responses.md` lines.

## Install and use

```bash
make install
```

The optional browser shortcut in `claude/CLAUDE.md` requires iTerm2, its `~/.config/iterm2/it2` helper and a peer session named Browser. Reviews still work without it.

This builds `dist/` and symlinks each skill and persona into the tool's folders. Nothing is copied, so the installed skills always match the last build.

| Command | When |
|---|---|
| `make` | After editing a skill, persona, rule or bundled script such as `scripts/report.py` |
| `make install` | After adding, renaming, deleting or switching a skill or tool |
| `make status` | To see what this repo owns, who authored it and what is off |
| `make test` | Run the tests in `tests/` locally after editing a script. CI only scans for secrets with Gitleaks. |
| `make conf:statusline` | Once per machine, after `make install`; points `statusLine` in `~/.claude/settings.json` at the linked status line |
| `make graph` | To write `dist/graph.html`, a map of skills, personas and rules |
| `make uninstall` | To remove the links |
| `make clean` | To delete `dist/` and caches |

Add `DRY=1` to `install` or `uninstall` to preview. Three things to know:

- The links point into `dist/`, so a failed build or `make clean` breaks the installed skills until the next `make`.
- Run these from the main checkout, not a git worktree; the links point at the checkout that made them.
- Install only replaces or removes what it created.

### Global instructions

`claude/CLAUDE.md` is the global Claude Code instructions file. `make install` links `~/.claude/CLAUDE.md` straight to it, not through `dist/`, so edits apply at once and `make clean` does not break it. If a real file is already at `~/.claude/CLAUDE.md`, install stops; merge it into `claude/CLAUDE.md`, delete it, and run `make install` again. `make uninstall`, or turning `claude` off, removes the link.

`claude/statusline.sh` is the Claude Code status line, linked to `~/.claude/statusline.sh` the same way. Run `make conf:statusline` once to point `statusLine` in `~/.claude/settings.json` at it; it changes only that entry.

## Configuration

`skills.conf` turns tools and skills on or off. Anything not listed is on.

```
[tools]
claude = on
codex  = off

[skills]
review-pr   = on
chatgpt-web = off
```

- A tool or skill that is off is not built, and its links are removed on the next `make install`.
- A persona is installed only while an enabled skill uses it.
- Every `SKILL.md` must name its owner in the frontmatter, as `metadata:` followed by `  author: <name>`. The build fails without it.

Where each tool's links go:

| Tool | Skills | Personas |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `~/.claude/agents/` |
| Codex | `~/.agents/skills/` | `~/.codex/agents/` |
| Cursor | reads both folders above | `~/.cursor/agents/` |

Known gaps: Cursor may list a skill twice when both skill folders are in use, and Codex personas cannot be made read-only, so they rely on their instructions not to edit.

## Layout

```
skills/      one SKILL.md per skill
personas/    persona prompts; {{include rules/x.md}} is inlined at build time
rules/       shared rules the skills and personas read
claude/      CLAUDE.md and statusline.sh, linked into ~/.claude/
scripts/     build.py (build, install, status), graph.py, and report.py (renders report.html; shipped inside the review skills)
skills.conf  which tools and skills are on
mcp/         standalone MCP servers, set up by hand (see each README)
dist/        generated, do not edit
```

## Secret scanning

Commits are scanned with [gitleaks](https://github.com/gitleaks/gitleaks). After cloning, enable the pre-commit hook once:

```bash
brew install gitleaks
git config core.hooksPath .githooks
```

CI scans the full history on pushes to `main` and on pull requests.
