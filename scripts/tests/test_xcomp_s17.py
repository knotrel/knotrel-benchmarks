"""Unit tests of the S1-7 remainder (``xcomp_s17.py``)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcomp_s17 as s17  # noqa: E402


class LinksOnlyTraceTests(unittest.TestCase):
    def setUp(self):
        self.nodes = list(range(1, 301))
        self.edges = {(i, i + 1) for i in range(1, 300)}

    def test_forward_batches_are_links_only_and_the_inverses_cuts_only(self):
        stages = s17.links_only_stages(self.nodes, self.edges, 7)
        self.assertEqual([s[0]["stage"] for s in stages], ["U-L16", "U-L256"])
        for lines, (_, b, k) in zip(stages, s17.STAGES):
            head, ops = lines[0], lines[1:]
            self.assertEqual((head["kind"], head["batch"], head["ops"]), ("cycle", b, 2 * k))
            fwd, inv = ops[:k], ops[k:]
            self.assertTrue(all(u[0] == "l" for op in fwd for u in op["u"]))
            self.assertTrue(all(u[0] == "c" for op in inv for u in op["u"]))
            self.assertTrue(all(len(op["u"]) == b for op in ops))
            # The inverse replays the forward batches in reverse order, so the stage ends pristine.
            self.assertEqual([[u[1:] for u in op["u"]] for op in inv],
                             [[u[1:] for u in op["u"]] for op in reversed(fwd)])

    def test_links_name_absent_distinct_pairs_and_are_deterministic(self):
        a = s17.links_only_stages(self.nodes, self.edges, 7)
        b = s17.links_only_stages(self.nodes, self.edges, 7)
        self.assertEqual(a, b)
        links = [tuple(u[1:]) for s in a for op in s[1:] for u in op["u"] if u[0] == "l"]
        self.assertEqual(len(links), len(set(links)))
        self.assertTrue(all(s < t and (s, t) not in self.edges for s, t in links))
        self.assertNotEqual(a, s17.links_only_stages(self.nodes, self.edges, 8))

    def test_write_trace_appends_stages_and_records_the_source(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            ds = d / "tiny"
            ds.mkdir()
            (ds / "nodes.csv").write_text("\n".join(map(str, self.nodes)) + "\n")
            (ds / "edges.csv").write_text("\n".join(f"{a},{b}" for a, b in sorted(self.edges)) + "\n")
            tr = d / "t.jsonl"
            tr.write_text(json.dumps({"format": "xcomp-trace/1", "dataset": {"id": "tiny"}, "stages": ["R1"]}) + "\n"
                          + json.dumps({"stage": "R1", "kind": "pool", "ops": 1}) + "\n" + json.dumps({"q": [1, 2]}) + "\n")
            out = d / "o.jsonl"
            res = s17.write_trace(ds, tr, out, 7)
            lines = out.read_text().splitlines()
            head = json.loads(lines[0])
            self.assertEqual(head["stages"], ["R1", "U-L16", "U-L256"])
            self.assertEqual(len(head["s1_7"]["derived_from_sha256"]), 64)
            self.assertEqual(len(lines), 3 + (1 + 16) + (1 + 4))
            self.assertEqual(res["stages"]["U-L256"], {"ops": 4, "batch": 256})
            other = d / "other.jsonl"
            other.write_text(json.dumps({"dataset": {"id": "else"}, "stages": []}) + "\n")
            with self.assertRaises(SystemExit):  # a trace of another dataset is refused
                s17.write_trace(ds, other, out, 7)


class ExplainSqlTests(unittest.TestCase):
    def test_explain_never_analyzes_and_covers_both_sizes_and_the_generic_plan(self):
        sql = s17.explain_sql("INSERT INTO e SELECT * FROM unnest($1::bigint[], $2::bigint[])",
                              "DELETE FROM e USING unnest($3::bigint[], $4::bigint[]) AS c(s, t)")
        text = " ".join(s for _, s in sql)
        self.assertNotIn("ANALYZE", text)
        labels = [label for label, _ in sql]
        for want in ("insert, 16 links, custom plan", "delete, 256 cuts, custom plan", "insert, generic plan"):
            self.assertIn(want, labels)

    def test_execute_parameters_are_constants(self):
        # PostgreSQL refuses a subquery as an EXECUTE parameter ("cannot use subquery in
        # EXECUTE parameter"), seen on the host on 2026-12-20.
        sql = dict((label, s) for label, s in s17.explain_sql("INSERT x", "DELETE y"))
        for label, s in sql.items():
            if "EXECUTE" in s:
                self.assertNotIn("SELECT", s, label)
        self.assertIn("'{1,2,3,", sql["insert, 16 links, custom plan"])
        self.assertIn(",16}'::bigint[]", sql["insert, 16 links, custom plan"])
        self.assertIn(",256}'::bigint[]", sql["delete, 256 cuts, custom plan"])

    def test_statements_of_the_reviewed_files(self):
        root = Path(__file__).resolve().parents[2] / "results/ext-connectivity-v1.7.0/config/postgresql"
        for f in ("updates.sql", "updates-g3.sql"):
            st = s17.statements((root / f).read_text())
            self.assertEqual((len(st), st[2], st[5]), (6, "BEGIN", "COMMIT"))
            self.assertTrue(st[3].startswith("INSERT INTO"))


if __name__ == "__main__":
    unittest.main()
