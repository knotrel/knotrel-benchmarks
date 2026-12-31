"""Unit tests of the #15 window runner (``run_xcomp_window.py``): schedules, retention, the PG-BFS
stage order, the host lock and resource accounting. No product is started."""
import hashlib
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_xcomp_window as rw  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


class ScheduleTests(unittest.TestCase):
    def test_g1_is_a_williams_design(self):
        arms = ["K-CF-D", "PG-CTE", "N4J-CY"]
        order = rw.g1_order(arms, 1518)
        self.assertEqual(order, rw.g1_order(arms, 1518))
        self.assertEqual(sorted(map(tuple, order)), sorted(itertools.permutations(arms)))
        for arm in arms:
            self.assertEqual(Counter(p.index(arm) for p in order), Counter({0: 2, 1: 2, 2: 2}))
        adjacent = Counter((p[i], p[i + 1]) for p in order for i in range(2))
        self.assertEqual(set(adjacent.values()), {2})
        self.assertEqual(len(adjacent), 6)

    def test_g1_schedule_rounds_and_positions(self):
        s = rw.schedule("G1", ["A", "B", "C"], 6, 7)
        self.assertEqual(len(s), 18)
        self.assertEqual([o["position"] for o in s[:3]], [0, 1, 2])
        for r in range(6):
            self.assertEqual(sorted(o["arm"] for o in s if o["round"] == r), ["A", "B", "C"])
        with self.assertRaises(ValueError):
            rw.schedule("G1", ["A", "B"], 6, 7)

    def test_two_arm_blocks_are_abba_then_baab(self):
        seq = [x[0] for x in rw.abba_order(["A", "B"], 2, 3)]
        a, b = seq[0], seq[1]
        self.assertEqual(seq, [a, b, b, a, b, a, a, b])
        s = rw.schedule("G2", ["A", "B"], 8, 3)
        for r in range(4):
            self.assertEqual(sorted(o["arm"] for o in s if o["round"] == r), ["A", "B"])
        with self.assertRaises(ValueError):
            rw.schedule("K", ["A", "B"], 6, 3)

    def test_import_rotation(self):
        systems = list("abcdefg")
        self.assertEqual(rw.import_order(systems, 0), systems)
        self.assertEqual(rw.import_order(systems, 2)[0], "c")
        self.assertEqual(rw.import_order(systems, 9)[0], "c")

    def test_retention_has_no_sampling_option(self):
        """Approved condition 7: raw records are all kept; 'plan' (one round in four) is refused."""
        self.assertEqual(rw.RETENTIONS, ("all", "all-uncompressed"))
        self.assertFalse(hasattr(rw, "retained"))

    def test_g3_bounds_main_then_sensitivity(self):
        """Approved condition 1: 1 s decides; 250 ms and the literal rule are always computed."""
        self.assertEqual(rw.g3_bounds([12.0, 191.5, 40.0]), [("main", 1000.0), ("250ms", 250.0), ("literal", 191.5)])
        self.assertEqual(rw.g3_bounds([]), [("main", 1000.0), ("250ms", 250.0), ("literal", 0.0)])

    def test_pg_bfs_stages_alternate_by_round(self):
        plan = {"stages": [
            {"name": "R1", "trace_stage": "R1", "mode": "closed"},
            {"name": "R1-P2", "trace_stage": "R1", "mode": "closed", "query": "p2"},
            {"name": "U-B1", "trace_stage": "U-B1", "mode": "cycle"},
            {"name": "M1", "trace_stage": "M1", "mode": "open"},
            {"name": "M1-P2", "trace_stage": "M1", "mode": "open", "query": "p2"}]}
        names = lambda r: [s["name"] for s in rw.arm_plan(plan, "PG-CTE", r)["stages"]]  # noqa: E731
        self.assertEqual(names(0), ["R1", "R1-P2", "U-B1", "M1", "M1-P2"])  # round 1: P1 first
        self.assertEqual(names(1), ["R1-P2", "R1", "U-B1", "M1-P2", "M1"])  # round 2: P2 first
        self.assertEqual([s["name"] for s in rw.arm_plan(plan, "K-CF-D", 1)["stages"]],
                         [s["name"] for s in plan["stages"]])


class SpecTests(unittest.TestCase):
    def spec(self, **kw):
        base = {"window": "g1-sparse-d4-100k-w1", "block": "G1", "dataset": "sparse-d4-100000",
                "arms": ["K-CF-D", "PG-CTE", "N4J-CY"], "rounds": 6, "seed": 1518,
                "plans": {"K-CF-D": "p.json", "PG-CTE": "p.json", "N4J-CY": "p.json"}}
        base.update(kw)
        return base

    def test_valid_spec_passes(self):
        self.assertEqual(rw.validate_spec(self.spec())["block"], "G1")

    def test_names_arms_and_numbers_are_validated(self):
        for bad in ({"window": "../x"}, {"dataset": "-rf"}, {"block": "G9"}, {"arms": ["K-CF-D", "X"]},
                    {"rounds": "6"}, {"retention": "none"}, {"stale_bound_ms": "1s"}, {"dispatch_qos": "max"},
                    {"plans": {"K-CF-D": "p.json"}}):
            with self.assertRaises(SystemExit, msg=str(bad)):
                rw.validate_spec(self.spec(**bad))


class DispatchQosTests(unittest.TestCase):
    def test_every_arm_gets_the_same_dispatcher_option(self):
        p = rw.Products(rw.default_tools(), Path("/tmp"), dispatch_qos="user-initiated")
        self.assertEqual(p.load_options(), ["--dispatch-qos", "user-initiated"])
        self.assertEqual(rw.Products(rw.default_tools(), Path("/tmp")).load_options(), ["--dispatch-qos", "default"])
        with self.assertRaises(ValueError):
            rw.Products(rw.default_tools(), Path("/tmp"), dispatch_qos="realtime")


