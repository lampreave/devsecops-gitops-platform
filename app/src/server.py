"""Minimal, zero-external-dependency HTTP service for DevSecOps & GitOps demos.

Exposes:
  - GET /             HTML Status Dashboard (browsers) or JSON service info (API clients)
  - GET /ui           HTML Status Dashboard (strict SHA-256 CSP, zero external assets)
  - GET /healthz      Liveness probe
  - GET /readyz       Readiness probe
  - GET /api/v1/info  Service metadata & runtime security posture (JSON)
  - GET /metrics      Prometheus text exposition metrics
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import logging
import os
import signal
import socket
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format='{"timestamp":"%(asctime)s","level":"%(levelname)s","message":"%(message)s"}',
    stream=sys.stdout,
)
LOGGER = logging.getLogger("demo-service")

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
APP_ENV = os.getenv("APP_ENV", "dev")
START_TIME = time.monotonic()

_METRICS_LOCK = threading.Lock()
_REQUEST_COUNTS: dict[tuple[str, int], int] = {}
_READY = True

_DASHBOARD_CSS = """
:root {
  --bg: #070d19;
  --surface: #0f172a;
  --surface-2: #111c33;
  --border: #1e293b;
  --text: #f8fafc;
  --muted: #94a3b8;
  --cyan: #22d3ee;
  --emerald: #34d399;
  --amber: #fbbf24;
  --purple: #a78bfa;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  background: radial-gradient(circle at 15% 15%, rgba(34,211,238,0.12), transparent 40%),
              radial-gradient(circle at 85% 85%, rgba(16,185,129,0.12), transparent 40%),
              var(--bg);
  color: var(--text);
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2rem 1rem;
  line-height: 1.5;
}
.card {
  width: 100%;
  max-width: 820px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 18px;
  overflow: hidden;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
}
.topbar {
  height: 4px;
  background: linear-gradient(90deg, var(--cyan), var(--emerald), var(--purple));
}
.header {
  padding: 1.75rem 2rem 1.25rem;
  border-bottom: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.title-group h1 {
  font-size: 1.5rem;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.title-group p {
  color: var(--muted);
  font-size: 0.9rem;
  margin-top: 0.2rem;
}
.badges { display: flex; gap: 0.5rem; flex-wrap: wrap; }
.badge {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.3rem 0.7rem;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface-2);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.badge-ok { color: var(--emerald); border-color: rgba(52,211,153,0.4); }
.badge-env { color: var(--cyan); border-color: rgba(34,211,238,0.4); }
.badge-warn { color: var(--amber); border-color: rgba(251,191,36,0.4); }
.body { padding: 1.75rem 2rem; display: grid; gap: 1.5rem; }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 0.9rem;
}
.metric {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 1rem;
}
.metric-label {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
}
.metric-value {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 1.08rem;
  font-weight: 700;
  margin-top: 0.35rem;
  color: var(--text);
  word-break: break-all;
}
.section-title {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--cyan);
  margin-bottom: 0.75rem;
}
.posture-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.65rem;
}
.posture-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.65rem 0.9rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  font-size: 0.86rem;
}
.posture-key { color: var(--muted); }
.posture-val {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.78rem;
  font-weight: 700;
}
.ok { color: var(--emerald); }
.info { color: var(--cyan); }
.warn { color: var(--amber); }
.endpoints {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}
.endpoint {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.8rem;
  color: var(--text);
  text-decoration: none;
  background: var(--surface-2);
  border: 1px solid var(--border);
  padding: 0.45rem 0.85rem;
  border-radius: 8px;
}
.endpoint:hover { border-color: var(--cyan); color: var(--cyan); }
.footer {
  padding: 1rem 2rem;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.5rem;
  font-size: 0.78rem;
  color: var(--muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}
""".strip()

_STYLE_SHA256 = base64.b64encode(
    hashlib.sha256(_DASHBOARD_CSS.encode("utf-8")).digest()
).decode("ascii")

_HTML_CSP = (
    f"default-src 'none'; style-src 'sha256-{_STYLE_SHA256}'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
_API_CSP = "default-src 'none'; frame-ancestors 'none'"


def _is_readonly_rootfs() -> bool:
    try:
        stat = os.statvfs("/")
        return bool(stat.f_flag & getattr(os, "ST_RDONLY", 1))
    except OSError:
        return False


def _total_requests() -> int:
    with _METRICS_LOCK:
        return sum(_REQUEST_COUNTS.values())


def get_service_info() -> dict[str, Any]:
    uid = os.geteuid() if hasattr(os, "geteuid") else -1
    return {
        "service": "demo-service",
        "version": APP_VERSION,
        "environment": APP_ENV,
        "hostname": socket.gethostname(),
        "uptime_seconds": round(max(0.0, time.monotonic() - START_TIME), 2),
        "requests_total": _total_requests(),
        "ready": _READY,
        "security_posture": {
            "uid": uid,
            "non_root": uid != 0,
            "readonly_rootfs": _is_readonly_rootfs(),
            "zero_external_deps": True,
            "strict_csp": True,
        },
    }


def _record_metric(path: str, status: int) -> None:
    with _METRICS_LOCK:
        key = (path, status)
        _REQUEST_COUNTS[key] = _REQUEST_COUNTS.get(key, 0) + 1


def render_prometheus_metrics() -> str:
    uptime = max(0.0, time.monotonic() - START_TIME)
    lines = [
        "# HELP demo_service_uptime_seconds Process uptime in seconds.",
        "# TYPE demo_service_uptime_seconds gauge",
        f"demo_service_uptime_seconds {uptime:.2f}",
        "# HELP demo_service_http_requests_total Total HTTP requests processed.",
        "# TYPE demo_service_http_requests_total counter",
    ]
    with _METRICS_LOCK:
        for (path, status), count in sorted(_REQUEST_COUNTS.items()):
            safe_path = path.replace('"', "")
            lines.append(
                f'demo_service_http_requests_total{{path="{safe_path}",status="{status}"}} {count}'
            )
    return "\n".join(lines) + "\n"


def render_status_dashboard() -> str:
    info = get_service_info()
    posture = info["security_posture"]
    env_escaped = html.escape(str(info["environment"]))
    version_escaped = html.escape(str(info["version"]))
    host_escaped = html.escape(str(info["hostname"]))
    ready_badge = "badge-ok" if info["ready"] else "badge-warn"
    ready_label = "READY" if info["ready"] else "DRAINING"
    non_root_cls = "ok" if posture["non_root"] else "warn"
    non_root_txt = f"UID {posture['uid']} (NON-ROOT)" if posture["non_root"] else "UID 0 (ROOT)"
    ro_cls = "ok" if posture["readonly_rootfs"] else "info"
    ro_txt = "ENABLED" if posture["readonly_rootfs"] else "WRITABLE (LOCAL)"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>demo-service · DevSecOps &amp; GitOps Platform</title>
  <style>{_DASHBOARD_CSS}</style>
</head>
<body>
  <main class="card">
    <div class="topbar"></div>
    <header class="header">
      <div class="title-group">
        <h1>DevSecOps &amp; GitOps Platform</h1>
        <p>Hardened Reference Microservice · Zero External Dependencies</p>
      </div>
      <div class="badges">
        <span class="badge {ready_badge}">{ready_label}</span>
        <span class="badge badge-env">ENV: {env_escaped}</span>
      </div>
    </header>
    <section class="body">
      <div class="grid">
        <div class="metric">
          <div class="metric-label">Version</div>
          <div class="metric-value">v{version_escaped}</div>
        </div>
        <div class="metric">
          <div class="metric-label">Pod / Hostname</div>
          <div class="metric-value">{host_escaped}</div>
        </div>
        <div class="metric">
          <div class="metric-label">Uptime</div>
          <div class="metric-value">{info["uptime_seconds"]:.1f}s</div>
        </div>
        <div class="metric">
          <div class="metric-label">Requests Served</div>
          <div class="metric-value">{info["requests_total"]}</div>
        </div>
      </div>

      <div>
        <div class="section-title">Runtime Security Posture</div>
        <div class="posture-list">
          <div class="posture-item">
            <span class="posture-key">Container User</span>
            <span class="posture-val {non_root_cls}">{non_root_txt}</span>
          </div>
          <div class="posture-item">
            <span class="posture-key">Read-Only RootFS</span>
            <span class="posture-val {ro_cls}">{ro_txt}</span>
          </div>
          <div class="posture-item">
            <span class="posture-key">CSP Policy</span>
            <span class="posture-val ok">STRICT SHA-256</span>
          </div>
          <div class="posture-item">
            <span class="posture-key">External Runtime Deps</span>
            <span class="posture-val ok">0 PACKAGES</span>
          </div>
        </div>
      </div>

      <div>
        <div class="section-title">Platform Endpoints</div>
        <nav class="endpoints" aria-label="Service endpoints">
          <a class="endpoint" href="/api/v1/info">GET /api/v1/info</a>
          <a class="endpoint" href="/healthz">GET /healthz</a>
          <a class="endpoint" href="/readyz">GET /readyz</a>
          <a class="endpoint" href="/metrics">GET /metrics</a>
        </nav>
      </div>
    </section>
    <footer class="footer">
      <span>service=demo-service</span>
      <span>gitops=argocd · policy=kyverno · supply-chain=cosign+slsa</span>
    </footer>
  </main>
</body>
</html>
"""


class DemoHandler(BaseHTTPRequestHandler):
    """Hardened HTTP request handler with strict security response headers."""

    server_version = "demo-service"
    sys_version = ""

    def _send_security_headers(self, csp: str = _API_CSP) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", csp)
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_security_headers(_API_CSP)
        self.end_headers()
        self.wfile.write(body)
        _record_metric(self.path, int(status))

    def _send_text(
        self,
        status: HTTPStatus,
        body_text: str,
        content_type: str,
        csp: str = _API_CSP,
    ) -> None:
        body = body_text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self._send_security_headers(csp)
        self.end_headers()
        self.wfile.write(body)
        _record_metric(self.path, int(status))

    def _wants_html(self) -> bool:
        accept = self.headers.get("Accept", "")
        return "text/html" in accept.lower()

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/healthz":
            self._send_json(HTTPStatus.OK, {"status": "alive"})
        elif self.path == "/readyz":
            if _READY:
                self._send_json(HTTPStatus.OK, {"status": "ready"})
            else:
                self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"status": "draining"})
        elif self.path == "/ui" or (self.path == "/" and self._wants_html()):
            self._send_text(
                HTTPStatus.OK,
                render_status_dashboard(),
                "text/html; charset=utf-8",
                csp=_HTML_CSP,
            )
        elif self.path in ("/", "/api/v1/info"):
            self._send_json(HTTPStatus.OK, get_service_info())
        elif self.path == "/metrics":
            self._send_text(
                HTTPStatus.OK,
                render_prometheus_metrics(),
                "text/plain; version=0.0.4; charset=utf-8",
            )
        else:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        LOGGER.info("request client=%s msg=%s", self.client_address[0], format % args)


def create_server(host: str = "0.0.0.0", port: int = 8080) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), DemoHandler)


def main() -> None:
    global _READY
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", "8080"))
    server = create_server(host, port)

    def _handle_shutdown(signum: int, _frame: Any) -> None:
        global _READY
        LOGGER.info("shutdown signal=%s draining=true", signum)
        _READY = False
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _handle_shutdown)
    signal.signal(signal.SIGINT, _handle_shutdown)

    LOGGER.info("listening host=%s port=%s env=%s version=%s", host, port, APP_ENV, APP_VERSION)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        LOGGER.info("server stopped cleanly")


if __name__ == "__main__":
    main()
