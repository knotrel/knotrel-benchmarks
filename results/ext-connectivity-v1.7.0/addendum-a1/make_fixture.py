"""Synthetic campaign for the A1 equivalence check (no measurement), written with the analyzer
test fixture and accepted by the frozen analyzer. Usage: make_fixture.py REPO OUT_DIR."""
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1] + "/scripts/tests"); sys.path.insert(0, sys.argv[1] + "/scripts")
import test_xcomp_analyze as t
root = Path(sys.argv[2]); fx = t.Fixture(root)
G1 = ["K-CF-D", "PG-CTE", "N4J-CY"]
def g1(name, dataset, stages, cls="Q+s", count=5000):
    obs = []
    for r in range(1, 7):
        for arm, sc in (("K-CF-D", 1.0), ("PG-CTE", 3.0 + 0.1 * r), ("N4J-CY", 1.5 + 0.05 * (r % 2))):
            o = {"arm": arm, "round": r, "scale": sc, "stages": stages, "cls": cls, "count": count}
            if arm == "PG-CTE" and r == 2:
                o["client_limited"] = ["M1"]
            if arm == "N4J-CY" and r == 6:
                obs.append({"arm": arm, "round": r, "attempt": 0, "status": "INVALID", "reasons": ["external CPU"]})
                o["attempt"] = 1
            obs.append(o)
    fx.window(name, "G1", dataset, G1, t.G1_ORDER, obs, runner_form=True)
g1("f-g1-hub", "hub-1000000", ["R1", "U-B16", "U-bridge", "M1"])
g1("f-g1-hub100k", "hub-100000", ["R1", "M1", "M2"])
g1("f-g1-r-amazon", "snap-amazon", ["R1", "M1"], cls="Q-br", count=150)
fx.window("g2", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"], t.order_for("PG-CTE-U", "K-CF-M"),
          t.two_arm("PG-CTE-U", "K-CF-M", 2.0, x={"stages": ["U-B16", "U-bridge"]}, y={"stages": ["U-B16", "U-bridge"]}))
fx.window("g1-over", "G1", "sparse-d4-1000000", G1, t.G1_ORDER,
          [{"arm": a, "round": r, "scale": 1 + r * 0.1} for r in range(1, 7) for a in G1], status="OVER_MAXIMUM", runner_form=True)
