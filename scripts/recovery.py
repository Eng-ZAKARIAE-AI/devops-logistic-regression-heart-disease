"""Run on heart-k3s through Azure Run Command. Only operate on the heart Deployment."""
import json
import subprocess
import sys
import time

PREFIX = "ghcr.io/eng-zakariae-ai/devops-logistic-regression-heart-disease@"


def kubectl(*args):
    return subprocess.check_output(
        ["/usr/local/bin/k3s", "kubectl", "-n", "default", *args], text=True
    ).strip()


def get(*args):
    return json.loads(kubectl("get", *args, "-o", "json"))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def revision(obj):
    return int(obj["metadata"]["annotations"]["deployment.kubernetes.io/revision"])


def image(obj):
    return obj["spec"]["template"]["spec"]["containers"][0]["image"]


def owned_by(obj, uid):
    return any(ref["uid"] == uid and ref.get("controller")
               for ref in obj["metadata"].get("ownerReferences", []))


def ready_pods(owner, expected, timeout=180):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        ready = {}
        for pod in get("pods", "-l", "app=heart")["items"]:
            meta = pod["metadata"]
            if meta.get("deletionTimestamp") or not owned_by(pod, owner):
                continue
            for container in pod["status"].get("containerStatuses", []):
                if container["name"] == "heart" and container["ready"]:
                    require(container["imageID"].endswith(expected), "Unexpected pod image")
                    ready[meta["uid"]] = meta["name"]
        if len(ready) == 2:
            print("READY", expected, ready, flush=True)
            return ready
        time.sleep(3)
    raise RuntimeError("Did not find two ready replicas")


def run(mode, current, previous):
    require(mode in ("replace", "rollback") and current != previous, "Invalid request")
    deployment = get("deployment", "heart")
    require(deployment["spec"]["replicas"] == 2 and image(deployment) == PREFIX + current,
            "Unexpected deployment")
    sets = {revision(rs): rs for rs in get("rs", "-l", "app=heart")["items"]
            if owned_by(rs, deployment["metadata"]["uid"])}
    active = revision(deployment)
    target = max(rev for rev in sets if rev < active)
    require(image(sets[active]) == PREFIX + current and image(sets[target]) == PREFIX + previous,
            "Unexpected revision history")
    print("History", active, current, "previous", target, previous, flush=True)
    owner = sets[active]["metadata"]["uid"]
    before = ready_pods(owner, current, timeout=30)
    if mode == "replace":
        uid, name = next(iter(before.items()))
        print("Delete one", name, uid, flush=True)
        print(kubectl("delete", "pod", name, "--timeout=90s"))
        after = ready_pods(owner, current)
        require(set(before) - set(after) == {uid}, "Unexpected pod replacement")
        print("Replacement", after[next(iter(set(after) - set(before)))])
    else:
        require(revision(get("deployment", "heart")) == active, "Revision changed")
        print(kubectl("rollout", "undo", "deployment/heart", f"--to-revision={target}"))
        print(kubectl("rollout", "status", "deployment/heart", "--timeout=240s"))
        restored = get("deployment", "heart")
        require(image(restored) == PREFIX + previous, "Rollback image mismatch")
        ready_pods(sets[target]["metadata"]["uid"], previous)
        print("Restored revision", revision(restored), flush=True)


if __name__ == "__main__":
    run(*sys.argv[1:])
