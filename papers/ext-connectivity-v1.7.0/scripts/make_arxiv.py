#!/usr/bin/env python3
"""Build build/arxiv/: the sources arXiv needs, comments stripped, with the .bbl, and test them.

Usage: make_arxiv.py [main file without .tex] [--final]
The .bbl must carry the name of the main file. --final refuses to build while a TODO is visible.
Nothing is uploaded.
"""
import pathlib, re, shutil, subprocess, sys

root = pathlib.Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
main = args[0] if args else "main"
out, test = root / "build/arxiv", root / "build/arxiv-test"
for d in (out, test):
    shutil.rmtree(d, ignore_errors=True)
files = [f"{main}.tex", "common.tex", "frontmatter.tex"]
files += [str(p.relative_to(root)) for d in ("sections", "generated") for p in sorted((root / d).glob("*.tex"))]
todo = []
for f in files:
    text = (root / f).read_text()
    text = re.sub(r"(?m)^[ \t]*%.*\n", "", text)          # whole-line comments: arXiv sources are public
    text = re.sub(r"(?<!\\)%.*", "%", text)                # trailing comments, keeping the space-eating %
    todo += [f for _ in re.findall(r"\\todo\{", text)]
    (out / f).parent.mkdir(parents=True, exist_ok=True)
    (out / f).write_text(text)
if todo and "--final" in sys.argv:
    sys.exit(f"placeholders left in: {sorted(set(todo))}")
shutil.copy(root / f"build/{main}.bbl", out / f"{main}.bbl")
shutil.copytree(out, test)                                 # built without the .bib, as a check
for _ in range(3):
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", main], cwd=test, capture_output=True)
log = (test / f"{main}.log").read_text(errors="replace")
bad = re.findall(r"(?m)^!.*|.*undefined.*|Overfull.*", log)
print(f"{len(files) + 1} files; exit {r.returncode}; problems: {bad or 'none'}; {len(todo)} placeholder(s) left")
print(re.search(r"Output written.*\n?.*", log)[0])
sys.exit(1 if r.returncode or bad else 0)
