"""Inject or clear a fault in the Orders API.

Examples:
  python chaos/break.py latency --ms 1500
  python chaos/break.py errors --rate 0.3
  python chaos/break.py db
  python chaos/break.py clear
"""

import argparse
import json
import urllib.request


def post(url: str, body: dict) -> dict:
    req = urllib.request.Request(
        f"{url}/admin/fault",
        data=json.dumps(body).encode(),
        headers={"content-type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read())


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://localhost:8000")
    sub = p.add_subparsers(dest="kind", required=True)
    lat = sub.add_parser("latency")
    lat.add_argument("--ms", type=int, default=1500)
    err = sub.add_parser("errors")
    err.add_argument("--rate", type=float, default=0.3)
    sub.add_parser("db")
    sub.add_parser("clear")
    a = p.parse_args()

    body = {"latency_ms": 0, "error_rate": 0.0, "db_down": False}
    if a.kind == "latency":
        body["latency_ms"] = a.ms
    elif a.kind == "errors":
        body["error_rate"] = a.rate
    elif a.kind == "db":
        body["db_down"] = True
    print(json.dumps(post(a.url, body), indent=2))


if __name__ == "__main__":
    main()
