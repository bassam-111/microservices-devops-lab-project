#!/usr/bin/env python3
"""Stdlib-only load generator (no Locust needed) for the HPA demo and the
performance-evaluation experiment. Ramps through workload levels and reports
throughput + latency percentiles per level.

Example:
  python3 load/load_test.py --url http://localhost:5000 --levels 10,50,100 --duration 20
"""
import argparse, concurrent.futures, statistics, time, urllib.request, urllib.error

def one_request(url):
    t0 = time.time()
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            r.read(); return (time.time() - t0) * 1000, r.status
    except Exception:
        return (time.time() - t0) * 1000, 0

def run_level(url, concurrency, duration):
    latencies, errors, deadline = [], 0, time.time() + duration
    def worker():
        out = []
        while time.time() < deadline:
            out.append(one_request(url))
        return out
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
        for batch in pool.map(lambda _: worker(), range(concurrency)):
            for ms, status in batch:
                latencies.append(ms)
                if status != 200: errors += 1
    latencies.sort()
    pct = lambda p: latencies[min(len(latencies) - 1, int(len(latencies) * p))]
    return {
        "concurrency": concurrency, "requests": len(latencies), "errors": errors,
        "rps": round(len(latencies) / duration, 1),
        "mean_ms": round(statistics.mean(latencies), 1),
        "p50_ms": round(pct(0.50), 1), "p95_ms": round(pct(0.95), 1),
        "p99_ms": round(pct(0.99), 1), "max_ms": round(latencies[-1], 1),
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5000")
    ap.add_argument("--levels", default="10,50,100", help="comma-separated concurrency levels")
    ap.add_argument("--duration", type=int, default=20, help="seconds per level")
    args = ap.parse_args()
    print(f"Load test target: {args.url}  ({args.duration}s per level)")
    print(f"{'Users':>6} {'Requests':>9} {'Errors':>7} {'Req/s':>8} {'Mean':>8} {'p50':>8} {'p95':>8} {'p99':>8} {'Max':>8}   (latency ms)")
    for level in [int(x) for x in args.levels.split(",")]:
        r = run_level(args.url, level, args.duration)
        print(f"{r['concurrency']:>6} {r['requests']:>9} {r['errors']:>7} {r['rps']:>8} "
              f"{r['mean_ms']:>8} {r['p50_ms']:>8} {r['p95_ms']:>8} {r['p99_ms']:>8} {r['max_ms']:>8}", flush=True)

if __name__ == "__main__":
    main()
