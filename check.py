"""
Compares the workflow's answers (results/results.json) with the labels written down
before the first run (data/expected.json). The five labels from VertoDigital's brief
are marked, so the demo can answer "does your workflow agree with us?" in one screen.

Run:  python check.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def main() -> int:
    expected = json.loads((ROOT / "data" / "expected.json").read_text(encoding="utf-8"))
    results = {str(r["id"]): r for r in json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))}

    category_hits = route_hits = verto_hits = verto_total = 0
    print(f"{'#':>3}  {'expected':<11} {'got':<13} {'route exp/got':<26} source")
    for id_, exp in expected.items():
        if id_.startswith("_"):
            continue
        got = results.get(id_, {})
        cat_ok = got.get("category") == exp["category"]
        route_ok = got.get("route") == exp["route"]
        category_hits += cat_ok
        route_hits += route_ok
        if exp["source"] == "verto":
            verto_total += 1
            verto_hits += cat_ok
        mark = "ok " if cat_ok else "XX "
        routes = f"{exp['route']}/{got.get('route')}" + ("" if route_ok else " !")
        print(f"{id_:>3}  {exp['category']:<11} {mark}{str(got.get('category')):<10} {routes:<26} {exp['source']}")

    n = len([k for k in expected if not k.startswith("_")])
    print(f"\nVertoDigital's 5 labels: {verto_hits}/{verto_total} agree")
    print(f"All 12 categories: {category_hits}/{n}   All 12 routes: {route_hits}/{n}")
    return 0 if category_hits == n else 1


if __name__ == "__main__":
    sys.exit(main())
