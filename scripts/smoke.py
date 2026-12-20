import json
import sys
from pathlib import Path

import requests

base = sys.argv[1].rstrip("/")
sample = json.loads(Path("example.json").read_text())
assert requests.get(base + "/health", timeout=10).json()["model_loaded"]
card = requests.get(base + "/model-card", timeout=10).json()
if len(sys.argv) > 2:
    assert card.get("release_commit", card["git_commit"]) == sys.argv[2]
for body, expected in [(sample, 200), ({}, 400), (sample, 200)]:
    response = requests.post(base + "/predict", json=body, timeout=10)
    print(response.status_code, response.text)
    assert response.status_code == expected
    if expected == 200:
        assert response.json()["model_version"] == card["model_version"]
        assert response.json()["prediction"] in (0, 1)
