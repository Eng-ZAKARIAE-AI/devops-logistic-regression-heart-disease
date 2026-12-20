import time
from threading import Thread
import subprocess
import sys

import psutil
from werkzeug.serving import make_server
from api.server import app, sample

server = make_server("127.0.0.1", 5071, app)
Thread(target=server.serve_forever, daemon=True).start()
url = "http://127.0.0.1:5071"
with app.test_client() as client:
    start = time.perf_counter()
    for _ in range(100):
        assert client.post("/predict", json=sample).status_code == 200
    print("ms/request", (time.perf_counter()-start)*10, "RSS MiB", psutil.Process().memory_info().rss/2**20)
for script in ["smoke", "browser_test"]:
    subprocess.run([sys.executable, f"scripts/{script}.py", url], check=True)
server.shutdown()
