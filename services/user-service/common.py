import os, time, json, logging, sqlite3
from flask import Flask, request, jsonify, g, Response

SERVICE = os.environ.get("SERVICE_NAME", "service")
VERSION = os.environ.get("APP_VERSION", "1.0.0")
logging.basicConfig(level=os.environ.get("LOG_LEVEL","INFO"),
    format='{"ts":"%(asctime)s","level":"%(levelname)s","service":"'+SERVICE+'","msg":"%(message)s"}')
log = logging.getLogger(SERVICE)
_METRICS = {"requests": {}, "errors": 0, "latency_sum": 0.0, "latency_count": 0,
            "buckets": {0.05:0,0.1:0,0.25:0,0.5:0,1.0:0,2.5:0,float("inf"):0}}

def install_common(app, ready_check=None):
    @app.before_request
    def _start(): g.t0 = time.time()
    @app.after_request
    def _record(resp):
        dt = time.time() - getattr(g, "t0", time.time())
        key = (request.method, request.path, resp.status_code)
        _METRICS["requests"][key] = _METRICS["requests"].get(key, 0) + 1
        if resp.status_code >= 500: _METRICS["errors"] += 1
        _METRICS["latency_sum"] += dt; _METRICS["latency_count"] += 1
        for b in _METRICS["buckets"]:
            if dt <= b: _METRICS["buckets"][b] += 1
        log.info(f"{request.method} {request.path} -> {resp.status_code} in {dt*1000:.1f}ms")
        return resp
    @app.route("/health")
    def health(): return jsonify(status="ok", service=SERVICE, version=VERSION)
    @app.route("/ready")
    def ready():
        ok, detail = (ready_check() if ready_check else (True, "ready"))
        return jsonify(status="ready" if ok else "not-ready", service=SERVICE, detail=detail), (200 if ok else 503)
    @app.route("/version")
    def version(): return jsonify(service=SERVICE, version=VERSION)
    @app.route("/metrics")
    def metrics():
        lines = ["# HELP http_requests_total Total HTTP requests by method, path and status.",
                 "# TYPE http_requests_total counter"]
        for (m,p,s),v in sorted(_METRICS["requests"].items()):
            lines.append(f'http_requests_total{{service="{SERVICE}",method="{m}",path="{p}",status="{s}"}} {v}')
        lines += ["# HELP http_errors_total Total 5xx responses.", "# TYPE http_errors_total counter",
                  f'http_errors_total{{service="{SERVICE}"}} {_METRICS["errors"]}',
                  "# HELP http_request_duration_seconds Request latency histogram.",
                  "# TYPE http_request_duration_seconds histogram"]
        for b,v in _METRICS["buckets"].items():
            le = "+Inf" if b == float("inf") else str(b)
            lines.append(f'http_request_duration_seconds_bucket{{service="{SERVICE}",le="{le}"}} {v}')
        lines.append(f'http_request_duration_seconds_sum{{service="{SERVICE}"}} {_METRICS["latency_sum"]:.6f}')
        lines.append(f'http_request_duration_seconds_count{{service="{SERVICE}"}} {_METRICS["latency_count"]}')
        lines += ["# HELP app_info Application build information.", "# TYPE app_info gauge",
                  f'app_info{{service="{SERVICE}",version="{VERSION}"}} 1']
        return Response("\n".join(lines)+"\n", mimetype="text/plain; version=0.0.4")
    @app.errorhandler(404)
    def nf(e): return jsonify(error="not found", path=request.path), 404
    @app.errorhandler(500)
    def ise(e): return jsonify(error="internal server error"), 500
    return app

class DB:
    """PostgreSQL when DATABASE_URL starts with postgres, else local SQLite (dev/tests)."""
    def __init__(self, default_file):
        self.url = os.environ.get("DATABASE_URL", f"sqlite:///{default_file}")
        self.pg = self.url.startswith("postgres")
    def conn(self):
        if self.pg:
            import psycopg2, psycopg2.extras
            c = psycopg2.connect(self.url); return c
        path = self.url.replace("sqlite:///", "")
        c = sqlite3.connect(path); c.row_factory = sqlite3.Row; return c
    def q(self, sql):
        return sql.replace("?", "%s") if self.pg else sql
    def execute(self, sql, params=(), fetch=None):
        c = self.conn()
        try:
            cur = c.cursor()
            cur.execute(self.q(sql), params)
            rows = None
            if fetch == "all":
                cols = [d[0] for d in cur.description]
                rows = [dict(zip(cols, r)) if not isinstance(r, sqlite3.Row) else dict(r) for r in cur.fetchall()]
            elif fetch == "one":
                r = cur.fetchone()
                if r is not None:
                    cols = [d[0] for d in cur.description]
                    rows = dict(r) if isinstance(r, sqlite3.Row) else dict(zip(cols, r))
            c.commit(); return rows
        finally:
            c.close()
    def ping(self):
        try:
            self.execute("SELECT 1", fetch="one"); return True, "database reachable"
        except Exception as e:
            return False, f"database error: {e}"
