"""Tests for scripts/build.py: the persona frontmatter check.

Run with `make test`. Each test writes personas into a temporary folder used as the repo root.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build  # noqa: E402


def load(frontmatter):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "personas").mkdir()
        (root / "personas" / "p.md").write_text(f"---\n{frontmatter}\n---\n\nBody.\n")
        with mock.patch.object(build, "ROOT", root):
            return build.load_personas()


class PersonaFrontmatter(unittest.TestCase):
    def test_known_fields_load(self):
        [(meta, body)] = load("name: p\ndescription: does p\ntools: Read")
        self.assertEqual(meta["name"], "p")
        self.assertEqual(body, "Body.\n")

    def test_unknown_field_fails(self):
        with self.assertRaises(SystemExit) as cm:
            load("name: p\ndescription: does p\ntool: Read")
        self.assertIn("unknown frontmatter field(s) tool", str(cm.exception))

    def test_missing_description_fails(self):
        with self.assertRaises(SystemExit) as cm:
            load("name: p")
        self.assertIn("missing frontmatter field(s) description", str(cm.exception))


class ConfStatusline(unittest.TestCase):
    """conf_statusline sets only statusLine in settings.json under a temporary home."""

    def run_in_home(self, settings=None, dry_run=False):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            path = home / ".claude" / "settings.json"
            if settings is not None:
                path.parent.mkdir()
                path.write_text(build.json.dumps(settings))
            with mock.patch.object(build, "HOME", home), mock.patch("builtins.print"):
                build.conf_statusline(dry_run)
            return build.json.loads(path.read_text()) if path.exists() else None

    def test_sets_status_line_and_keeps_other_settings(self):
        result = self.run_in_home({"theme": "dark", "statusLine": {"type": "command", "command": "old"}})
        self.assertEqual(result, {"theme": "dark", "statusLine": build.STATUS_LINE})

    def test_creates_settings_when_missing(self):
        self.assertEqual(self.run_in_home(), {"statusLine": build.STATUS_LINE})

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.run_in_home({"theme": "dark"}, dry_run=True), {"theme": "dark"})


class BundledFiles(unittest.TestCase):
    def test_report_changes_make_build_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist/skills").mkdir(parents=True)
            (root / "scripts").mkdir()
            (root / "scripts/report.py").touch()
            (root / "dist/.built").touch()
            with mock.patch.object(build, "ROOT", root), mock.patch.object(build, "DIST", root / "dist"):
                self.assertFalse(build.build_is_stale())
                stamp = (root / "dist/.built").stat().st_mtime + 5
                os.utime(root / "scripts/report.py", (stamp, stamp))
                self.assertTrue(build.build_is_stale())

    def test_mentor_bundles_its_notebook_without_review_resources(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(build, "DIST", Path(tmp) / "dist"), mock.patch("builtins.print"):
            with mock.patch.object(build, "load_config", return_value=(["codex"], set())):
                build.build()
            source = build.ROOT / "skills/mentor-me"
            out = build.DIST / "skills/mentor-me"
            for path in ("SKILL.md", "references/trace.md"):
                self.assertEqual((source / path).read_bytes(), (out / path).read_bytes())
            meta, body = build.parse_frontmatter((out / "SKILL.md").read_text())
            self.assertEqual(build.author_of(meta), "tungthanh")
            self.assertIn("references/trace.md", body)
            self.assertEqual({p.name for p in (out / "references").iterdir()}, {"trace.md"})
            self.assertFalse((out / "personas").exists())
            self.assertFalse((out / "scripts/report.py").exists())
            self.assertIn("allow_implicit_invocation: false", (out / "agents/openai.yaml").read_text())

    def test_report_and_agent_permissions(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(build, "DIST", Path(tmp) / "dist"), mock.patch("builtins.print"):
            with mock.patch.object(build, "load_config", return_value=(["claude"], set())):
                build.build()
            for skill in ("review-pr", "hunt-issues"):
                script = build.DIST / "skills" / skill / "scripts/report.py"
                self.assertEqual(script.read_bytes(), (build.ROOT / "scripts/report.py").read_bytes())
            agent = build.DIST / "claude/agents/review-verifier.md"
            self.assertIn(f"disallowedTools: {build.CLAUDE_DISALLOWED}", agent.read_text().split("---")[1])


if __name__ == "__main__":
    unittest.main()
