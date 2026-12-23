"""Check how shared rules are bundled."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