class HostAnonymousTests(unittest.TestCase):
    TEXT = ("Mach Virtual Memory Statistics: (page size of 16384 bytes)\n"
            "File-backed pages:                        300.\n"
            "Anonymous pages:                          200.\n"
            "Pages occupied by compressor:              50.\n")

    def test_vm_stat_gives_anonymous_with_the_compressor_and_file_cache(self):
        self.assertEqual(rw.vm_stat_bytes(self.TEXT), {"file_backed": 300 * 16384, "anonymous": 250 * 16384})
        self.assertEqual(rw.vm_stat_bytes("nothing"), {"file_backed": None, "anonymous": None})

    def test_idle_baseline_is_the_median_with_its_range(self):
        xs = iter([10, 30, 20, 40, 50])
        b = rw.idle_baseline(seconds=2.5, interval=0.5, read=lambda: next(xs), sleep=lambda _: None)
        self.assertEqual((b["median"], b["min"], b["max"], len(b["samples"])), (30, 10, 50, 5))
        self.assertIsNone(rw.idle_baseline(seconds=1, interval=0.5, read=lambda: None, sleep=lambda _: None)["median"])

    def test_increase_is_over_the_baseline_and_drift_is_after_minus_before(self):
        procs = {"1": {"role": "knotrel", "footprint": 100, "rss": 100, "cpu_ns": 0, "written": 0}}
        smp = [{"t": float(t), "procs": procs, "file_backed": 0, "host_anon": 1000 + 10 * t, "pg_shared": None}
               for t in range(20)]
        self.assertEqual(rw.host_increase(smp[-5:], 1000), 170)
        self.assertIsNone(rw.host_increase(smp, None))
        res = rw.resources(smp, {"R16": (0.0, 19.0)}, False, {}, [], {"median": 1000}, {"median": 1040})
        self.assertEqual(res["stages"]["R16"]["host_anon_increase_steady_bytes"], 140)  # last 10 s: t = 9..19
        self.assertEqual(res["observation"]["host_anon_increase_peak_bytes"], 190)
        self.assertEqual(res["host_anonymous"]["drift_bytes"], 40)
        with_load = [dict(x, procs=dict(procs, **{"2": {"role": "load", "footprint": 30, "rss": 30, "cpu_ns": 0,
                                                         "written": 0}})) for x in smp]
        self.assertEqual(rw.host_increase(with_load[-5:], 1000), 140)  # the load tool is not the stack
        old = rw.resources(smp, {"R16": (0.0, 19.0)}, False, {}, [])
        self.assertIsNone(old["stages"]["R16"]["host_anon_increase_steady_bytes"])


