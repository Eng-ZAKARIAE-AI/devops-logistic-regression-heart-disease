"""Restore only an accepted main-branch snapshot, never an artifact from a PR."""
import json
import os
from pathlib import Path
import subprocess


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    runs = json.loads(output("gh", "api", f"repos/{repo}/actions/workflows/ci.yml/runs?branch=main&event=push&status=success&per_page=50"))
    source = None
    for run in runs["workflow_runs"]:
        items = json.loads(output("gh", "api", f"repos/{repo}/actions/runs/{run['id']}/artifacts" ))["artifacts"]
        if any(item["name"] == "mlflow-state" for item in items):
            source = str(run["id"])
            break
    if source:
        print("Restore MLflow and model from main run", source, flush=True)
        subprocess.run(["gh", "run", "download", source, "-n", "mlflow-state"], check=True)
        if not Path("experiments.db").is_file():
            raise RuntimeError("Missing MLflow database")
    else:
        print("Initial registration on D1")
        if "dataset_version: D1" not in Path("data/heart.data.dvc").read_text():
            raise RuntimeError("Missing history: restore a trusted main snapshot first")
    base = os.environ.get("BASE_SHA")
    train = True
    if source and base and base.strip("0"):
        changes = output("git", "diff", "--name-only", base, "HEAD", "--",
                         "src", "training.json", "data", ".dvc", "requirements.txt")
        train = bool(changes)
    if not train:
        print("No ML input change. Reuse registered model without training.")
    with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
        print(f"train={str(train).lower()}", file=stream)


if __name__ == "__main__":
    main()
