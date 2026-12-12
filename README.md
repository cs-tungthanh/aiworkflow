# ai-workflow

Personal review workflow for Claude Code, Codex and Cursor: a clean-room PR review, an issue hunt, and a simplicity check, each run by the same four read-only personas.

## Skills

| Skill | Claude Code / Cursor | Codex | What it does |
|---|---|---|---|
| `review-pr` | `/review-pr [branch]` | `$review-pr` | Review a branch against its requirement; recommend Merge / Request changes / Discuss |
| `hunt-issues` | `/hunt-issues [branch\|range\|uncommitted]` | `$hunt-issues` | Summarize changes, question whether each is needed, hunt issues; no decision |
| `simplify-check` | `/simplify-check` | `$simplify-check` | Run the Simplifier on work in progress |
| `in-your-own-words` | `/in-your-own-words` | `$in-your-own-words` | Restate the goal, the problem behind it and any assumptions before acting |
| `chatgpt-web` | `/chatgpt-web`, or the agent picks it up | `$chatgpt-web` | Get a second opinion from ChatGPT web through `mcp/chatgpt-web`, or set that server up in a project |
| `chatgpt-review-plan` | `/chatgpt-review-plan <plan file> [goal]` | `$chatgpt-review-plan` | One subagent (`chatgpt-plan-reviewer`) sends the plan and goal to ChatGPT web, checks each point against the repo, and reports; you decide what changes. Rerun on the revised plan for round 2 in the same chat |

The three review skills are manual-only: they never trigger by themselves. Every step runs by default; say "skip simplifier", "no checks", "no checkpoint" or "skip verifier" to opt out.

## Flow

```
Orchestrator: gather (diff, requirement, rulebook, checks) → .scratch/reviews/<slug>/
   └─► Intent ─► checkpoint (you confirm purpose) ─┬─► Unit reviewers (N, parallel) ─┬─► Verifier ─► report.md
                                                  └─► Simplifier                    ─┘
```

- **Clean room**: the orchestrator only gathers and assembles. Every judgement comes from a persona that sees the workspace files and the repo, never the conversation that wrote the code.
- **Hand-off**: `responses.md` records an answer per id: `decided` for the author, `fixed` / `accepted` / `defended: <evidence>` for the implementer, `open` otherwise (`rules/responses.md`). The next run verifies them. A branch that fixes an earlier review gets a follow-up review that carries the earlier round over.
- **Manual test plan**: each report ends with checks built from the behavior map, findings, and claims tagged `needs runtime check`.

## Layout

```
rules/       source of truth: gather, delegate, responses, change-checks, simplicity, risk
personas/    persona prompts; {{include rules/x.md}} is inlined at build time
skills/      SKILL.md per skill (portable Agent Skills format)
Makefile     entry point: make, make install, make status, make graph, make clean (make help lists them)
scripts/     build.py generates dist/ and links it into each tool's folder; graph.py and its template graph.html draw the map
skills.conf  which tools and skills are on; the build skips the rest
dist/        generated, do not edit
mcp/         standalone MCP servers, installed by hand (see each one's README)
```

`mcp/chatgpt-web` lets an agent get a second-opinion review from ChatGPT web, using your logged-in Chrome rather than the API. The `chatgpt-web` skill tells an agent how to set it up in a project and use it. The build fills in the skill's `{{ai_workflow_root}}` with the checkout's path, so run `make install` from the main checkout, not from a worktree.

## Install

```bash
make install
```

`install` builds `dist/` and symlinks each skill and persona from the tool folders into it, so nothing is copied. After that:

- **After an edit:** run `make`. The links already point at `dist/`, so the change is live.
- **After adding, renaming or deleting a skill or persona:** run `make install` again to add the new links and remove dead ones.
- **To turn a tool or a skill on or off:** set `name = on` or `name = off` under `[tools]` or `[skills]` in `skills.conf`, then run `make install`. A tool that is off gets nothing built or linked, and its existing links are removed. Only Claude Code is on at the moment. A skill that is off is not built, and its links are removed; a persona is installed only while an enabled skill uses it. A skill not listed is on.
- **Owner:** every `SKILL.md` names its owner in the frontmatter, as `metadata:` then `  author: <name>` on the next line. The build fails for a skill without one, and `make status` prints it.
- **To see what this repo owns:** run `make status`, or `ls -l ~/.claude/skills`; skills from this repo are the links into this checkout, anything else came from elsewhere.

A build that fails halfway leaves the installed skills broken until the next good build, and so does `make clean`, which deletes `dist/` and the Python caches but leaves the links in place; use `make uninstall` to remove the links. `make graph` writes `dist/graph.html`, an interactive map of which skill delegates to which persona and which rules each one reads (`scripts/graph.py --json` prints the graph instead). `make install DRY=1` shows what it would write; `make uninstall` removes only what it installed (it refuses to overwrite files it did not create). Run all of these from the main checkout: links made from a worktree point into that worktree.

Where each tool's links go when it is on in `skills.conf`:

| Tool | Skills | Personas |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `~/.claude/agents/*.md` (tools: Read, Grep, Glob, Bash) |
| Codex | `~/.agents/skills/` (+ `agents/openai.yaml`) | `~/.codex/agents/*.toml` (`developer_instructions`) |
| Cursor | reads both skill folders above | `~/.cursor/agents/*.md` (`readonly: true`, wins over the Claude copy) |

Known gap: Cursor loads skills from both `~/.claude/skills` and `~/.agents/skills`, so it may list each skill twice. Codex cannot set a read-only sandbox per agent; its personas inherit the parent's sandbox and rely on their instructions not to edit.

## Secret scanning

Commits are scanned with [gitleaks](https://github.com/gitleaks/gitleaks) (`.gitleaks.toml`). After cloning, enable the pre-commit hook once:

```sh
brew install gitleaks
git config core.hooksPath .githooks
```

CI (`.github/workflows/gitleaks.yml`) scans the full history on pushes to `main` and on pull requests.
