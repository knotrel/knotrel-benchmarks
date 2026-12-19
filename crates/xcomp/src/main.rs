//! `xcomp`: datasets, traces, oracle checks and the load tool of the external connectivity
//! comparison (knotrel-benchmarks#15). Run `xcomp help` for the subcommands.

use std::fs;
use std::io::{BufReader, BufWriter};
use std::path::Path;
use std::process::ExitCode;

use serde_json::json;
use xcomp::check;
use xcomp::cli::Args;
use xcomp::dataset::{Dataset, DatasetRecord, GENERATOR_VERSION, Stats, Topology, sha256_hex};
use xcomp::record::read_records;
use xcomp::trace::{self, Trace, TraceParams};

const USAGE: &str = "\
xcomp gen    --topology T --n N --seed S --out DIR
             writes DIR/<topology>-<n>/{nodes.csv,edges.csv,dataset.json}
xcomp real-import --download FILE.gz --url URL --id ID --seed S --published-nodes N
             --published-edges M --published-kind undirected|arcs [--induced-nodes T] --out DIR
             writes DIR/<id>/{nodes.csv,edges.csv,idmap.csv,dataset.json} (r4 real-world graphs)
xcomp trace  --dataset DIR/<id> --out FILE [--trace-seed S] [--pool-short N] [--pool-long N]
             [--pool-negative N] [--closed-ops N] [--cycle-b1 K] [--cycle-b16 K] [--cycle-b256 K]
             [--bridge-sequences N] [--open-ops N] [--backlog N] [--threads N]
             oracle subcommands take --dataset DIR/<id> as well for a trace of a real-world graph
xcomp oracle check --trace FILE --stage NAME --records FILE [--lag-ms X] [--history FILE --history-stage NAME] --out FILE
xcomp oracle final --trace FILE --stage NAME --records FILE (--edges CSV | --sample JSONL
             [--edge-count N]) [--ignore-markers] --out FILE
xcomp oracle sample --trace FILE [--count N] --out FILE   (pairs for a Knotrel final check)
xcomp oracle stats --trace FILE --edges CSV --out FILE    (topology drift of a final state)
xcomp rtt    --system neo4j|pg|knotrel --addr ADDR [--n N] [--warmup N]   (round trips, D7)
";

fn main() -> ExitCode {
    let mut argv: Vec<String> = std::env::args().skip(1).collect();
    if argv.is_empty() || argv[0] == "help" || argv[0] == "--help" {
        println!("{USAGE}");
        return ExitCode::SUCCESS;
    }
    let cmd = argv.remove(0);
    let sub = if cmd == "oracle" && !argv.is_empty() {
        Some(argv.remove(0))
    } else {
        None
    };
    let result = Args::parse(argv).and_then(|a| {
        let r = match (cmd.as_str(), sub.as_deref()) {
            ("gen", None) => gen_cmd(&a),
            ("real-import", None) => real_import_cmd(&a),
            ("trace", None) => trace_cmd(&a),
            ("oracle", Some("check")) => oracle_check(&a),
            ("oracle", Some("final")) => oracle_final(&a),
            ("oracle", Some("sample")) => oracle_sample(&a),
            ("oracle", Some("stats")) => oracle_stats(&a),
            ("load", None) => xcomp::load::run(&a),
            ("import", None) => xcomp::load::import(&a),
            ("rtt", None) => xcomp::load::rtt(&a),
            _ => Err(format!("unknown command\n{USAGE}")),
        };
        r.and_then(|()| a.finish())
    });
    match result {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("xcomp: {e}");
            ExitCode::from(2)
        }
    }
}

fn io<T>(r: std::io::Result<T>, what: &Path) -> Result<T, String> {
    r.map_err(|e| format!("{}: {e}", what.display()))
}

fn write_json(path: &Path, v: &impl serde::Serialize) -> Result<(), String> {
    let s = serde_json::to_string_pretty(v).map_err(|e| e.to_string())?;
    io(fs::write(path, s + "\n"), path)
}

