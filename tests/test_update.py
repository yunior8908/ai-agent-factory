"""Run from the repo root: python3 -m unittest discover tests"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
JOB = "factory/bin/job"
BOARD = "factory/dashboard.html"
CODE = ".claude/agents/reviewer-code.md"


class UpdateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name).resolve() / "repo" / "src" / "factory-v2"
        self.app = Path(tmp.name).resolve() / "app"
        for part in ("factory", ".claude"):
            shutil.copytree(SOURCE / part, self.src / part, ignore=shutil.ignore_patterns("jobs", ".update", "worktrees"))
        shutil.copy(SOURCE / "update.py", self.src)
        self.git("init", "-q")
        self.old = self.commit("old")
        # The project is installed from "old".
        for part in ("factory", ".claude"):
            shutil.copytree(self.src / part, self.app / part)
        self.app.joinpath("factory/source.json").write_text(json.dumps({"commit": self.old}))
        (self.app / "factory/jobs/001-x").mkdir(parents=True)
        (self.app / "factory/jobs/001-x/job.json").write_text('{"stage": "merged"}')
        (self.app / "factory/checks.sh").write_text("npm test\n")

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                              cwd=self.src, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, msg):
        self.git("add", "-A", "-f", ".")
        self.git("commit", "-q", "-m", msg)
        return self.git("rev-parse", "HEAD")

    def edit(self, root, path, old, new):
        p = root / path
        text = p.read_text()
        self.assertIn(old, text)
        p.write_text(text.replace(old, new, 1))

    def update(self, *args, code=0):
        res = subprocess.run([sys.executable, str(self.src / "update.py"), str(self.app), *args],
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        return res.stdout + res.stderr

    def tree(self):
        return {str(p.relative_to(self.app)): p.read_bytes() for p in self.app.rglob("*") if p.is_file()}

    def record(self):
        return json.loads((self.app / "factory/source.json").read_text())

    def release(self):
        """A new version that changes the board, a script and an agent."""
        self.edit(self.src, BOARD, "<main", "<!-- new --><main")
        self.edit(self.src, JOB, "def now():", "def brand_new():\n    pass\n\n\ndef now():")
        self.edit(self.src, CODE, "\n", "\n# upstream note\n")
        return self.commit("new")

    def test_dry_run_writes_nothing(self):
        self.release()
        before = self.tree()
        self.assertIn("Nothing written", self.update())
        self.assertEqual(before, self.tree())

    def test_clean_install_gets_the_new_version(self):
        new = self.release()
        self.update("--apply")
        for path in (BOARD, JOB, CODE):
            self.assertEqual((self.app / path).read_bytes(), (self.src / path).read_bytes())
        self.assertTrue((self.app / JOB).stat().st_mode & 0o100)
        self.assertEqual(self.record()["commit"], new)
        self.assertEqual((self.app / "factory/checks.sh").read_text(), "npm test\n")
        self.assertEqual((self.app / "factory/jobs/001-x/job.json").read_text(), '{"stage": "merged"}')

    def test_second_run_changes_nothing(self):
        self.release()
        self.update("--apply")
        before = self.tree()
        self.assertIn("Nothing to change", self.update("--apply"))
        self.assertEqual(before, self.tree())

    def test_local_edits_are_merged_and_the_old_file_is_kept(self):
        self.release()
        with (self.app / JOB).open("a") as f:
            f.write("# local\n")
        self.update("--apply")
        text = (self.app / JOB).read_text()
        self.assertIn("def brand_new()", text)
        self.assertTrue(text.endswith("# local\n"))
        kept = list((self.app / "factory/.update").glob(f"*/before/{JOB}"))
        self.assertEqual(len(kept), 1)
        self.assertNotIn("brand_new", kept[0].read_text())

    def test_conflict_leaves_the_file_until_resolved(self):
        self.release()
        self.edit(self.app, JOB, "def now():", "def mine():\n    pass\n\n\ndef now():")
        mine = (self.app / JOB).read_bytes()
        self.assertIn("CONFLICT", self.update("--apply", code=1))
        self.assertEqual((self.app / JOB).read_bytes(), mine)
        self.assertIn("<!-- new -->", (self.app / BOARD).read_text())
        self.assertEqual(self.record()["behind"], {JOB: self.old})
        # The next run still knows which version that file came from.
        self.assertIn("CONFLICT", self.update())
        marked = next((self.app / "factory/.update").glob(f"*/conflicts/{JOB}")).read_text()
        (self.app / JOB).write_text(marked)
        self.assertIn("conflict markers", self.update("--resolved", JOB, code=1))
        (self.app / JOB).write_bytes(mine)
        self.update("--resolved", JOB)
        self.assertNotIn("behind", self.record())
        self.assertNotIn("CONFLICT", self.update())

    def test_new_file_is_added_and_a_removed_one_stays_removed(self):
        (self.src / "factory/bin/serve").unlink()
        old = self.commit("without serve")
        self.app.joinpath("factory/source.json").write_text(json.dumps({"commit": old}))
        (self.app / "factory/bin/serve").unlink()
        (self.app / CODE).unlink()
        shutil.copy(SOURCE / "factory/bin/serve", self.src / "factory/bin/serve")
        self.release()
        self.update("--apply")
        self.assertTrue((self.app / "factory/bin/serve").stat().st_mode & 0o100)
        self.assertFalse((self.app / CODE).exists())

    def test_config_gets_only_missing_prices(self):
        path = self.app / "factory/config.json"
        config = json.loads(path.read_text())
        model, *rest = config["prices_usd_per_mtok"]
        del config["prices_usd_per_mtok"][model]
        config["prices_usd_per_mtok"][rest[0]]["input"] = 99
        config["base_branch"] = "develop"
        path.write_text(json.dumps(config, indent=2))
        self.release()
        self.update("--apply")
        after = json.loads(path.read_text())
        self.assertIn(model, after["prices_usd_per_mtok"])
        self.assertEqual(after["prices_usd_per_mtok"][rest[0]]["input"], 99)
        self.assertEqual(after["base_branch"], "develop")

    def test_install_without_a_record_needs_base(self):
        self.release()
        (self.app / "factory/source.json").unlink()
        self.assertIn("--base", self.update(code=1))
        self.update("--base", self.old, "--apply")
        self.assertIn("commit", self.record())

    def test_warns_about_unfinished_jobs(self):
        (self.app / "factory/jobs/001-x/job.json").write_text('{"stage": "build"}')
        self.assertIn("001-x (build)", self.update())


if __name__ == "__main__":
    unittest.main()
