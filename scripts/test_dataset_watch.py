"""dataset-watch.py: a change registers one job, a group shares one, an open job is never doubled.

    python scripts/test_dataset_watch.py
"""
import contextlib
import importlib.util
import io
import pathlib
import tempfile
import unittest

_s = importlib.util.spec_from_file_location("dataset_watch", pathlib.Path(__file__).with_name("dataset-watch.py"))
w = importlib.util.module_from_spec(_s)
_s.loader.exec_module(w)


class Watch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name in ("LIST", "JOBS", "PROBES"):
            self.addCleanup(setattr, w, name, getattr(w, name))
        w.LIST, w.JOBS = (pathlib.Path(tmp.name) / n for n in ("watch.csv", "jobs.md"))
        w.JOBS.write_bytes("# Jobs\r\n\r\n## NEXT JOB NUMBER: 7\r\n\r\n## 3 · Old\r\n\r\ntext\r\n".encode())
        self.now = {"a": "2", "b": "2", "c": "2"}
        w.PROBES = {"fake": self.probe}
        w.save([{**dict.fromkeys(w.FIELDS, ""), "id": i, "title": i, "probe": "fake", "group": g, "held": "1", "seen": "1"}
                for i, g in (("a", ""), ("b", "m"), ("c", "m"))])

    def probe(self, r):
        if self.now[r["id"]] is None:
            raise ValueError("gone")
        return self.now[r["id"]]

    def quiet(self, f, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return f(*args)

    def rows(self):
        return {r["id"]: r for r in w.load()}

    def jobs(self):
        return w.JOBS.read_bytes().decode()

    def test_one_job_a_source_one_a_group_and_none_twice(self):
        self.assertEqual(self.quiet(w.check, False), 0)
        self.assertEqual([self.rows()[i]["job"] for i in "abc"], ["7", "8", "8"])
        text = self.jobs()
        self.assertIn("NEXT JOB NUMBER: 9", text)
        self.assertEqual(text.count("\n## "), 4)
        self.assertNotIn("\n", text.replace("\r\n", ""))
        self.now["a"] = "3"
        self.quiet(w.check, False)
        self.assertEqual(self.jobs(), text)
        self.assertEqual(self.rows()["a"]["seen"], "3")

    def test_a_late_source_joins_its_groups_open_job(self):
        self.now["c"] = "1"
        self.quiet(w.check, False)
        self.now["c"] = "2"
        self.quiet(w.check, False)
        self.assertEqual((self.rows()["b"]["job"], self.rows()["c"]["job"]), ("8", "8"))

    def test_taken_clears_and_the_next_release_opens_a_new_job(self):
        self.quiet(w.check, False)
        self.quiet(w.taken, ["a"])
        self.assertEqual((self.rows()["a"]["held"], self.rows()["a"]["job"]), ("2", ""))
        self.now["a"] = "3"
        self.quiet(w.check, False)
        self.assertEqual(self.rows()["a"]["job"], "9")

    def test_a_dead_probe_is_registered_once_and_its_recovery_hides_nothing(self):
        self.now.update(a=None, b="1", c="1")
        for night in range(1, w.FAILS + 2):
            self.assertEqual(self.quiet(w.check, False), 1)
            self.assertEqual(bool(self.rows()["a"]["job"]), night >= w.FAILS)
        self.assertEqual(self.jobs().count("no longer works"), 1)
        self.now["a"] = "2"
        self.quiet(w.check, False)
        self.assertEqual(self.rows()["a"]["job"], "8")

    def test_dry_run_writes_nothing(self):
        before = w.LIST.read_bytes(), w.JOBS.read_bytes()
        self.quiet(w.check, True)
        self.assertEqual((w.LIST.read_bytes(), w.JOBS.read_bytes()), before)


if __name__ == "__main__":
    unittest.main()