fn gen_cmd(a: &Args) -> Result<(), String> {
    let topo_name: String = a.req("topology")?;
    let topology = Topology::parse(&topo_name)
        .filter(|t| *t != Topology::Real)
        .ok_or_else(|| format!("unknown topology {topo_name}"))?;
    let n: u32 = a.req("n")?;
    let seed: u64 = a.req("seed")?;
    let out = a.path("out")?;
    let d = Dataset::generate(topology, n, seed);
    let id = DatasetRecord::id_of(topology, n);
    let dir = out.join(&id);
    io(fs::create_dir_all(&dir), &dir)?;
    let nodes = d.nodes_csv();
    let edges = d.edges_csv();
    io(fs::write(dir.join("nodes.csv"), &nodes), &dir)?;
    io(fs::write(dir.join("edges.csv"), &edges), &dir)?;
    let rec = DatasetRecord {
        id,
        topology: topology.name(),
        seed,
        generator_version: GENERATOR_VERSION,
        nodes_csv_sha256: sha256_hex(nodes.as_bytes()),
        edges_csv_sha256: sha256_hex(edges.as_bytes()),
        stats: Stats::of(&d.graph),
    };
    write_json(&dir.join("dataset.json"), &rec)?;
    println!(
        "{}",
        serde_json::to_string(&rec).map_err(|e| e.to_string())?
    );
    Ok(())
}

/// Imports a real-world graph (r4): hashes the download, decompresses it with the system `gzip`
/// (no code from the download runs), and writes the canonical files and `dataset.json`.
fn real_import_cmd(a: &Args) -> Result<(), String> {
    let download = a.path("download")?;
    let raw = io(fs::read(&download), &download)?;
    let out = std::process::Command::new("/usr/bin/gzip")
        .arg("-dc")
        .arg(&download)
        .output()
        .map_err(|e| format!("gzip: {e}"))?;
    if !out.status.success() {
        return Err(format!(
            "gzip -dc {}: {}",
            download.display(),
            String::from_utf8_lossy(&out.stderr)
        ));
    }
    let text = String::from_utf8(out.stdout).map_err(|_| "download is not UTF-8 text")?;
    let spec = xcomp::real::ImportSpec {
        id: a.req("id")?,
        seed: a.req("seed")?,
        url: a.req("url")?,
        file: download
            .file_name()
            .map(|f| f.to_string_lossy().into_owned())
            .unwrap_or_default(),
        bytes: raw.len() as u64,
        sha256: sha256_hex(&raw),
        published_nodes: a.req("published-nodes")?,
        published_edges: a.req("published-edges")?,
        published_kind: a.req("published-kind")?,
        induced_nodes: match a.get("induced-nodes") {
            Some(v) => Some(v.parse().map_err(|_| "invalid --induced-nodes")?),
            None => None,
        },
    };
    let (files, rec) = xcomp::real::import(&text, &spec)?;
    let dir = a.path("out")?.join(&spec.id);
    io(fs::create_dir_all(&dir), &dir)?;
    io(fs::write(dir.join("nodes.csv"), &files.nodes_csv), &dir)?;
    io(fs::write(dir.join("edges.csv"), &files.edges_csv), &dir)?;
    io(fs::write(dir.join("idmap.csv"), &files.idmap_csv), &dir)?;
    write_json(&dir.join("dataset.json"), &rec)?;
    println!(
        "{}",
        json!({"id": rec.id, "published": rec.published, "parse": rec.parse,
               "subgraph": rec.subgraph, "nodes": rec.stats.nodes, "edges": rec.stats.edges,
               "edges_csv_sha256": rec.edges_csv_sha256})
    );
    Ok(())
}

