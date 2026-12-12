"""Send steady traffic to the Orders API so dashboards and alerts have data."""

import argparse
import json
import random
import time
import urllib.error
import urllib.request


def call(method: str, url: str, body: dict | None = None) -> int:
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except urllib.error.URLError:
        return 0


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--rps", type=float, default=5.0, help="requests per second")
    p.add_argument("--seconds", type=int, default=0, help="0 = run until Ctrl-C")
    a = p.parse_args()

    end = time.time() + a.seconds if a.seconds else None
    counts: dict[int, int] = {}
    try:
        while end is None or time.time() < end:
            if random.random() < 0.3:
                status = call("POST", f"{a.url}/orders",
                              {"item": random.choice(["widget", "gadget", "gizmo"]),
                               "quantity": random.randint(1, 5)})
            else:
                status = call("GET", f"{a.url}/orders?limit=10")
            counts[status] = counts.get(status, 0) + 1
            print(f"\rstatus counts: {dict(sorted(counts.items()))}", end="", flush=True)
            time.sleep(1 / a.rps)
    except KeyboardInterrupt:
        pass
    print()


if __name__ == "__main__":
    main()
