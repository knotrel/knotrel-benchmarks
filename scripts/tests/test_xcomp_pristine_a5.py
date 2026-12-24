"""Addendum A5: the build procedure of the missing block I pristine copies (no product runs)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "build_pristine", REPO / "results/ext-connectivity-v1.7.0/addendum-a5/build_pristine.py")
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)
fr = bp.fr


class BuildPristineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.s0 = self.root / "s0"
        for name in ("datasets", "traces", "pristine/neo4j", "pristine/pg-g3/g3", "pristine/neo4j-gds/g3"):
            (self.s0 / name).mkdir(parents=True)
        for kind in ("pg-g3", "neo4j-gds"):
            (self.s0 / "pristine" / kind / "g3" / "f").write_text(kind)

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, missing):
        h = {k: bp.copy_hash(self.s0, k, "g3")[0] for k in bp.KINDS}
        datasets = {"g3": {"pristine": dict(h)}}
        for kind, ds in missing:
            datasets.setdefault(ds, {"pristine": {}})["pristine"][kind] = fr.EMPTY_TREE
        return {"inputs": {"datasets": datasets}}

    def test_frozen_record_lists_exactly_the_approved_copies(self):
        record = json.loads((REPO / "results/ext-connectivity-v1.7.0/FREEZE.json").read_text())
        self.assertEqual(bp.missing_copies(record), bp.expected_missing())
        self.assertEqual(len(bp.expected_missing()), 10)

    def test_another_list_is_refused(self):
        problems = bp.layout(self.record([("pg-g3", "x")]), self.s0, self.root / "out", dry_run=True)
        self.assertIn("missing copies in the record", problems[0])
        self.assertFalse((self.root / "out").exists())

    def test_layout_links_s0_and_clones_the_g3_copies(self):
        record = self.record(bp.expected_missing())
        out = self.root / "out"
        self.assertEqual(bp.layout(record, self.s0, out, dry_run=True), [])
        self.assertFalse(out.exists())
        self.assertEqual(bp.layout(record, self.s0, out, dry_run=False), [])
        self.assertTrue((out / "datasets").is_symlink())
        self.assertTrue((out / "pristine" / "neo4j").is_symlink())
        for kind in bp.KINDS:
            self.assertFalse((out / "pristine" / kind).is_symlink())
            self.assertEqual((out / "pristine" / kind / "g3" / "f").read_text(), kind)
        self.assertEqual(bp.layout(record, self.s0, out, dry_run=False), [f"{out} exists"])

    def test_a_changed_s0_copy_is_refused(self):
        record = self.record(bp.expected_missing())
        (self.s0 / "pristine" / "pg-g3" / "g3" / "f").write_text("changed")
        problems = bp.layout(record, self.s0, self.root / "out", dry_run=True)
        self.assertEqual(problems, ["S0 pristine/pg-g3/g3 differs from the freeze record"])

    def test_record_hashes_refuses_an_empty_copy(self):
        record = self.record(bp.expected_missing())
        out = self.root / "out"
        bp.layout(record, self.s0, out, dry_run=False)
        (out / "pristine" / "pg-g3" / "ring-100000").mkdir()
        with self.assertRaises(SystemExit):
            bp.record_hashes(out, record, [])


    def test_the_addenda_set_every_empty_copy(self):
        camp = REPO / "results/ext-connectivity-v1.7.0"
        record = json.loads((camp / "FREEZE.json").read_text())
        addenda = json.loads((camp / "FREEZE-ADDENDA.json").read_text())
        replaced = fr.addenda_pristine(addenda)
        self.assertEqual(sorted((k, d) for d, k in replaced), bp.expected_missing())
        self.assertTrue(all(h != fr.EMPTY_TREE and src == "A5.1" for h, src in replaced.values()))
        built = json.loads((camp / "addendum-a5/PRISTINE-A5.json").read_text())["built"]
        self.assertEqual({f"{k}/{d}": h for (d, k), (h, _) in replaced.items()}, built)

if __name__ == "__main__":
    unittest.main()