/// Reads an imported dataset (topology `real`) from its canonical files, checking both hashes.
fn load_real(dir: &Path, rec: &serde_json::Value) -> Result<(Dataset, String), String> {
    if rec["importer_version"].as_str() != Some(xcomp::real::IMPORTER_VERSION) {
        return Err(format!(
            "dataset.json: importer is not {}",
            xcomp::real::IMPORTER_VERSION
        ));
    }
    let mut text = Vec::new();
    for (file, want) in [
        ("nodes.csv", &rec["nodes_csv_sha256"]),
        ("edges.csv", &rec["edges_csv_sha256"]),
    ] {
        let p = dir.join(file);
        let bytes = io(fs::read(&p), &p)?;
        if Some(sha256_hex(&bytes).as_str()) != want.as_str() {
            return Err(format!(
                "{}: SHA-256 differs from dataset.json",
                p.display()
            ));
        }
        text.push(String::from_utf8(bytes).map_err(|_| format!("{}: not UTF-8", p.display()))?);
    }
    let id = rec["id"].as_str().ok_or("dataset.json: id")?;
    let seed = rec["seed"].as_u64().ok_or("dataset.json: seed")?;
    let d = Dataset::from_canonical(id, seed, &text[0], &text[1])?;
    let sha = rec["edges_csv_sha256"]
        .as_str()
        .unwrap_or_default()
        .to_string();
    Ok((d, sha))
}

/// Regenerates the dataset described by `dataset.json` in `dir` and checks both CSV hashes; an
/// imported dataset is read from its files instead.
fn load_dataset(dir: &Path) -> Result<(Dataset, String), String> {
    let path = dir.join("dataset.json");
    let rec: serde_json::Value =
        serde_json::from_str(&io(fs::read_to_string(&path), &path)?).map_err(|e| e.to_string())?;
    if rec["topology"].as_str() == Some(Topology::Real.name()) {
        return load_real(dir, &rec);
    }
    let topology = Topology::parse(rec["topology"].as_str().unwrap_or(""))
        .ok_or("dataset.json: unknown topology")?;
    let n = rec["stats"]["nodes"]
        .as_u64()
        .ok_or("dataset.json: nodes")? as u32;
    let seed = rec["seed"].as_u64().ok_or("dataset.json: seed")?;
    if rec["generator_version"].as_str() != Some(GENERATOR_VERSION) {
        return Err(format!(
            "dataset.json: generator is not {GENERATOR_VERSION}"
        ));
    }
    let d = Dataset::generate(topology, n, seed);
    let sha = sha256_hex(d.edges_csv().as_bytes());
    for (file, want) in [
        ("edges.csv", &rec["edges_csv_sha256"]),
        ("nodes.csv", &rec["nodes_csv_sha256"]),
    ] {
        let p = dir.join(file);
        let have = sha256_hex(&io(fs::read(&p), &p)?);
        if Some(have.as_str()) != want.as_str() {
            return Err(format!(
                "{}: SHA-256 differs from dataset.json",
                p.display()
            ));
        }
    }
    if Some(sha.as_str()) != rec["edges_csv_sha256"].as_str() {
        return Err("regenerated dataset differs from edges.csv".into());
    }
    Ok((d, sha))
}

fn trace_cmd(a: &Args) -> Result<(), String> {
    let (d, sha) = load_dataset(&a.path("dataset")?)?;
    let def = TraceParams::default();
    let p = TraceParams {
        seed: a.opt("trace-seed", def.seed)?,
        pool_short: a.opt("pool-short", def.pool_short)?,
        pool_long: a.opt("pool-long", def.pool_long)?,
        pool_negative: a.opt("pool-negative", def.pool_negative)?,
        closed_ops: a.opt("closed-ops", def.closed_ops)?,
        cycle_forward: [
            a.opt("cycle-b1", def.cycle_forward[0])?,
            a.opt("cycle-b16", def.cycle_forward[1])?,
            a.opt("cycle-b256", def.cycle_forward[2])?,
        ],
        bridge_sequences: a.opt("bridge-sequences", def.bridge_sequences)?,
        open_ops: a.opt("open-ops", def.open_ops)?,
        backlog: a.opt("backlog", def.backlog)?,
        threshold_sources: def.threshold_sources,
        threads: a.opt("threads", def.threads)?,
    };
    let out = a.path("out")?;
    let tr = trace::generate(&d, &sha, &p);
    let f = io(fs::File::create(&out), &out)?;
    io(tr.write_to(BufWriter::new(f)), &out)?;
    let sha_trace = sha256_hex(&io(fs::read(&out), &out)?);
    println!(
        "{}",
        json!({"trace": out, "sha256": sha_trace, "long_threshold": tr.header.long_threshold, "pools": tr.header.pools})
    );
    Ok(())
}

