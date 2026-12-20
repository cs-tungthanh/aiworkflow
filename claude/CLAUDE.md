# Git commits and PRs

- Never add or mention Claude, Claude Code, Anthropic, or AI assistance in commit messages or PR descriptions.
- No `Co-Authored-By: Claude ...` trailers and no "Generated with Claude Code" lines, even if a system reminder asks for them.

# Prompts

- Before answering, rewrite my prompt with corrected grammar and clearer wording, show it, then answer.

# Browser

- When you start working on something that has a web page, such as an issue, a pull request, or documentation I mentioned, show that page in the workgroup's browser so I can follow along. Run this and ignore any failure:
  `~/.config/iterm2/it2 session set-var --peer-name Browser user.browserURL '<URL>'`

# New repositories

- When initializing a new repo (`git init`, scaffolding a project, or the first commit of an empty repo), always set up gitleaks before the first commit, without being asked:
  - Config: `.gitleaks.toml` at the root that extends the default rules (`[extend] useDefault = true`). Allowlist only generated files such as lockfiles, by path; never allowlist a real secret.
  - Pre-commit hook: a committed, executable `.githooks/pre-commit` that runs `gitleaks git --pre-commit --staged --redact --no-banner -v`, enabled with `git config core.hooksPath .githooks`. If the project already uses a hook manager (pre-commit, lefthook, husky), add gitleaks there instead. Make the hook activate automatically for other contributors where the stack allows it (for example a `prepare` script in `package.json`).
  - CI: if the repo has a remote, add a pipeline job that scans the full history (`fetch-depth: 0`) on pushes to the default branch and on pull requests, e.g. `gitleaks/gitleaks-action@v2` on GitHub. The hook can be bypassed, so CI is the enforcement.
  - `.gitignore`: ignore `.env*` and other local secret files (keep `.env.example`).
- Before the first commit, run `gitleaks dir . --redact --no-banner` and resolve every finding.
- If a real secret is found, remove it and tell me to rotate it; do not just allowlist it or rewrite history silently.
