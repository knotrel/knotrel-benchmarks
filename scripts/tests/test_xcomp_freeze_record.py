"""Unit tests of the freeze record builder (``xcomp_freeze_record.py``). Synthetic directories only;
no product runs."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcomp_freeze_record as fr  # noqa: E402


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class TreeTests(unittest.TestCase):
    def test_tree_hash_is_the_sorted_shasum_list(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "t"
            (root / "b").mkdir(parents=True)
            (root / "a.txt").write_bytes(b"x")
            (root / "b/c.txt").write_bytes(b"y")
            (root / "link").symlink_to(root / "a.txt")
            lines = fr.file_lines(root, "p/")
            self.assertEqual(lines, [f"{sha(b'x')}  p/a.txt", f"{sha(b'y')}  p/b/c.txt"])
            self.assertEqual(fr.tree_hash(lines), sha("".join(ln + "\n" for ln in lines).encode()))
            alias = Path(d) / "alias"
            alias.symlink_to(root)  # a symbolic link at the top is followed
            self.assertEqual(fr.file_lines(alias, "p/"), lines)

    def test_import_closure_follows_imports_inside_scripts(self):
        with tempfile.TemporaryDirectory() as d:
            s = Path(d)
            (s / "main.py").write_text("import json\nimport helper\ndef f():\n    from late import x\n")
            (s / "helper.py").write_text("from deep import y\n")
            (s / "deep.py").write_text("")
            (s / "late.py").write_text("")
            (s / "unused.py").write_text("")
            self.assertEqual(fr.import_closure(["main.py"], s), ["deep.py", "helper.py", "late.py", "main.py"])

    def test_real_closure_covers_the_window_tools(self):
        closure = fr.import_closure(fr.ENTRY_POINTS)
        for name in ("run_xcomp_window.py", "analyze_xcomp.py", "analyze_cf5.py", "cli_paths.py",
                     "interference_gate.py", "host_memory.py", "xcomp_settle.py"):
            self.assertIn(name, closure)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.prep, self.camp = root / "prep", root / "camp"
        (self.prep / "specs").mkdir(parents=True)
        specs = {
            "specs/f-g1-hub-1000000.json": {"window": "f-g1-hub-1000000", "block": "G1", "dataset": "hub-1000000",
                                            "arms": ["K-CF-D", "PG-CTE", "N4J-CY"]},
            "specs/f-i-rep1.json": {"window": "f-i-rep1", "block": "I", "dataset": "g1-datasets",
                                    "datasets": ["hub-1000000"], "arms": ["PG-L", "PGK-F", "N4J-GDS"]},
            "specs/plan-f-g1-hub-1000000-K-CF-D.json": {"stages": []},
        }
        order = {"campaign_seed": 1518, "windows": [
            {"window": "f-g1-hub-1000000", "matrix_block": "G1", "dataset": "hub-1000000", "rounds": 6,
             "seed": 7, "open_loop_s": 15},
            {"window": "f-i-rep1", "matrix_block": "I", "dataset": "g1-datasets", "rounds": 1, "seed": 0,
             "open_loop_s": None}]}
        lines = []
        for rel, value in list(specs.items()) + [("ORDER.json", order), ("RATES.json", {})]:
            data = json.dumps(value).encode()
            (self.prep / rel).write_bytes(data)
            lines.append(f"{sha(data)}  {rel}")
        (self.prep / "SPECS.sha256").write_text("".join(ln + "\n" for ln in lines))
        s0 = root / "s0"
        (s0 / "datasets/hub-1000000").mkdir(parents=True)
        (s0 / "datasets/hub-1000000/edges.csv").write_text("1,2\n")
        (s0 / "traces").mkdir()
        (s0 / "traces/hub-1000000.jsonl").write_text("{}\n")
        for kind in ("knotrel-durable", "pg-g1", "neo4j", "pg-g3", "neo4j-gds"):
            (s0 / "pristine" / kind / "hub-1000000").mkdir(parents=True)
            (s0 / "pristine" / kind / "hub-1000000" / "PREPARED.json").write_text(kind)
        (s0 / "INPUTS.sha256").write_text(f"{sha(b'1,2' + chr(10).encode())}  datasets/hub-1000000/edges.csv\n")
        self.camp.mkdir()
        for name in ("datasets", "traces", "pristine"):
            (self.camp / name).symlink_to(s0 / name)
        self.s0 = s0
        self.saved = (fr.products, fr.environment, fr.git_state)
        fr.products = lambda tools: {"binaries": {}, "trees": {}, "archives": {}}
        fr.environment = lambda: {"macos": "test"}
        fr.git_state = lambda path: {"commit": "c0ffee", "dirty": False, "dirty_paths": []}
        self.xcomp = root / "xcomp"
        self.xcomp.write_bytes(b"binary")

    def tearDown(self):
        fr.products, fr.environment, fr.git_state = self.saved
        self.tmp.cleanup()

    def build(self, approval=None, sessions=None):
        tools = fr.rw.Tools(Path(self.tmp.name), self.xcomp)
        return fr.build(self.camp, tools, "8ed6d4b5", Path(self.tmp.name), sessions or {"S2": ["f-g1-hub-1000000"]},
                        approval, self.prep)

    def test_draft_record(self):
        record, every = self.build()
        self.assertEqual((record["status"], record["approval"]), ("DRAFT", None))
        self.assertEqual(record["load_tool"], {"sha256": sha(b"binary"), "built_from_commit": "8ed6d4b5"})
        ds = record["inputs"]["datasets"]["hub-1000000"]
        # G1 needs the K-CF-D, PG-CTE and N4J-CY copies; block I only the feeder's and GDS's.
        self.assertEqual(sorted(ds["pristine"]), ["knotrel-durable", "neo4j", "neo4j-gds", "pg-g1", "pg-g3"])
        self.assertEqual(ds["trace"], sha(b"{}\n"))
        self.assertEqual(record["inputs"]["list_sha256"], fr.tree_hash(every))
        self.assertTrue(record["inputs"]["checked_against_s0_inputs"])
        self.assertEqual([w["status"] for w in record["windows"]], ["frozen", "smoke pending"])
        self.assertEqual(record["block_I"]["status"], "smoke pending")
        self.assertEqual(record["sessions"], {"S2": ["f-g1-hub-1000000"]})
        self.assertIn("scripts/run_xcomp_window.py", record["scripts"])
        self.assertIn("PLAN.md", record["protocol"]["files"])
        self.assertEqual(record["rules"]["analysis_schema"], "xcomp-analysis-2")
        self.assertTrue(any(k.endswith("postgresql/postgresql-common.conf") for k in record["config"]))

    def test_approval_makes_it_frozen(self):
        record, _ = self.build(approval="Approvo")
        self.assertEqual((record["status"], record["approval"]), ("FROZEN", "Approvo"))

    def test_changed_spec_is_refused(self):
        (self.prep / "RATES.json").write_text("{\"changed\": 1}")
        with self.assertRaises(fr.FreezeError):
            self.build()

    def test_input_differing_from_s0_is_refused(self):
        (self.s0 / "datasets/hub-1000000/edges.csv").write_text("1,3\n")
        with self.assertRaises(fr.FreezeError):
            self.build()

    def test_unknown_session_window_is_refused(self):
        with self.assertRaises(fr.FreezeError):
            self.build(sessions={"S2": ["f-nope"]})

    def test_verify_needs_a_frozen_record_and_matching_files(self):
        record, _ = self.build()
        src = Path(self.tmp.name) / "src"
        (self.camp / "specs").mkdir()
        for rel in record["specifications"]["files"]:
            if rel.startswith("specs/"):
                (self.camp / rel).write_bytes((self.prep / rel).read_bytes())
        repo = fr.REPO
        problems = fr.verify(record, self.camp, self.xcomp, check_inputs=True, root=repo)
        self.assertEqual(len(problems), 1)
        self.assertIn("DRAFT", problems[0])  # a draft never starts a session
        record["status"], record["approval"] = "FROZEN", "Approvo"
        self.assertEqual(fr.verify(record, self.camp, self.xcomp, check_inputs=True, root=repo), [])
        (self.camp / "specs/f-i-rep1.json").write_text("{}")
        self.xcomp.write_bytes(b"other")
        (self.s0 / "pristine/pg-g3/hub-1000000/PREPARED.json").write_text("changed")
        problems = fr.verify(record, self.camp, self.xcomp, check_inputs=True, root=repo)
        self.assertEqual(len(problems), 3, problems)
        self.assertEqual(len(fr.verify(record, self.camp, self.xcomp, check_inputs=False, root=repo)), 2)
        self.assertFalse(src.exists())

    def test_command_line_never_overwrites(self):
        out = Path(self.tmp.name) / "FREEZE.json"
        out.write_text("{}")
        import os
        os.environ["LIFECYCLE_QUALIFICATION_ROOTS"] = self.tmp.name
        with self.assertRaises(SystemExit):
            fr.main(["--camp", str(self.camp), "--xcomp", str(self.xcomp), "--xcomp-commit", "x",
                     "--out", str(out), "--inputs-list", str(Path(self.tmp.name) / "l.txt")])


if __name__ == "__main__":
    unittest.main()


class AddendaTests(unittest.TestCase):
    """Addendum A2: verify accepts a frozen file replaced through the chain of approved addenda."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "scripts").mkdir()
        self.v = [b"frozen\n", b"a1\n", b"a2\n"]
        self.h = [hashlib.sha256(x).hexdigest() for x in self.v]
        self.xcomp = self.root / "xcomp"
        self.xcomp.write_bytes(b"tool")
        self.record = {"status": "FROZEN", "approval": "Approvo", "scripts": {"scripts/a.py": self.h[0]},
                       "config": {}, "load_tool": {"sha256": hashlib.sha256(b"tool").hexdigest()},
                       "specifications": {"files": {}}}
        self.addenda = {"schema": fr.ADDENDA_SCHEMA, "freeze_record_sha256": "r", "addenda": [
            {"id": "A1", "approval": "Approvo", "files": {"scripts/a.py": {"from": self.h[0], "to": self.h[1]}}},
            {"id": "A2", "approval": "Approvo", "files": {"scripts/a.py": {"from": self.h[1], "to": self.h[2]}}}]}

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, content, addenda):
        (self.root / "scripts/a.py").write_bytes(content)
        applied = {}
        return fr.verify(self.record, self.root, self.xcomp, root=self.root, addenda=addenda,
                         applied=applied), applied

    def test_latest_approved_version_is_accepted(self):
        problems, applied = self.check(self.v[2], self.addenda)
        self.assertEqual(problems, [])
        self.assertEqual(applied, {"scripts/a.py": ["A1", "A2"]})

    def test_intermediate_version_is_a_difference(self):
        problems, _ = self.check(self.v[1], self.addenda)
        self.assertEqual(len(problems), 1)
        self.assertIn("A1, A2", problems[0])

    def test_without_addenda_a_replaced_file_differs(self):
        problems, _ = self.check(self.v[2], None)
        self.assertEqual(len(problems), 1)
        self.assertEqual(self.check(self.v[0], None)[0], [])

    def test_addenda_must_name_this_record(self):
        self.assertEqual(fr.check_addenda(self.addenda, "r"), [])
        self.assertEqual(len(fr.check_addenda(self.addenda, "other")), 1)
        bad = dict(self.addenda, addenda=[{"id": "A3", "files": {}}])
        self.assertEqual(len(fr.check_addenda(bad, "r")), 1)

    def test_campaign_files_of_an_addendum_are_checked(self):
        # Addendum A4: new window specifications are verified against the addendum's hashes.
        spec = b'{"window": "w-q4"}\n'
        add = dict(self.addenda, addenda=self.addenda["addenda"] + [
            {"id": "A4", "approval": "Approvo", "files": {},
             "campaign_files": {"specs/w-q4.json": hashlib.sha256(spec).hexdigest()}}])
        self.assertEqual(fr.check_addenda(add, "r"), [])
        problems, _ = self.check(self.v[2], add)
        self.assertEqual(problems, ["specs/w-q4.json: missing in the campaign directory (addendum A4)"])
        (self.root / "specs").mkdir()
        (self.root / "specs/w-q4.json").write_bytes(spec)
        problems, applied = self.check(self.v[2], add)
        self.assertEqual(problems, [])
        self.assertEqual(applied["specs/w-q4.json"], ["A4"])
        (self.root / "specs/w-q4.json").write_bytes(b"{}\n")
        self.assertEqual(self.check(self.v[2], add)[0], ["specs/w-q4.json: differs from addendum A4"])
        bad = dict(add, addenda=[{"id": "A4", "approval": "Approvo", "files": {},
                                  "campaign_files": {"../x": "h"}}])
        self.assertEqual(len(fr.check_addenda(bad, "r")), 1)

    def inputs_record(self, pristine_hash):
        ds = self.root / "datasets" / "d"
        ds.mkdir(parents=True, exist_ok=True)
        (ds / "edges.csv").write_text("1,2\n")
        return dict(self.record, inputs={"datasets": {"d": {
            "dataset_tree": fr.tree_hash(fr.file_lines(ds, "datasets/d/")), "pristine": {"pg-g3": pristine_hash}}}})

    def make_copy(self, content=b"base\n"):
        copy = self.root / "pristine" / "pg-g3" / "d"
        copy.mkdir(parents=True, exist_ok=True)
        (copy / "PG_VERSION").write_bytes(content)
        return fr.tree_hash(fr.file_lines(copy, "pristine/pg-g3/d/"))

    def test_empty_pristine_copy_is_refused(self):
        # Addendum A5: the freeze recorded missing copies as empty trees and verify passed.
        (self.root / "scripts/a.py").write_bytes(self.v[0])
        record = self.inputs_record(fr.EMPTY_TREE)
        problems = fr.verify(record, self.root, self.xcomp, check_inputs=True, root=self.root)
        self.assertEqual(len(problems), 1)
        self.assertIn("pristine/pg-g3/d: recorded as an empty tree", problems[0])
        self.assertEqual(fr.EMPTY_TREE, fr.tree_hash(fr.file_lines(self.root / "nowhere")))

    def test_new_file_of_an_addendum_is_checked(self):
        # Addendum A6: a configuration file no frozen record lists is checked like a frozen one.
        (self.root / "scripts/a.py").write_bytes(self.v[0])
        (self.root / "config").mkdir()
        new = self.root / "config/extra.env"
        new.write_bytes(b"X=1\n")
        add = {"schema": fr.ADDENDA_SCHEMA, "freeze_record_sha256": "r", "addenda": [
            {"id": "A6", "approval": "Approvo", "files": {},
             "new_files": {"config/extra.env": hashlib.sha256(b"X=1\n").hexdigest()}}]}
        self.assertEqual(fr.check_addenda(add, "r"), [])
        applied = {}
        self.assertEqual(fr.verify(self.record, self.root, self.xcomp, root=self.root, addenda=add, applied=applied), [])
        self.assertEqual(applied["config/extra.env"], ["A6"])
        new.write_bytes(b"X=2\n")
        self.assertEqual(fr.verify(self.record, self.root, self.xcomp, root=self.root, addenda=add),
                         ["config/extra.env: differs from addendum A6"])
        new.unlink()
        self.assertEqual(fr.verify(self.record, self.root, self.xcomp, root=self.root, addenda=add),
                         ["config/extra.env: missing (added by addendum A6)"])
        bad = {**add, "addenda": [dict(add["addenda"][0], new_files={"../x": "h"})]}
        self.assertEqual(len(fr.check_addenda(bad, "r")), 1)

    def test_addendum_sets_a_pristine_copy(self):
        (self.root / "scripts/a.py").write_bytes(self.v[0])
        record = self.inputs_record(fr.EMPTY_TREE)
        h = self.make_copy()
        add = {"schema": fr.ADDENDA_SCHEMA, "freeze_record_sha256": "r", "addenda": [
            {"id": "A5", "approval": "Approvo", "files": {}, "pristine": {"pg-g3/d": h}}]}
        self.assertEqual(fr.check_addenda(add, "r"), [])
        applied = {}
        self.assertEqual(fr.verify(record, self.root, self.xcomp, check_inputs=True, root=self.root,
                                   addenda=add, applied=applied), [])
        self.assertEqual(applied["pristine/pg-g3/d"], ["A5"])
        self.make_copy(b"changed\n")
        problems = fr.verify(record, self.root, self.xcomp, check_inputs=True, root=self.root, addenda=add)
        self.assertEqual(problems, ["pristine/pg-g3/d: differs from addendum A5"])
        bad = dict(add, addenda=[{"id": "A5", "approval": "Approvo", "files": {}, "pristine": {"../d": h}}])
        self.assertEqual(len(fr.check_addenda(bad, "r")), 1)

    def test_a_recorded_copy_still_matches_the_record(self):
        (self.root / "scripts/a.py").write_bytes(self.v[0])
        h = self.make_copy()
        self.assertEqual(fr.verify(self.inputs_record(h), self.root, self.xcomp, check_inputs=True, root=self.root), [])

    def test_chain_ignores_an_addendum_for_another_version(self):
        self.assertEqual(fr.addenda_chain(self.h[1], "scripts/a.py", self.addenda), (self.h[2], ["A2"]))
        self.assertEqual(fr.addenda_chain("x", "scripts/a.py", self.addenda), ("x", []))
