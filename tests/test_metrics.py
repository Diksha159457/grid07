import json
import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

import pytest

from grid07.api import Grid07RequestHandler
from grid07.metrics import MetricsRecorder, percentile


def test_percentile_nearest_rank():
    samples = [float(n) for n in range(1, 101)]
    assert percentile(samples, 50) == 50.0
    assert percentile(samples, 95) == 95.0
    assert percentile([], 95) == 0.0


def test_recorder_counts_errors_and_windows():
    recorder = MetricsRecorder(window_size=3)
    for latency in (10.0, 20.0, 30.0, 40.0):
        recorder.record("POST /route", 200, latency)
    recorder.record("POST /route", 400, 50.0)
    stats = recorder.snapshot()["endpoints"]["POST /route"]
    assert stats["requests"] == 5
    assert stats["errors"] == 1
    assert stats["max_ms"] == 50.0  # window keeps only the last 3 samples
    assert stats["p50_ms"] == 40.0


@pytest.fixture()
def server():
    Grid07RequestHandler.metrics.reset()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Grid07RequestHandler)
    httpd.quiet = True
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd.server_address[1]
    httpd.shutdown()
    httpd.server_close()


def _request(port, method, path, body=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=10)
    headers = {"Content-Type": "application/json"} if body is not None else {}
    conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
    response = conn.getresponse()
    payload = response.read()
    conn.close()
    return response.status, payload


def test_metrics_endpoint_tracks_requests_and_errors(server):
    _request(server, "POST", "/route", {"post": "The Fed held rates steady."})
    _request(server, "POST", "/route", {"post": ""})  # 400: empty field
    _request(server, "POST", "/does-not-exist", {})
    status, payload = _request(server, "GET", "/metrics")
    assert status == 200
    data = json.loads(payload)
    route = data["endpoints"]["POST /route"]
    assert route["requests"] == 2
    assert route["errors"] == 1
    assert route["p95_ms"] >= route["p50_ms"] >= 0
    assert data["endpoints"]["POST (other)"]["errors"] == 1
    assert data["total_requests"] == 3


def test_dashboard_page_is_served(server):
    status, payload = _request(server, "GET", "/dashboard")
    assert status == 200
    assert b"Live API metrics" in payload
