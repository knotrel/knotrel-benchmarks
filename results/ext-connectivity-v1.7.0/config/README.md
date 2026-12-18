# Configurations and query texts (candidates, not frozen)

Configuration files, SQL and Cypher of the [protocol](../PLAN.md), sections 5.2–5.4. They are
**candidates**. The non-formal exploration (`../exploration/`) and the independent review
(`../REVIEW.md`) may change them. Every change after this first version is recorded with its
reason. The freeze record holds the SHA-256 of every file here.

| Directory | Contents |
| --- | --- |
| `knotrel/` | environment of the Knotrel 1.7.0 server per arm (`common.env` plus the arm's file) |
| `postgresql/` | settings per group, bare schemas and `constraints.sql` (load order: tables, COPY, constraints, VACUUM), query P1 (recursive CTE), function P2 (PL/pgSQL BFS, conditional), updates |
| `neo4j/` | settings, schema, query candidates S1–S3, updates, GDS refresher |
Revision r2 (2026-12-18): changes after the independent review, each with its reason in the file and in `../REVIEW.md`.
