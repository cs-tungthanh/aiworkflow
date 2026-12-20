"""Tests for scripts/build.py: the persona frontmatter check and which skills get the shared rules.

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


class SharedRules(unittest.TestCase):
    """Only a skill that names a shared rule gets the rules and the personas they name."""

    def build_skills(self, skills):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "personas").mkdir()
        (root / "personas" / "p.md").write_text("---\nname: review-p\ndescription: A persona.\n---\n\nBody.\n")
        for ref in build.SKILL_REFERENCES:
            (root / ref).parent.mkdir(exist_ok=True)
            (root / ref).write_text("Delegate to review-p.\n")
        for name, body in skills.items():
            (root / "skills" / name).mkdir(parents=True)
            (root / "skills" / name / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: d\nmetadata:\n  author: a\n---\n\n{body}\n"
            )
        with mock.patch.object(build, "ROOT", root), mock.patch.object(build, "DIST", root / "dist"), \
                mock.patch("builtins.print"):
            build.build()
        return root / "dist" / "skills"

    def test_skill_naming_a_rule_gets_all_rules_and_personas(self):
        out = self.build_skills({"review": "Read references/gather.md first."}) / "review"
        names = {Path(ref).name for ref in build.SKILL_REFERENCES}
        self.assertEqual({p.name for p in (out / "references").iterdir()}, names)
        self.assertTrue((out / "personas" / "review-p.md").exists())

    def test_skill_with_its_own_references_gets_none(self):
        out = self.build_skills({"mentor": "Read references/notes.md first."}) / "mentor"
        self.assertFalse((out / "references").exists())
        self.assertFalse((out / "personas").exists())
