"""Exercise the real prediction Service and observe the Prometheus rule on the VM."""
import base64
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def k(*args):
    return subprocess.check_output(
        ["/usr/local/bin/k3s", "kubectl", "-n", "default", *args], text=True
    ).strip()


def service(name, port):
    ip = k("get", "svc", name, "-o", "jsonpath={.spec.clusterIP}")
    return f"http://{ip}:{port}"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def get(url, headers=None):
    with urlopen(Request(url, headers=headers or {}), timeout=8) as response:
        return json.load(response)


def log(*values):
    print(datetime.now(timezone.utc).isoformat(timespec="seconds"), *values, flush=True)


prom = service("heart-prometheus", 9090)
grafana = service("heart-grafana", 3000)
api = service("heart", 5000)
password = base64.b64decode(k("get", "secret", "heart-grafana-admin",
                              "-o", "jsonpath={.data.password}"))
auth = {"Authorization": "Basic " + base64.b64encode(b"admin:" + password).decode()}
proxy = grafana + "/api/datasources/proxy/uid/heart-prom"
counter = 'heart_requests_total{job="heart",status="400"}'
window = 'sum(increase(' + counter + '[1m]))'


def query(expr, via_grafana=False):
    endpoint = proxy if via_grafana else prom
    result = get(endpoint + "/api/v1/query?" + urlencode({"query": expr}),
                 auth if via_grafana else None)["data"]["result"]
    return float(result[0]["value"][1]) if result else None


def state():
    groups = get(prom + "/api/v1/rules")["data"]["groups"]
    rule = next(r for group in groups for r in group["rules"] if r["name"] == "HeartRejected")
    require(rule["health"] == "ok", "HeartRejected rule unavailable")
    return rule["state"]


def observe(expected, timeout, count=None):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = query(window)
        status = state()
        total = query("sum(" + counter + ")")
        if status == expected and value is not None and (expected == "firing" or value == 0):
            require(query('sum(up{job="heart"})') == 2, "Missing target")
            if count is not None:
                require(total == count, "Other requests or a counter reset affected the test")
            log("HeartRejected", status, "400_total", total, "increase_1m", round(value, 3))
            return total
        time.sleep(2)
    raise TimeoutError(f"Expected {expected}, observed {status} / {value}")


def post(data):
    request = Request(api + "/predict", data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, json.load(exc)


def predict():
    code, result = post(Path("example.json").read_bytes())
    require(code == 200 and result["model_version"] == get(api + "/model-card")["model_version"],
            "Prediction failed")
    log("Valid prediction", code, result["prediction"], result["model_version"][:12])


def dashboard():
    log("Grafana", get(grafana + "/api/health")["version"])
    try:
        board = get(grafana + "/api/dashboards/uid/heart", auth)["dashboard"]
    except HTTPError as exc:
        if exc.code != 404:
            raise
        board = get(grafana + "/apis/dashboard.grafana.app/v1beta1/namespaces/default/dashboards/heart", auth)["spec"]
    log("Dashboard", board["title"], len(board["panels"]), "panels")
    require(len(board["panels"]) == 6, "Dashboard incomplete")
    require(query('sum(up{job="heart"})', True) == 2, "Grafana datasource not ready")
    log("Grafana datasource OK, 2 targets")


def drill():
    predict()
    baseline = observe("inactive", 100)
    started = time.monotonic()
    codes = [post(b"{}")[0] for _ in range(5)]
    elapsed = time.monotonic() - started
    log("POST /predict", codes, round(elapsed, 3), "seconds")
    require(codes == [400] * 5 and elapsed < 60, "Expected five HTTP 400 responses")
    observe("firing", 45, baseline + 5)
    firing = query('max(ALERTS{alertname="HeartRejected",alertstate="firing"})', True)
    require(firing == 1, "Grafana did not see firing alert")
    log("Grafana ALERTS firing", firing)
    observe("inactive", 100, baseline + 5)
    require(query('max(ALERTS{alertname="HeartRejected",alertstate="firing"}) or vector(0)', True) == 0,
            "Grafana still sees a firing alert")
    log("Grafana ALERTS firing", 0)
    predict()


log("Prometheus", get(prom + "/api/v1/status/buildinfo")["data"]["version"])
for _ in range(30):
    if query('sum(up{job="heart"})') == 2:
        break
    time.sleep(2)
else:
    raise RuntimeError("Expected two healthy API replicas")
dashboard()
if sys.argv[1] == "test":
    drill()
else:
    log("HeartRejected", state(), "last minute", query(window))
