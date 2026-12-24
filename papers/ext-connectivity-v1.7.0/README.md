# Paper: Is a Dedicated Connectivity Service Worth It?

LaTeX sources of "Is a Dedicated Connectivity Service Worth It? Knotrel, PostgreSQL and Neo4j under a Frozen
Protocol", by Roberto Trunfio. It describes the external comparison `ext-connectivity-v1.7.0`. The author develops
Knotrel.

- **PDF:** [`docs/external/ext-connectivity-v1.7.0-paper.pdf`](../../docs/external/ext-connectivity-v1.7.0-paper.pdf)
- **Summary page:** <https://knotrel.github.io/knotrel-benchmarks/external/ext-connectivity-v1.7.0-paper.html>
- **Data:** <https://doi.org/10.5281/zenodo.25598809>
- **Full report and protocol:** [`results/ext-connectivity-v1.7.0/`](../../results/ext-connectivity-v1.7.0/)

The report is canonical for the campaign. Section 7 of the paper is a later diagnosis and changes no result.

## Files

- `main.tex`, `common.tex`, `frontmatter.tex`, `sections/`, `references.bib`: the text.
- `generated/` and `NUMBERS.md`: written by `scripts/generate.py`, never by hand. `NUMBERS.md` gives the source of
  every number. The summary page on the site reads its numbers from `generated/numbers.tex`.
- `scripts/constants.md`: the sources of the constants typed directly in the text.
- `scripts/mh_counts.py`: counts the update requests of the high mixed load in the evidence package and writes
  `scripts/mh-updates.json`.

## Build

From this directory, with Python 3 and a TeX distribution that has `acmart`, `libertine` and TikZ. `generate.py` reads
the report at commit `186959c2`, so the clone needs its full history.

```sh
python3 scripts/generate.py --check
latexmk -pdf -outdir=build main.tex
python3 scripts/make_arxiv.py main --final    # the sources for arXiv, in build/arxiv/
```

After a change, copy `build/main.pdf` over the PDF in `docs/external/`.

## License

Copyright 2026 Roberto Trunfio. The repository's Apache License 2.0 covers the scripts in `scripts/`. It does not
cover the text, tables, figures and PDF of the paper.
