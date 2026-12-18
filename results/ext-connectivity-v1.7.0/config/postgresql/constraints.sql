-- Keys, index and foreign keys added after the initial COPY (schema-g1.sql, schema-g2.sql), followed
-- by VACUUM (ANALYZE) nodes, edges. The same statements serve logged and unlogged tables.
ALTER TABLE nodes ADD PRIMARY KEY (id);
-- The primary key serves source -> target; this index serves target -> source. Both allow
-- index-only scans once the visibility map is set by the VACUUM.
ALTER TABLE edges ADD PRIMARY KEY (source, target);
CREATE INDEX edges_target_source ON edges (target, source);
ALTER TABLE edges ADD FOREIGN KEY (source) REFERENCES nodes (id),
                  ADD FOREIGN KEY (target) REFERENCES nodes (id);