class HostLockTests(unittest.TestCase):
    def test_lock_is_exclusive_and_released(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "lock"
            with rw.HostLock("test", "w1", path):
                self.assertTrue((path / "owner.json").exists())
                with self.assertRaises(rw.Stop) as cm:
                    with rw.HostLock("other", "w2", path):
                        pass
                self.assertEqual(cm.exception.status, "NOT_STARTED")
            self.assertFalse(path.exists())

    def test_stale_lock_is_reported_and_never_removed(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "lock"
            path.mkdir()
            gone = subprocess.Popen([sys.executable, "-c", "pass"])
            gone.wait()
            (path / "owner.json").write_text(json.dumps({"pid": gone.pid, "campaign": "x"}))
            with self.assertRaises(rw.Stop) as cm:
                with rw.HostLock("test", "w", path):
                    pass
            self.assertIn("STALE", cm.exception.reason)
            self.assertTrue((path / "owner.json").exists())

    def test_foreign_lock_is_not_released_on_exit(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "lock"
            lock = rw.HostLock("test", "w", path)
            lock.__enter__()
            (path / "owner.json").write_text(json.dumps({"pid": os.getppid()}))
            lock.__exit__(None, None, None)
            self.assertTrue(path.exists())


def sample(t, load_cpu, stack_cpu, fp, rss, written=0, fb=0, shared=0, extra=None):
    procs = {"1": {"role": "postgres", "cpu_ns": stack_cpu, "footprint": fp, "rss": rss, "written": written},
             "9": {"role": "load", "cpu_ns": load_cpu, "footprint": 1, "rss": 50, "written": 0}}
    procs.update(extra or {})
    return {"t": t, "procs": procs, "file_backed": fb, "pg_shared": shared}


class ResourceTests(unittest.TestCase):
    def test_stage_figures_and_client_limit(self):
        samples = [sample(100 + i * 0.2, int(i * 0.2 * 2e9), int(i * 0.2 * 1e9), 1000 + i, 2000, written=i * 10,
                          fb=i * 100, shared=500) for i in range(101)]
        res = rw.resources(samples, {"M1": (100.0, 120.0)}, pg=True, lateness_p99_us={"M1": 10.0},
                           open_stages=["M1"])
        st = res["stages"]["M1"]
        self.assertAlmostEqual(st["stack_cores_mean"], 1.0, places=6)
        self.assertAlmostEqual(st["load_cores_mean"], 2.0, places=6)
        self.assertTrue(st["client_limited"])
        self.assertEqual(st["stack_disk_written_bytes"], 1000)
        self.assertEqual(st["file_cache_delta_bytes"], 10000)
        # steady = median over the last 10 s (samples 50..100): footprint 1075, plus shared once.
        self.assertEqual(st["stack_total_steady_bytes"], 1075 + 500)
        self.assertEqual(st["stack_rss_steady_bytes"], 2000)
        self.assertEqual(res["observation"]["stack_total_peak_bytes"], 1100 + 500)
        self.assertFalse(res["observation"]["exceeds_budget"])

    def test_lateness_limit_and_budget(self):
        samples = [sample(i * 0.2, 0, int(i * 1e8), 7 * 10**9, 1) for i in range(20)]
        res = rw.resources(samples, {"M2": (0.0, 4.0), "R1": (0.0, 4.0)}, pg=False,
                           lateness_p99_us={"M2": 5000, "R1": 5000}, open_stages=["M2"])
        self.assertTrue(res["stages"]["M2"]["client_limited"])
        self.assertFalse(res["stages"]["R1"]["client_limited"])  # closed loop: lateness not applicable
        self.assertTrue(res["observation"]["exceeds_budget"])

    def test_exited_backend_does_not_make_cpu_negative(self):
        a = sample(0.0, 0, 0, 1, 1, extra={"5": {"role": "postgres", "cpu_ns": 9 * 10**9, "footprint": 1, "rss": 1,
                                                  "written": 0}})
        b = sample(1.0, 0, 10**9, 1, 1)
        res = rw.resources([a, b], {"R1": (0.0, 1.0)}, pg=False, lateness_p99_us={}, open_stages=[])
        self.assertAlmostEqual(res["stages"]["R1"]["stack_cpu_s"], 1.0)

    def test_backends_that_start_and_exit_inside_a_stage_keep_their_cpu(self):
        """Regression (S0, PG-CTE at 1M): backends replaced during a stage. Differencing the first and
        last samples saw only process 1 (0.003 cores); per-interval increments count every backend."""
        def be(cpu):
            return {"role": "postgres", "cpu_ns": cpu, "footprint": 1, "rss": 1, "written": cpu // 10**6}
        g = 10**9
        samples = [
            sample(0.0, 0, 0, 1, 1, extra={"5": be(2 * g)}),           # 5 already ran 2 s before the stage
            sample(1.0, 0, 0, 1, 1, extra={"5": be(3 * g), "6": be(g // 2)}),  # 6 born inside: 0.5 s
            sample(2.0, 0, 0, 1, 1, extra={"6": be(g)}),                # 5 exited after its last sample
            sample(3.0, 0, 0, 1, 1, extra={"6": be(2 * g // 10)}),     # PID 6 reused: restarts at 0.2 s
        ]
        st = rw.resources(samples, {"R16": (0.0, 3.0)}, pg=True, lateness_p99_us={}, open_stages=[])["stages"]["R16"]
        # 5: +1 s; 6: 0.5 + 0.5 s; reused 6: 0.2 s. Total 2.2 s over 3 s.
        self.assertAlmostEqual(st["stack_cpu_s"], 2.2)
        self.assertAlmostEqual(st["stack_cores_mean"], 2.2 / 3)
        self.assertEqual(st["stack_disk_written_bytes"], 1000 + 500 + 500 + 200)

    def test_counter_increase_ignores_samples_outside_the_range(self):
        samples = [sample(float(i), 0, i * 10**9, 1, 1) for i in range(5)]
        self.assertEqual(rw.counter_increase(samples, 1, 3, "cpu_ns", lambda p: p["role"] != "load"), 2 * 10**9)

    def test_pg_total_counts_the_shared_segment_once(self):
        """S0 finding 5: each backend's footprint includes the shared pages it touched."""
        def be(fp, sh):
            return {"role": "postgres", "cpu_ns": 0, "footprint": fp, "rss": fp, "written": 0, "shared_resident": sh}
        smp = {"t": 0.0, "pg_shared": 2000, "file_backed": 0,
               "procs": {"1": be(300, 100), "2": be(500, 400), "3": be(50, 0),
                         "9": {"role": "load", "cpu_ns": 0, "footprint": 7, "rss": 7, "written": 0}}}
        total, fp, _ = rw.stack_total(smp, pg=True)
        self.assertEqual(fp, 850)
        self.assertEqual(total, (300 - 100) + (500 - 400) + 50 + 400)  # private parts + segment once
        self.assertEqual(rw.stack_total_upper(smp, pg=True), 850 + 2000)
        del smp["procs"]["3"]["shared_resident"]  # incomplete segment data: fall back to the upper bound
        self.assertEqual(rw.stack_total(smp, pg=True)[0], 850 + 2000)

    def test_budget_status_unresolved_until_the_pg_method_is_validated(self):
        """Approved condition 4: no EXCEEDS and no compliance from an unvalidated PG upper bound."""
        g = 10**9
        self.assertEqual(rw.budget_status(4 * g, 9 * g, pg=True, validated=False), "UNRESOLVED")
        self.assertEqual(rw.budget_status(7 * g, 9 * g, pg=True, validated=False), "UNRESOLVED")
        self.assertEqual(rw.budget_status(4 * g, 5 * g, pg=True, validated=False), "WITHIN")
        self.assertEqual(rw.budget_status(7 * g, 9 * g, pg=True, validated=True), "EXCEEDS")
        self.assertEqual(rw.budget_status(7 * g, 7 * g, pg=False), "EXCEEDS")
        self.assertFalse(rw.PG_MEMORY_METHOD_VALIDATED)
        smp = [sample(i * 0.2, 0, 0, 7 * g, 1, shared=2 * g) for i in range(10)]
        obs = rw.resources(smp, {}, pg=True, lateness_p99_us={}, open_stages=[])["observation"]
        self.assertEqual(obs["budget_status"], "UNRESOLVED")
        self.assertIsNone(obs["exceeds_budget"])

    @unittest.skipUnless(shutil.which("zstd"), "zstd not installed")
    def test_compress_records_keeps_every_byte(self):
        with tempfile.TemporaryDirectory() as d:
            load = Path(d)
            data = {f"S{i}.rec": os.urandom(5000) + b"x" * 100000 for i in range(3)}
            for name, b in data.items():
                (load / name).write_bytes(b)
            out = rw.compress_records(load)
            self.assertEqual(sorted(out["compressed"]), sorted(data))
            self.assertFalse(list(load.glob("*.rec")))
            sums = dict(reversed(ln.split("  ")) for ln in (load / "records.sha256").read_text().splitlines())
            for name, b in data.items():
                back = subprocess.run(["zstd", "-dc", str(load / (name + ".zst"))], capture_output=True).stdout
                self.assertEqual(back, b)
                self.assertEqual(sums[name], hashlib.sha256(b).hexdigest())

    @unittest.skipUnless(shutil.which("zstd"), "zstd not installed")
    def test_compress_records_includes_the_final_edge_export(self):
        with tempfile.TemporaryDirectory() as d:
            load = Path(d)
            edges = "".join(f"{i},{i + 1}\n" for i in range(20000)).encode()
            (load / "final-edges.csv").write_bytes(edges)
            (load / "M1.rec").write_bytes(b"r" * 1000)
            (load / "final-sample-answers.jsonl").write_bytes(b"{}\n")  # small, not compressed
            out = rw.compress_records(load)
            self.assertEqual(out["compressed"], ["M1.rec", "final-edges.csv"])
            self.assertFalse((load / "final-edges.csv").exists())
            self.assertTrue((load / "final-sample-answers.jsonl").exists())
            sums = dict(reversed(ln.split("  ")) for ln in (load / "records.sha256").read_text().splitlines())
            self.assertEqual(sums["final-edges.csv"], hashlib.sha256(edges).hexdigest())
            back = subprocess.run(["zstd", "-dc", str(load / "final-edges.csv.zst")], capture_output=True).stdout
            self.assertEqual(back, edges)

    @unittest.skipUnless(shutil.which("zstd"), "zstd not installed")
    def test_compress_records_keeps_a_file_whose_round_trip_fails(self):
        with tempfile.TemporaryDirectory() as d:
            load = Path(d)
            (load / "final-edges.csv").write_bytes(b"1,2\n")
            fake = load / "zstd-broken"
            fake.write_text("#!/bin/sh\nexit 1\n")
            fake.chmod(0o755)
            out = rw.compress_records(load, zstd=str(fake))
            self.assertEqual(out["kept_uncompressed"], ["final-edges.csv"])
            self.assertEqual((load / "final-edges.csv").read_bytes(), b"1,2\n")
            self.assertFalse((load / "final-edges.csv.zst").exists())

    def test_final_check_runs_before_compression(self):
        # The final check reads final-edges.csv; compression happens only after every check passed.
        import inspect
        src = inspect.getsource(rw.checks)
        self.assertLess(src.index('"final-edges.csv"'), src.index("compress_records(load)"))

    def test_short_stage_is_flagged(self):
        res = rw.resources([sample(0.0, 0, 0, 1, 1)], {"R1": (0.0, 1.0)}, pg=False, lateness_p99_us={},
                           open_stages=[])
        self.assertTrue(res["stages"]["R1"]["insufficient_samples"])

    @unittest.skipUnless(sys.platform == "darwin", "proc_pidinfo is macOS only")
    def test_regions_find_a_shared_mapping_and_its_resident_pages(self):
        import ctypes
        import mmap
        size = 64 * rw.PAGE_BYTES
        m = mmap.mmap(-1, size, flags=mmap.MAP_SHARED | mmap.MAP_ANONYMOUS)
        try:
            for off in range(0, 16 * rw.PAGE_BYTES, rw.PAGE_BYTES):
                m[off] = 1  # touch 16 pages
            buf = (ctypes.c_char * size).from_buffer(m)
            addr = ctypes.addressof(buf)
            regions = rw.Regions()
            r = regions.at(os.getpid(), addr)
            self.assertIsNotNone(r)
            self.assertLessEqual(r.address, addr)
            self.assertGreaterEqual(r.address + r.size, addr + size)
            if r.address == addr:
                self.assertGreaterEqual(regions.resident_in(os.getpid(), addr), 16 * rw.PAGE_BYTES)
            del buf
        finally:
            m.close()

    @unittest.skipUnless(sys.platform == "darwin", "proc_pid_rusage is macOS only")
    def test_rusage_reads_this_process(self):
        r = rw.Rusage().read(os.getpid())
        self.assertGreater(r["cpu_ns"], 0)
        self.assertGreater(r["rss"], 0)


class RealDatasetOracleTests(unittest.TestCase):
    """r4: the oracle reads a real-world graph from its files, so it gets ``--dataset``."""

    def test_oracle_dataset_only_for_real_graphs(self):
        with tempfile.TemporaryDirectory() as tmp:
            camp = Path(tmp)
            for name, topo in (("snap-x", "real"), ("hub-100000", "hub")):
                d = camp / "datasets" / name
                d.mkdir(parents=True)
                (d / "dataset.json").write_text(json.dumps({"topology": topo}))
            real = rw.Observation(camp, camp / "o", "K-CF-D", "snap-x", 1, {})
            gen = rw.Observation(camp, camp / "o", "K-CF-D", "hub-100000", 1, {})
            self.assertEqual(real.oracle_dataset, ["--dataset", str(camp / "datasets" / "snap-x")])
            self.assertEqual(gen.oracle_dataset, [])



class PairingPreflightTests(unittest.TestCase):
    """Addendum A4: a formal window whose schedule cannot give the required paired rounds is
    refused before it starts."""

    REPO = Path(__file__).resolve().parents[2]

    def spec(self, block, arms, rounds, formal=True):
        return {"window": "w", "block": block, "arms": arms, "rounds": rounds, "seed": 7, "formal": formal}

    def test_requirement_equals_the_analyzer(self):
        import analyze_xcomp as ax
        for block, n in rw.PAIRS_REQUIRED.items():
            self.assertEqual(ax.PLANNED_ROUNDS[block], n)

    def test_four_quartets_pass(self):
        for block, arms in (("K", ["K-CF-D", "K-BFS-D"]), ("G2", ["K-CF-M", "PG-CTE-U"]),
                            ("G3", ["PGK-F", "N4J-GDS"])):
            r = rw.pairing_preflight(self.spec(block, arms, 16))
            self.assertTrue(r["ok"], r)
            self.assertEqual((r["observations"], r["paired_rounds"]), (16, 8))
            self.assertAlmostEqual(r["coverage"], 0.992188)

    def test_two_quartets_and_one_quartet_fail(self):
        r = rw.pairing_preflight(self.spec("K", ["K-CF-D", "K-BFS-D"], 8))
        self.assertFalse(r["ok"])
        self.assertEqual((r["paired_rounds"], r["coverage"]), (4, 0.875))
        r = rw.pairing_preflight(self.spec("G3", ["PGK-F", "N4J-GDS"], 4))
        self.assertFalse(r["ok"])
        self.assertEqual(r["paired_rounds"], 2)

    def test_g1_six_rounds_pass(self):
        r = rw.pairing_preflight(self.spec("G1", ["K-CF-D", "PG-CTE", "N4J-CY"], 6))
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["paired_rounds"], 6)

    def test_unpaired_or_nonformal_windows_are_not_checked(self):
        self.assertFalse(rw.pairing_preflight(self.spec("K", ["K-CF-D", "K-BFS-D"], 8, formal=False))["checked"])
        self.assertFalse(rw.pairing_preflight({"window": "i", "block": "I", "formal": True})["checked"])

    def test_a_refused_schedule_is_a_failure(self):
        r = rw.pairing_preflight(self.spec("K", ["K-CF-D", "K-BFS-D"], 6))
        self.assertFalse(r["ok"])
        self.assertIn("schedule refused", r["problem"])

    def test_window_refuses_before_creating_its_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            camp = Path(tmp)
            spec = json.loads((self.REPO / "results/ext-connectivity-v1.7.0/freeze-prep/specs/"
                               "f-k-ring-100000.json").read_text())
            with self.assertRaises(SystemExit) as e:
                rw.window(None, camp, spec)
            self.assertIn("refused before it starts", str(e.exception))
            self.assertFalse((camp / "windows").exists())

    def test_addendum_specs_pass_and_are_reproducible(self):
        a4 = self.REPO / "results/ext-connectivity-v1.7.0/addendum-a4"
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, "-I", str(a4 / "make_specs.py"), str(self.REPO), tmp], check=True,
                           capture_output=True)
            for f in sorted((Path(tmp) / "specs").iterdir()):
                self.assertEqual(f.read_bytes(), (a4 / "specs" / f.name).read_bytes(), f.name)
            self.assertEqual((Path(tmp) / "ORDER-A4.json").read_bytes(), (a4 / "ORDER-A4.json").read_bytes())
            self.assertEqual((Path(tmp) / "SPECS-A4.sha256").read_bytes(), (a4 / "SPECS-A4.sha256").read_bytes())
        for f in sorted((a4 / "specs").glob("f-*.json")):
            self.assertTrue(rw.pairing_preflight(json.loads(f.read_text()))["ok"], f.name)


class BlockIDiskThresholdTests(unittest.TestCase):
    """1.9.0 plan: every block starts at 23 GB free and stops below 20 GB."""

    def test_thresholds(self):
        self.assertEqual(rw.min_disk_gb({"block": "I"}), 23.0)
        for block in ("G1", "K", "G2", "G3", "SMOKE"):
            self.assertEqual(rw.min_disk_gb({"block": block}), 23.0)
        self.assertEqual(rw.FLOOR_DISK_GB, 20.0)

    def test_the_window_passes_the_threshold_to_the_preflight(self):
        source = Path(rw.__file__).read_text()
        self.assertIn('f"--min-disk-gb={min_disk_gb(spec)}"', source)
        self.assertNotIn('f"--min-disk-gb={MIN_DISK_GB}"', source)


class BlockIAddendumA6Tests(unittest.TestCase):
    """Addendum A6: PGK-F's import limit in block I only, and block I in the A2 repeat check."""

    def products(self):
        return rw.Products(rw.Tools(Path("/nonexistent"), Path("/nonexistent/xcomp")), Path("/nonexistent"))

    def test_pgk_f_gets_the_import_limit_only_where_its_image_needs_it(self):
        p = self.products()
        limit = "KNOTREL_MAX_IMPORT_BODY_BYTES"
        for ds in ("sparse-d4-1000000", "hub-1000000"):
            self.assertEqual(p.knotrel_env("PGK-F", None, ds)[limit], "419430400")
        for ds in ("sparse-d4-10000", "sparse-d4-100000", "sparse-d16-100000", "ring-100000", "hub-100000",
                   "fragmented-100000", None):
            self.assertNotIn(limit, p.knotrel_env("PGK-F", None, ds))
        for arm in ("K-CF-D", "K-CF-M", "K-BFS-D"):
            self.assertNotIn(limit, p.knotrel_env(arm, None, "hub-1000000"))
        self.assertEqual(p.knotrel_env("PGK-F", None, "hub-1000000")["KNOTREL_MODE"], "source_managed")

    def test_the_limit_covers_every_image_over_the_default_with_its_margin(self):
        rows = [json.loads(ln) for ln in (REPO / "results/ext-connectivity-v1.7.0/addendum-a6/IMAGE-SIZES.jsonl")
                .read_text().splitlines()]
        default, value, maximum = 64 * 2**20, 419430400, 512 * 2**20
        over = {r["dataset"] for r in rows if r["body_bytes_max"] > default}
        self.assertEqual(over, set(rw.IMPORT_LIMIT_DATASETS))
        self.assertGreaterEqual(value, 1.5 * max(r["body_bytes_max"] for r in rows))
        self.assertLessEqual(value, maximum)

    def test_block_i_units_pass_their_dataset_to_knotrel(self):
        source = Path(rw.__file__).read_text()
        body = source[source.index("    def import_unit("):source.index("    def edges_held(")]
        self.assertEqual(body.count("knotrel_start("), 4)
        self.assertEqual(body.count("import_dataset=dataset.name"), 4)
        self.assertNotIn("import_dataset", source[:source.index("    def import_unit(")]
                         .split("    def knotrel_start(")[1].split("    def ")[1])

    def test_block_i_unit_cost(self):
        spec = {"block": "I"}
        self.assertEqual(rw.unit_cost(spec, {}, {"arm": "PGK-F", "round": 1}), rw.BLOCK_I_UNIT_S)
        self.assertEqual(rw.BLOCK_I_UNIT_S, 60.0)
        plan = {"stages": [{"duration_s": 30}, {"duration_s": 12}]}
        self.assertEqual(rw.unit_cost({"block": "K"}, {"K-CF-D": plan}, {"arm": "K-CF-D", "round": 1}), 42.0)

    def test_a_late_block_i_repeat_fits_and_an_early_one_does_not(self):
        cost = rw.BLOCK_I_UNIT_S
        late = rw.repeat_decision(20 * 60, 75 * 60, cost, [])
        self.assertTrue(late["run"])
        self.assertEqual(late["needed_s"], cost + rw.OBS_ALLOWANCE_S + rw.CLOSE_ALLOWANCE_S + rw.REPEAT_MARGIN_S)
        self.assertEqual(late["needed_s"], 390.0)  # ADDENDUM-A6.md: no ordinary unit left
        self.assertEqual(rw.repeat_decision(20 * 60, 75 * 60, cost, [cost])["needed_s"], 570.0)  # one left: +180 s
        early = rw.repeat_decision(5 * 60, 75 * 60, cost, [cost] * 50)
        self.assertFalse(early["run"])

    def test_the_repeat_loop_no_longer_exempts_block_i(self):
        source = Path(rw.__file__).read_text()
        self.assertNotIn('if o["attempt"] and spec["block"] != "I":', source)
        self.assertIn("return unit_cost(spec, plans, u)", source)


class BlockIAddendumA7Tests(unittest.TestCase):
    """Addendum A7 (approved 2026-12-22): the product's request time limit for PGK-F's 1M imports, and a feeder
    readiness check that needs Knotrel's barrier."""

    def products(self):
        return rw.Products(rw.Tools(Path("/nonexistent"), Path("/nonexistent/xcomp")), Path("/nonexistent"))

    def test_request_limit_is_the_default_only_for_pgk_f_1m_block_i_units(self):
        p = self.products()
        for ds in ("sparse-d4-1000000", "hub-1000000"):
            self.assertEqual(p.knotrel_env("PGK-F", None, ds)["KNOTREL_REQUEST_TIMEOUT_MS"], "30000")
        for ds in ("sparse-d4-100000", "hub-100000", "sparse-d16-100000", None):
            self.assertEqual(p.knotrel_env("PGK-F", None, ds)["KNOTREL_REQUEST_TIMEOUT_MS"], "2000")
        for arm in ("K-CF-D", "K-CF-M", "K-BFS-D"):
            self.assertEqual(p.knotrel_env(arm, None, "hub-1000000")["KNOTREL_REQUEST_TIMEOUT_MS"], "2000")

    def test_feeder_synced_needs_the_barrier(self):
        ok = {"edge_count": 4, "source_position": "pg1;x", "sync_status": "ready"}
        self.assertTrue(rw.feeder_synced(ok, 4))
        # The retest of 2026-12-22: a timed-out import completed in Knotrel, the feeder never caught up.
        self.assertFalse(rw.feeder_synced(dict(ok, sync_status="catching_up"), 4))
        self.assertFalse(rw.feeder_synced(dict(ok, sync_status=None), 4))
        self.assertFalse(rw.feeder_synced(dict(ok, edge_count=3), 4))
        self.assertFalse(rw.feeder_synced(dict(ok, source_position=""), 4))
        self.assertFalse(rw.feeder_synced(None, 4))

    def test_the_addenda_approve_the_last_1_7_0_runner_and_the_import_configuration(self):
        import xcomp_freeze_record as fr
        camp = REPO / "results/ext-connectivity-v1.7.0"
        addenda = json.loads((camp / "FREEZE-ADDENDA.json").read_text())
        record_sha = hashlib.sha256((camp / "FREEZE.json").read_bytes()).hexdigest()
        self.assertEqual(fr.check_addenda(addenda, record_sha), [])
        self.assertEqual(addenda["addenda"][-1]["id"], "A7")
        runner = "scripts/run_xcomp_window.py"
        first = next(e for e in addenda["addenda"] if runner in e.get("files", {}))
        final, applied = fr.addenda_chain(first["files"][runner]["from"], runner, addenda)
        self.assertEqual(applied[-1], "A7")
        # The runner of the 1.7.0 comparison, as commit 7f05294a3472245e9b7376dcfed4116efcecb32a holds it.
        # Later versions run the 1.9.0 comparison and have their own identity (xcomp_v190_specs.py inputs).
        self.assertEqual(final, "bb8f55e019b3926123c0c66a7c9ccf24ac3a2e8f111deef884a4c895b1f8b199")
        env = "results/ext-connectivity-v1.7.0/config/knotrel/pgk-f-import.env"
        self.assertEqual(fr.addenda_new_files(addenda)[env],
                         (hashlib.sha256((REPO / env).read_bytes()).hexdigest(), "A7"))

    def test_feeder_sync_uses_the_check(self):
        source = Path(rw.__file__).read_text()
        body = source[source.index("    def feeder_sync("):source.index("    # -- block I")]
        self.assertIn("feeder_synced(http_json(\"/v1/stats\"), edges)", body)

if __name__ == "__main__":
    unittest.main()


class BlockITests(unittest.TestCase):
    """Block I (import and cold start): schedule, specification, the first request and one unit with
    a stand-in for the products. No product is started."""

    SYSTEMS = list(rw.IMPORT_SYSTEMS)
    DATASETS = ["sparse-d4-10000", "sparse-d4-100000", "sparse-d16-100000", "ring-100000", "hub-100000",
                "fragmented-100000", "sparse-d4-1000000", "hub-1000000"]

    def test_systems_cover_the_plan(self):
        self.assertEqual(len(self.SYSTEMS), 7)
        self.assertEqual({p for _, p in rw.IMPORT_SYSTEMS.values()},
                         {"pg-load", "neo4j-import", "knotrel-load", "feeder-snapshot", "gds-projection"})
        for arm, _ in rw.IMPORT_SYSTEMS.values():
            self.assertIn(arm, rw.ARMS)

    def test_schedule_rotates_systems_per_dataset_and_repetition(self):
        leads = Counter()
        for r in range(3):
            units = rw.import_schedule(self.SYSTEMS, self.DATASETS, r)
            self.assertEqual(len(units), 56)
            self.assertEqual([u["position"] for u in units], list(range(56)))
            for i, ds in enumerate(self.DATASETS):
                block = [u for u in units if u["dataset"] == ds]
                self.assertEqual(sorted(u["arm"] for u in block), sorted(self.SYSTEMS))
                self.assertEqual({u["round"] for u in block}, {i + 1})
                self.assertEqual(block[0]["arm"], self.SYSTEMS[(r + i) % 7])
                leads[block[0]["arm"]] += 1
        self.assertEqual(sum(leads.values()), 24)
        self.assertLessEqual(max(leads.values()) - min(leads.values()), 1)

    def spec(self, **kw):
        base = {"window": "f-i-rep1", "block": "I", "dataset": "g1-datasets", "datasets": self.DATASETS,
                "arms": self.SYSTEMS, "rounds": 1, "repetition": 0, "seed": 0, "plans": {}, "formal": True}
        base.update(kw)
        return base

    def test_block_i_spec(self):
        self.assertEqual(rw.validate_spec(self.spec())["block"], "I")
        for bad in ({"arms": ["PG-L", "K-CF-D"]}, {"arms": ["PG-L", "PG-L"]}, {"plans": {"PG-L": "p.json"}},
                    {"datasets": []}, {"datasets": ["../x"]}, {"datasets": ["a", "a"]}, {"repetition": -1},
                    {"repetition": True}, {"repetition": None}):
            with self.assertRaises(SystemExit, msg=str(bad)):
                rw.validate_spec(self.spec(**bad))

    def write_rec(self, path, records):
        import struct
        path.write_bytes(rw.REC_MAGIC + b"".join(struct.pack(rw.REC_FORMAT, *r) for r in records))

    def test_first_request_is_the_earliest_intended(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "first.rec"
            self.write_rec(p, [(1, 0, 0, 0, 5_000_000, 5_000_000, 6_000_000),
                               (0, 0, 0, 0, 1_000_000, 1_000_000, 3_500_000)])
            self.assertEqual(rw.first_request(p), {"op": 0, "outcome": "ok", "latency_s": 0.0025})
            self.write_rec(p, [(0, 5, 0, 0, 0, 0, 10)])
            self.assertEqual(rw.first_request(p)["outcome"], "mismatch")
            p.write_bytes(b"nope")
            with self.assertRaises(ValueError):
                rw.first_request(p)


class FakeStack:
    def __init__(self):
        self.info = {}
        self.stopped = 0

    def stop(self):
        self.stopped += 1
        return {"x": 0}


class FakeProducts:
    """Stand-in for ``Products``: fixed timings, a configurable restart and edge count."""

    def __init__(self, held=10, crash=False):
        self.held, self.crash, self.stacks = held, crash, []

    def import_unit(self, system, data, work, logs, markers):
        if self.crash:
            raise RuntimeError("server exited")
        st = FakeStack()
        self.stacks.append(st)
        gds = rw.IMPORT_SYSTEMS[system][1] == "gds-projection"
        return ({"system": system, "load_s": None if gds else 2.0, "index_s": None if gds else 1.0,
                 "ready_s": None if gds else 3.5, "server_start_s": 0.4}, st)

    def restart(self, system, st, data, work, logs):
        st.stop()
        new = FakeStack()
        self.stacks.append(new)
        return 0.75, new

    def edges_held(self, system, work):
        return self.held


class ImportUnitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.camp = Path(self.tmp.name)
        (self.camp / "datasets/hub-100000").mkdir(parents=True)
        (self.camp / "datasets/hub-100000/edges.csv").write_text("".join(f"{i},{i + 1}\n" for i in range(10)))
        (self.camp / "traces").mkdir()
        (self.camp / "traces/hub-100000.jsonl").write_text(json.dumps({"markers": [1, 2]}) + "\n")
        self.answers = []
        self.saved = rw.first_query
        rw.first_query = lambda tools, products, arm, trace, out: self.answers.pop(0)

    def tearDown(self):
        rw.first_query = self.saved
        self.tmp.cleanup()

    def unit(self, system, products, name="u"):
        rec = rw.import_observe(None, products, self.camp, self.camp / name, system, "hub-100000", 2)
        return rec, json.loads((self.camp / name / "import.json").read_text())

    def test_ok_unit_records_every_field(self):
        self.answers = [{"outcome": "ok", "latency_s": 0.004, "mismatches": 0, "epoch_to_stage_s": 0.1}]
        products = FakeProducts()
        rec, imp = self.unit("PG-L", products)
        self.assertEqual((rec["status"], rec["not_equivalent"]), ("OK", False))
        self.assertEqual({k: imp[k] for k in ("system", "dataset", "repetition", "load_s", "index_s", "ready_s",
                                               "first_query_s", "restart_to_ready_s", "data_kept")},
                         {"system": "PG-L", "dataset": "hub-100000", "repetition": 2, "load_s": 2.0,
                          "index_s": 1.0, "ready_s": 3.5, "first_query_s": 0.004, "restart_to_ready_s": 0.75,
                          "data_kept": True})
        self.assertTrue(all(st.stopped for st in products.stacks))

    def test_standalone_restart_keeps_no_data(self):
        self.answers = [{"outcome": "ok", "latency_s": 0.001, "mismatches": 0, "epoch_to_stage_s": 0.1}]
        rec, imp = self.unit("K-M", FakeProducts(held=0))
        self.assertEqual((rec["status"], imp["edges_after_restart"], imp["data_kept"]), ("OK", 0, False))

    def test_gds_projection_comes_from_the_load_runs(self):
        self.answers = [{"outcome": "ok", "latency_s": 0.002, "mismatches": 0, "epoch_to_stage_s": 4.0},
                        {"outcome": "ok", "latency_s": 0.002, "mismatches": 0, "epoch_to_stage_s": 3.0}]
        rec, imp = self.unit("N4J-GDS", FakeProducts())
        self.assertEqual((imp["load_s"], imp["ready_s"], imp["restart_to_ready_s"]), (4.0, 4.0, 3.75))

    def test_wrong_first_answer_is_not_equivalent(self):
        self.answers = [{"outcome": "mismatch", "latency_s": 0.002, "mismatches": 1, "epoch_to_stage_s": 0.1}]
        rec, imp = self.unit("N4J", FakeProducts())
        self.assertTrue(rec["not_equivalent"])
        self.assertIsNone(imp["first_query_s"])

    def test_timeout_and_crash_fail_the_unit(self):
        self.answers = [{"outcome": "timeout", "latency_s": 2.0, "mismatches": 0, "epoch_to_stage_s": 0.1}]
        rec, _ = self.unit("K-D", FakeProducts(), "a")
        self.assertEqual(rec["status"], "FAILED")
        rec, imp = self.unit("K-D", FakeProducts(crash=True), "b")
        self.assertEqual((rec["status"], rec["failed_reason"]), ("FAILED", "RuntimeError: server exited"))
        self.assertIsNone(imp["load_s"])

    def test_the_analyzer_reads_the_units(self):
        import analyze_xcomp as ax
        wdir = self.camp / "windows" / "f-i-rep3"
        units = []
        for pos, system in enumerate(("PG-L", "K-M")):
            self.answers = [{"outcome": "ok", "latency_s": 0.003, "mismatches": 0, "epoch_to_stage_s": 0.1}]
            name = f"{pos:02d}-{system}-r1"
            rec = rw.import_observe(None, FakeProducts(), self.camp, wdir / "obs" / name, system, "hub-100000", 2)
            rec.update(round=1, dataset="g1-datasets", window="f-i-rep3", block="I", position=pos, attempt=0,
                       formal=True)
            (wdir / "obs" / name / "observation.json").write_text(json.dumps(rec))
            units.append({"dir": name, "status": rec["status"]})
        order = [{"arm": s, "round": 1, "position": i} for i, s in enumerate(("PG-L", "K-M"))]
        (wdir / "window.json").write_text(json.dumps({
            "window": "f-i-rep3", "block": "I", "dataset": "g1-datasets", "arms": ["PG-L", "K-M"], "order": order,
            "status": "COMPLETE", "conformity": "CONFORMING", "formal": True, "observations": units}))
        result = ax.analyze(self.camp)
        rows = {r["system"]: r for r in result["import"]}
        self.assertEqual(set(rows), {"PG-L", "K-M"})
        self.assertEqual(rows["PG-L"]["first_query_s"]["median"], 0.003)
        self.assertEqual(rows["PG-L"]["dataset"], "hub-100000")


class RepeatTimeCheckTests(unittest.TestCase):
    """Addendum A2: a repeat runs only if the time left covers it, the ordinary observations still
    planned, the closing allowance and the margin."""

    MAX_S = 75 * 60.0
    PLAN = {"stages": [{"name": "warmup", "duration_s": 15}, {"name": "R1", "duration_s": 20},
                       {"name": "U-bridge", "mode": "sequence"}, {"name": "M1", "duration_s": 20}]}

    def needed(self, repeat_s: float, ordinary=()) -> float:
        return (repeat_s + rw.OBS_ALLOWANCE_S + sum(o + rw.OBS_ALLOWANCE_S for o in ordinary)
                + rw.CLOSE_ALLOWANCE_S + rw.REPEAT_MARGIN_S)

    def test_planned_seconds_ignore_sequence_stages(self) -> None:
        self.assertEqual(rw.planned_seconds(self.PLAN), 55.0)

    def test_just_enough_time_runs_the_repeat(self) -> None:
        elapsed = self.MAX_S - self.needed(165.0)
        d = rw.repeat_decision(elapsed, self.MAX_S, 165.0, [])
        self.assertTrue(d["run"])
        self.assertEqual(d["needed_s"], d["remaining_s"])

    def test_just_short_skips_the_repeat(self) -> None:
        elapsed = self.MAX_S - self.needed(165.0) + 0.01
        d = rw.repeat_decision(elapsed, self.MAX_S, 165.0, [])
        self.assertFalse(d["run"])
        self.assertLess(d["remaining_s"], d["needed_s"])

    def test_margin_edge(self) -> None:
        # Time for the repeat and the closing but not for the whole margin: skipped.
        bare = 165.0 + rw.OBS_ALLOWANCE_S + rw.CLOSE_ALLOWANCE_S
        self.assertFalse(rw.repeat_decision(self.MAX_S - bare - rw.REPEAT_MARGIN_S + 1.0,
                                            self.MAX_S, 165.0, [])["run"])
        self.assertTrue(rw.repeat_decision(self.MAX_S - bare - rw.REPEAT_MARGIN_S,
                                           self.MAX_S, 165.0, [])["run"])

    def test_ordinary_observations_still_planned_are_counted(self) -> None:
        elapsed = self.MAX_S - self.needed(165.0)
        d = rw.repeat_decision(elapsed, self.MAX_S, 165.0, [225.0])
        self.assertFalse(d["run"])
        self.assertEqual(d["ordinary_pending"], 1)
        self.assertTrue(rw.repeat_decision(self.MAX_S - self.needed(165.0, [225.0]),
                                           self.MAX_S, 165.0, [225.0])["run"])

    def test_past_the_maximum_never_runs(self) -> None:
        self.assertFalse(rw.repeat_decision(self.MAX_S + 1, self.MAX_S, 0.0, [])["run"])

    def test_allowances_are_fixed_and_positive(self) -> None:
        for value in (rw.OBS_ALLOWANCE_S, rw.CLOSE_ALLOWANCE_S, rw.REPEAT_MARGIN_S):
            self.assertIsInstance(value, float)
            self.assertGreater(value, 0)

    def test_frozen_plans_give_the_expected_cost(self) -> None:
        specs = Path(__file__).resolve().parents[2] / "results/ext-connectivity-v1.7.0/freeze-prep/specs"
        k = json.loads((specs / "plan-f-g1-hub-1000000-K-CF-D.json").read_text())
        pg = json.loads((specs / "plan-f-g1-hub-1000000-PG-CTE.json").read_text())
        self.assertEqual(rw.planned_seconds(rw.arm_plan(k, "K-CF-D", 0)), 135.0)
        self.assertEqual(rw.planned_seconds(rw.arm_plan(pg, "PG-CTE", 1)), 180.0)
