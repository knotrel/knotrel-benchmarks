// Decision D7 of the external comparison (#15, results/ext-connectivity-v1.7.0/PLAN.md, 13 step 2):
// round trips of `RETURN 1` through Neo4j's official Java driver, for comparison with the load
// tool's own Bolt client (`xcomp rtt --system neo4j`).
//
// Run as a single-file source program, with the driver jars that ship in Neo4j's lib/ folder:
//   java -cp "$NEO4J_HOME/lib/*" D7Rtt.java bolt://127.0.0.1:57687 20000 2000
// Arguments: URI, measured calls (default 20 000), warm-up calls (default 2 000). One session,
// sequential auto-commit transactions (`session.run`, which pipelines RUN and PULL), no auth.
// Prints one JSON line with count, median, p90, p99 and mean in microseconds.

import java.util.Arrays;
import org.neo4j.driver.AuthTokens;
import org.neo4j.driver.Driver;
import org.neo4j.driver.GraphDatabase;
import org.neo4j.driver.Session;
import org.neo4j.driver.SessionConfig;

public class D7Rtt {
    public static void main(String[] args) {
        String uri = args.length > 0 ? args[0] : "bolt://127.0.0.1:57687";
        int n = args.length > 1 ? Integer.parseInt(args[1]) : 20_000;
        int warmup = args.length > 2 ? Integer.parseInt(args[2]) : 2_000;
        double[] us = new double[n];
        try (Driver driver = GraphDatabase.driver(uri, AuthTokens.none());
             Session session = driver.session(SessionConfig.forDatabase("neo4j"))) {
            for (int i = 0; i < warmup + n; i++) {
                long t = System.nanoTime();
                session.run("RETURN 1").consume();
                long d = System.nanoTime() - t;
                if (i >= warmup) {
                    us[i - warmup] = d / 1e3;
                }
            }
        }
        Arrays.sort(us);
        double mean = Arrays.stream(us).sum() / n;
        System.out.printf(java.util.Locale.ROOT,
            "{\"system\": \"neo4j\", \"client\": \"java-driver\", \"count\": %d, \"median_us\": %.1f, "
                + "\"p90_us\": %.1f, \"p99_us\": %.1f, \"mean_us\": %.1f}%n",
            n, q(us, 0.5), q(us, 0.9), q(us, 0.99), mean);
    }

    private static double q(double[] sorted, double p) {
        return sorted[(int) Math.round((sorted.length - 1) * p)];
    }
}
