"""Unit tests of the L8 driver (``run_l2q_l8.py``): reading the guide, substitutions, the gate."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import run_l2q_l8 as l8  # noqa: E402

GUIDE = """# Guide

### `exclude <node>`

Run `knotrel-server cluster help` first.

```bash
knotrel-server cluster exclude n2 --dry-run
```

```text
dry_run: true
node: n2
leases_to_revoke: 7587887471342297637
next: nothing was written
```

### Adding a node

```bash
knotrel-server cluster provision n4 --password-file /secure/n4-etcd-password \\
  --public-key <public_key printed above> --dry-run
# a comment

knotrel-server cluster provision n4 --password-file /secure/n4-etcd-password
```

Then `etcdctl snapshot save` it.

1. Step:

   ```bash
   NODES="--node n1=<n1 public key>"
   knotrel-server cluster upgrade-layout prepare $NODES --yes
   ```
"""


class Reading(unittest.TestCase):
    def test_examples(self):
        ex = l8.examples(GUIDE)
        self.assertEqual([e["section"] for e in ex],
                         ["`exclude <node>`", "Adding a node", "Adding a node"])
        self.assertEqual(ex[0]["commands"], ["knotrel-server cluster exclude n2 --dry-run"])
        self.assertIn("leases_to_revoke: 7587887471342297637", ex[0]["output"])
        self.assertEqual(ex[1]["commands"][0], "knotrel-server cluster provision n4 --password-file "
                         "/secure/n4-etcd-password --public-key <public_key printed above> --dry-run")
        self.assertEqual(len(ex[1]["commands"]), 2)
        self.assertIsNone(ex[1]["output"])
        self.assertEqual(ex[2]["commands"][0], 'NODES="--node n1=<n1 public key>"')

    def test_prose_commands(self):
        self.assertEqual(l8.prose_commands(GUIDE), ["knotrel-server cluster help",
                                                    "etcdctl snapshot save"])


class Values(unittest.TestCase):
    def test_lists_compare_as_sets(self):
        shown = "held_under_key: g_a=n3,g_b=n2\nrevoked: true"
        self.assertTrue(l8.compare(shown, "held_under_key: g_b=n2,g_a=n3\nrevoked: true")["ok"])
        bad = l8.compare(shown, "held_under_key: g_b=n2\nrevoked: true")
        self.assertEqual(bad["problems"], ["held_under_key: printed 'g_b=n2', guide 'g_a=n3,g_b=n2'"])


class Substitutions(unittest.TestCase):
    def test_substitute_and_record(self):
        used = set()
        out = l8.substitute("provision n4 --password-file /secure/x --public-key <public_key printed above>",
                            {"secure_dir": "/run/s/", "printed_public_key": "ab"}, used)
        self.assertEqual(out, "provision n4 --password-file /run/s/x --public-key ab")
        self.assertEqual(used, {"/secure/", "<public_key printed above>"})

    def test_unknown_value_left_in_place(self):
        used = set()
        self.assertIn("<digest>", l8.substitute("run --backup-digest <digest>", {}, used))
        self.assertEqual(used, set())

    def test_leftovers(self):
        self.assertEqual(l8.leftovers("run --backup-digest <digest>", []), ["<digest>"])
        self.assertEqual(l8.leftovers("prepare $NODES --yes", ["NODES"]), [])
        self.assertEqual(l8.leftovers("prepare $NODES $OTHER", ["NODES"]), ["$OTHER"])
        self.assertEqual(l8.leftovers("cat a > b", []), [])

    def test_every_guide_text_is_distinct(self):
        texts = [g for g, _ in l8.SUBSTITUTIONS]
        self.assertEqual(len(texts), len(set(texts)))


class Manifest(unittest.TestCase):
    def test_match_and_changes(self):
        found = [{"section": s, "commands": ["c"] * n} for s, n in l8.MANIFEST]
        self.assertEqual(l8.manifest_problems(found), [])
        added = found + [{"section": "Rotating a key", "commands": ["c"]}]
        self.assertIn("25 examples in the guide, 24 in the tool", l8.manifest_problems(added))
        longer = [dict(e) for e in found]
        longer[12] = {"section": "Adding a node", "commands": ["c"] * 4}
        self.assertEqual(len(l8.manifest_problems(longer)), 1)


class Compare(unittest.TestCase):
    SHOWN = "dry_run: true\nnode: n2\nleases_to_revoke: 1\nwait_ms: 10100\nnext: nothing was written"

    def test_values_aside(self):
        printed = "dry_run: true\nnode: n2\nleases_to_revoke: 99\nwait_ms: 10100\nnext: nothing was written\nrole_to_revoke: r\n"
        c = l8.compare(self.SHOWN, printed)
        self.assertTrue(c["ok"], c)
        self.assertEqual(c["extra_lines"], ["role_to_revoke"])

    def test_fixed_value_differs_or_line_missing(self):
        c = l8.compare(self.SHOWN, "dry_run: true\nnode: n2\nleases_to_revoke: 1\nwait_ms: 10000\n")
        self.assertFalse(c["ok"])
        self.assertIn("next: not printed", c["problems"])
        self.assertTrue(any(p.startswith("wait_ms: printed") for p in c["problems"]))


if __name__ == "__main__":
    unittest.main()