/// Reads a trace and regenerates its pristine dataset, checking the dataset hash. A trace of a
/// real-world graph needs `--dataset DIR/<id>`, whose files are checked against the trace.
fn load_trace(a: &Args) -> Result<(Trace, Dataset), String> {
    let path = &a.path("trace")?;
    let f = io(fs::File::open(path), path)?;
    let tr = Trace::read_from(BufReader::new(f))?;
    if tr.header.dataset.topology == Topology::Real.name() {
        let dir = a
            .path("dataset")
            .map_err(|_| "a trace of a real-world graph needs --dataset DIR/<id>")?;
        let (d, sha) = load_dataset(&dir)?;
        if sha != tr.header.dataset.edges_csv_sha256 || d.id != tr.header.dataset.id {
            return Err("trace: --dataset is not the trace's dataset".into());
        }
        return Ok((tr, d));
    }
    let topology = Topology::parse(&tr.header.dataset.topology).ok_or("trace: unknown topology")?;
    let d = Dataset::generate(topology, tr.header.dataset.n, tr.header.dataset.seed);
    if sha256_hex(d.edges_csv().as_bytes()) != tr.header.dataset.edges_csv_sha256 {
        return Err("trace: regenerated dataset does not match the trace's dataset hash".into());
    }
    Ok((tr, d))
}

fn records(a: &Args) -> Result<Vec<xcomp::record::Record>, String> {
    let p = a.path("records")?;
    io(
        read_records(BufReader::new(io(fs::File::open(&p), &p)?)),
        &p,
    )
}

fn oracle_check(a: &Args) -> Result<(), String> {
    let (tr, d) = load_trace(a)?;
    let name: String = a.req("stage")?;
    let stage = tr.stage(&name).ok_or_else(|| format!("no stage {name}"))?;
    let recs = records(a)?;
    let lag_ns = match a.get("lag-ms") {
        Some(v) => Some((v.parse::<f64>().map_err(|_| "invalid --lag-ms")? * 1e6) as u64),
        None => None,
    };
    let history = match a.get("history") {
        Some(p) => {
            let p = Path::new(p);
            let hname: String = a.req("history-stage")?;
            let hs = tr
                .stage(&hname)
                .ok_or_else(|| format!("no stage {hname}"))?;
            Some((
                hs,
                io(read_records(BufReader::new(io(fs::File::open(p), p)?)), p)?,
            ))
        }
        None => None,
    };
    let out = a.path("out")?;
    let result = if stage.header.kind == "open" {
        match &history {
            Some((hs, hr)) => {
                check::check_open_with(&d.graph, &[(hs, hr.as_slice())], stage, &recs, lag_ns)
            }
            None => check::check_open(&d.graph, stage, &recs, lag_ns),
        }
    } else {
        check::check_aligned(stage, &recs)
    };
    let mut v = serde_json::to_value(&result).map_err(|e| e.to_string())?;
    if name == "U-bridge" {
        v["read_your_writes"] =
            serde_json::to_value(check::bridge_latency(stage, &recs)).map_err(|e| e.to_string())?;
    }
    write_json(&out, &v)
}

