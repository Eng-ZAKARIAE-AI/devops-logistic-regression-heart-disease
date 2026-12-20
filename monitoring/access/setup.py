"""Configure a client-certificate-protected, viewer-only Grafana route on K3s."""
import base64
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import sys
from urllib.request import Request, urlopen

K = ["/usr/local/bin/k3s", "kubectl", "-n", "default"]
ROOT = Path("monitoring/access")


def k(*args, payload=None):
    return subprocess.check_output(K + list(args), input=payload, text=True).strip()


def apply(manifest):
    print(k("apply", "-f", "-", payload=manifest))


def encode(data):
    return base64.b64encode(data).decode()


def basic(data):
    return "Basic " + encode(data)


def secret(name):
    value = k("get", "secret", name, "--ignore-not-found", "-o", "json")
    return json.loads(value)["data"] if value else {}


def setup():
    k("get", "crd", "ingressroutetcps.traefik.io")
    ca = base64.b64decode(sys.argv[1], validate=True)
    subprocess.run(["openssl", "x509", "-noout", "-checkend", "3600"], input=ca, check=True)
    ip = k("get", "svc", "heart-grafana", "-o", "jsonpath={.spec.clusterIP}")
    token = basic(b"admin:" + base64.b64decode(secret("heart-grafana-admin")["password"]))

    def api(path, body=None, header=token):
        data = json.dumps(body).encode() if body else None
        req = Request(f"http://{ip}:3000/api/{path}", data=data,
                      headers={"Authorization": header, "Content-Type": "application/json"})
        with urlopen(req, timeout=10) as response:
            return json.load(response)

    name = "heart-viewer-tls"
    files = secret(name)
    if not files:
        pwd = secrets.token_urlsafe(36)
        login = "heart-demo-viewer"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-keyout", "server.key", "-out", "server.crt", "-days", "90",
                        "-subj", "/CN=grafana.heart.invalid",
                        "-addext", "subjectAltName=DNS:grafana.heart.invalid"], check=True,
                       stderr=subprocess.DEVNULL)
        api("admin/users", {"name": "Heart Viewer", "login": login,
                            "email": "viewer@heart.invalid", "password": pwd})
        header = basic(f"{login}:{pwd}".encode())
        if api("user", header=header)["isGrafanaAdmin"] or api("user/orgs", header=header)[0]["role"] != "Viewer":
            raise RuntimeError("Expected a Grafana Viewer")
        files = {key: encode(Path(key).read_bytes()) for key in ("server.crt", "server.key")}
        files["identity.conf"] = encode(f'proxy_set_header Authorization "{header}";'.encode())
    files["client-ca.crt"] = encode(ca)
    apply(json.dumps({"apiVersion": "v1", "kind": "Secret", "metadata": {"name": name}, "data": files}))
    conf = (ROOT / "viewer.conf").read_text()
    apply(json.dumps({"apiVersion": "v1", "kind": "ConfigMap",
                      "metadata": {"name": "heart-viewer-config"}, "data": {"viewer.conf": conf}}))
    version = hashlib.sha256(ca + conf.encode()).hexdigest()[:16]
    apply((ROOT / "gateway.yaml").read_text().replace("GATEWAY_HASH", version))
    print(k("rollout", "status", "deployment/heart-viewer", "--timeout=150s"))
    apply(json.dumps({"apiVersion": "v1", "kind": "ConfigMap",
                      "metadata": {"name": "heart-grafana-config"},
                      "data": {"dashboard.json": Path("monitoring/dashboard.json").read_text()}}))
    print("PUBLIC_SERVER_CERT=" + files["server.crt"])


if __name__ == "__main__":
    setup()
