"""Tests for scripts/build.py: the persona frontmatter check.

Run with `make test`. Each test writes personas into a temporary folder used as the repo root.
"""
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


if __name__ == "__main__":
    unittest.main()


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