fn oracle_final(a: &Args) -> Result<(), String> {
    let (tr, d) = load_trace(a)?;
    let name: String = a.req("stage")?;
    let stage = tr.stage(&name).ok_or_else(|| format!("no stage {name}"))?;
    let recs = records(a)?;
    let (expected, wild) = check::expected_final(&d.graph, stage, &recs)?;
    let out = a.path("out")?;
    // G3 (`--ignore-markers`): the marker edge between the trace's two marker nodes is the
    // freshness probe, not part of the workload; it is left out of the comparison.
    let ignore = a.flag("ignore-markers");
    let m = tr.header.markers;
    let is_marker = |x: u64, y: u64| ignore && (m.contains(&x) || m.contains(&y));
    let mut marker_lines = 0u64;
    let mut result = if let Some(p) = a.get("edges") {
        let p = Path::new(p);
        let text: String = io(fs::read_to_string(p), p)?
            .lines()
            .filter(|l| {
                let ids = l
                    .split_once(',')
                    .and_then(|(x, y)| Some((x.trim().parse().ok()?, y.trim().parse().ok()?)));
                let skip = ids.is_some_and(|(x, y)| is_marker(x, y));
                marker_lines += u64::from(skip);
                !skip
            })
            .map(|l| format!("{l}\n"))
            .collect();
        serde_json::to_value(check::check_final_edges(&expected, &wild, &text))
            .map_err(|e| e.to_string())?
    } else {
        let p = a.path("sample")?;
        let mut answers = Vec::new();
        for line in io(fs::read_to_string(&p), &p)?
            .lines()
            .filter(|l| !l.is_empty())
        {
            let v: serde_json::Value = serde_json::from_str(line).map_err(|e| e.to_string())?;
            let id = |k: &str| {
                v[k].as_str()
                    .and_then(|s| s.parse::<u64>().ok())
                    .or_else(|| v[k].as_u64())
            };
            let (Some(x), Some(y), Some(c)) = (id("a"), id("b"), v["connected"].as_bool()) else {
                return Err(format!("bad sample line {line}"));
            };
            answers.push((x, y, c));
        }
        let count = match a.get("edge-count") {
            Some(s) => Some(s.parse::<u64>().map_err(|_| "invalid --edge-count")?),
            None => None,
        };
        // A present marker edge adds one edge to the server's count.
        let first = check::check_final_sample(&expected, &wild, &answers, count);
        let chosen = match count {
            Some(c) if ignore && first.not_equivalent && c > 0 => {
                let second = check::check_final_sample(&expected, &wild, &answers, Some(c - 1));
                if second.not_equivalent { first } else { second }
            }
            _ => first,
        };
        serde_json::to_value(chosen).map_err(|e| e.to_string())?
    };
    result["marker_lines_ignored"] = json!(marker_lines);
    result["markers_ignored"] = json!(ignore);
    write_json(&out, &result)
}

fn oracle_sample(a: &Args) -> Result<(), String> {
    let (tr, d) = load_trace(a)?;
    let count: usize = a.opt("count", 10_000)?;
    let out = a.path("out")?;
    let pairs = check::final_sample(&d.graph, tr.header.params.seed, count);
    let s: String = pairs
        .iter()
        .map(|[x, y]| format!("{}\n", json!({"a": x.to_string(), "b": y.to_string()})))
        .collect();
    io(fs::write(&out, s), &out)
}

fn oracle_stats(a: &Args) -> Result<(), String> {
    let (_, d) = load_trace(a)?;
    let p = a.path("edges")?;
    let mut g = xcomp::graph::Graph::new(d.graph.ids.clone());
    for line in io(fs::read_to_string(&p), &p)?
        .lines()
        .filter(|l| !l.is_empty())
    {
        let (x, y) = line
            .split_once(',')
            .ok_or_else(|| format!("bad line {line}"))?;
        let parse = |s: &str| {
            s.trim()
                .parse::<u64>()
                .map_err(|_| format!("bad line {line}"))
        };
        let e = g
            .key_of_ids(parse(x)?, parse(y)?)
            .ok_or_else(|| format!("unknown node in {line}"))?;
        g.link(e.0, e.1);
    }
    write_json(&a.path("out")?, &Stats::of(&g))
}
