-- G1 schema (PG-CTE, PG-BFS). Each undirected edge is stored once with source < target.
-- Load order (REVIEW.md 12): these bare tables, COPY nodes and edges, then constraints.sql, then
-- VACUUM (ANALYZE). Building the keys and indexes after COPY is faster and gives compact indexes.
CREATE TABLE nodes (id bigint NOT NULL CHECK (id >= 0));
CREATE TABLE edges (
    source bigint NOT NULL,
    target bigint NOT NULL,
    CHECK (source < target)
);
