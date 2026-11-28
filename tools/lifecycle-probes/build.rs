//! Embeds the linked knotrel checkout's revision and dirty state, so every
//! probe run reports the exact source it measured.

use std::process::Command;

fn git(args: &[&str]) -> String {
    Command::new("git")
        .args(["-C", "../../../knotrel"])
        .args(args)
        .output()
        .ok()
        .filter(|output| output.status.success())
        .map(|output| String::from_utf8_lossy(&output.stdout).trim().to_owned())
        .unwrap_or_else(|| "unknown".to_owned())
}

fn bench_git(args: &[&str]) -> String {
    Command::new("git")
        .args(["-C", "../.."])
        .args(args)
        .output()
        .ok()
        .filter(|output| output.status.success())
        .map(|output| String::from_utf8_lossy(&output.stdout).trim().to_owned())
        .unwrap_or_else(|| "unknown".to_owned())
}

/// The probes' source revision and dirty state. From git when the probes are
/// built inside a knotrel-benchmarks checkout. Otherwise (a copy without
/// `.git`, such as a campaign's `build-inputs` with derived lockfiles), from
/// `PROBES_REV` (40 hex digits) and `PROBES_DIRTY` (`true` or `false`) in the
/// environment, which the campaign preparation takes from the clean checkout it
/// copied. Without them the stamp stays `unknown` and dirty, which the
/// analyzers refuse.
fn probes_source() -> (String, bool) {
    let rev = bench_git(&["rev-parse", "HEAD"]);
    if rev != "unknown" {
        let dirty = bench_git(&["status", "--porcelain", "--", "tools/lifecycle-probes"]);
        return (rev, !dirty.is_empty());
    }
    let env_rev = std::env::var("PROBES_REV").unwrap_or_default();
    let env_dirty = std::env::var("PROBES_DIRTY").unwrap_or_default();
    let valid_rev = env_rev.len() == 40 && env_rev.bytes().all(|b| b.is_ascii_hexdigit());
    match (valid_rev, env_dirty.as_str()) {
        (true, "false") => (env_rev.to_ascii_lowercase(), false),
        (true, "true") => (env_rev.to_ascii_lowercase(), true),
        _ => ("unknown".to_owned(), true),
    }
}

fn main() {
    println!("cargo:rerun-if-changed=src");
    println!("cargo:rerun-if-env-changed=PROBES_REV");
    println!("cargo:rerun-if-env-changed=PROBES_DIRTY");
    let (probes_rev, probes_dirty) = probes_source();
    println!("cargo:rustc-env=PROBES_REV={probes_rev}");
    println!("cargo:rustc-env=PROBES_DIRTY={probes_dirty}");
    for path in [
        "HEAD".to_owned(),
        bench_git(&["symbolic-ref", "-q", "HEAD"]),
    ] {
        let resolved = bench_git(&["rev-parse", "--path-format=absolute", "--git-path", &path]);
        if resolved != "unknown" {
            println!("cargo:rerun-if-changed={resolved}");
        }
    }
    println!("cargo:rerun-if-changed=../../../knotrel/crates");
    println!("cargo:rerun-if-changed=../../../knotrel/Cargo.lock");
    // Re-run when HEAD or the checked-out branch moves (also for commits that
    // change no source file); the collector additionally checks the revision.
    for path in ["HEAD".to_owned(), git(&["symbolic-ref", "-q", "HEAD"])] {
        let resolved = git(&["rev-parse", "--path-format=absolute", "--git-path", &path]);
        if resolved != "unknown" {
            println!("cargo:rerun-if-changed={resolved}");
        }
    }
    println!(
        "cargo:rustc-env=KNOTREL_REV={}",
        git(&["rev-parse", "HEAD"])
    );
    let dirty = git(&[
        "status",
        "--porcelain",
        "--",
        "crates",
        "Cargo.toml",
        "Cargo.lock",
    ]);
    println!("cargo:rustc-env=KNOTREL_DIRTY={}", !dirty.is_empty());
}
