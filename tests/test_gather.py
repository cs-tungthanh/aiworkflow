"""Run the documented WIP snapshot in disposable repositories."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


class Snapshot(unittest.TestCase):
    def test_snapshot_excludes_scratch_and_preserves_staging(self):
        rules = (Path(__file__).resolve().parents[1] / "rules/gather.md").read_text()
        snippet = rules.split("In WIP mode", 1)[1].split("```", 2)[1].strip()
        for ignore in (".gitignore", ".git/info/exclude", "unignored", "absent"):
            with self.subTest(ignore=ignore), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
                env.update(HOME=tmp, GIT_CONFIG_NOSYSTEM="1")

                def run(*args):
                    return subprocess.check_output(args, cwd=root, env=env, text=True).strip()

                run("git", "init", "-q")
                if ignore.startswith(".git"):
                    (root / ignore).write_text(".scratch/\n")
                tracked = root / "tracked"
                tracked.write_text("original")
                run("git", "add", "-A")
                run("git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                    "commit", "-qm", "base")
                tracked.write_text("staged")
                run("git", "add", "tracked")
                tracked.write_text("working")
                (root / "new").write_text("untracked")
                if ignore != "absent":
                    (root / ".scratch").mkdir()
                    (root / ".scratch/report.md").write_text("private")

                before = run("git", "write-tree")
                tree = run("sh", "-c", snippet)
                self.assertTrue(tree)
                self.assertEqual(run("git", "diff", "--name-only", "HEAD", tree), "new\ntracked")
                self.assertEqual(run("git", "show", tree + ":tracked"), "working")
                self.assertEqual(run("git", "write-tree"), before)
                self.assertEqual(tracked.read_text(), "working")
