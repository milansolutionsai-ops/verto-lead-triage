"""
Compares the workflow's answers (results/results.json) with the labels written down
before the first run (data/expected.json). The five labels from VertoDigital's brief
are marked, so the demo can answer "does your workflow agree with us?" in one screen.

Run:  python check.py
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", default="data/expected.json")
    parser.add_argument("--results", default="results/results.json")
    args = parser.parse_args()
    expected = json.loads((ROOT / args.expected).read_text(encoding="utf-8"))
    results = {str(r["id"]): r for r in json.loads((ROOT / args.results).read_text(encoding="utf-8"))}

    category_hits = route_hits = verto_hits = verto_total = 0
    print(f"{'#':>3}  {'expected':<11} {'got':<13} {'route exp/got':<26} source")
    for id_, exp in expected.items():
        if id_.startswith("_"):
            continue
        got = results.get(id_, {})
        # An expected value can be one answer or a list of answers I'd accept.
        ok_cats = exp["category"] if isinstance(exp["category"], list) else [exp["category"]]
        ok_routes = exp["route"] if isinstance(exp["route"], list) else [exp["route"]]
        cat_ok = got.get("category") in ok_cats
        route_ok = got.get("route") in ok_routes
        if "duplicate_of" in exp:
            cat_ok = cat_ok and f"duplicate_of_{exp['duplicate_of']}" in got.get("flags", [])
        category_hits += cat_ok
        route_hits += route_ok
        if exp["source"] == "verto":
            verto_total += 1
            verto_hits += cat_ok
        mark = "ok " if cat_ok else "XX "
        routes = f"{'|'.join(ok_routes)}/{got.get('route')}" + ("" if route_ok else " !")
        print(f"{id_:>3}  {'|'.join(ok_cats):<11} {mark}{str(got.get('category')):<10} {routes:<26} {exp.get('why', exp['source'])}")

    n = len([k for k in expected if not k.startswith("_")])
    if verto_total:
        print(f"\nVertoDigital's {verto_total} labels: {verto_hits}/{verto_total} agree")
    print(f"Categories: {category_hits}/{n}   Routes: {route_hits}/{n}")
    return 0 if category_hits == n and route_hits == n else 1


if __name__ == "__main__":
    sys.exit(main())
