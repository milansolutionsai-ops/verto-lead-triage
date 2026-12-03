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


def as_list(value):
    """An expected value can be one answer or a list of answers I'd accept."""
    return value if isinstance(value, list) else [value]


def compare(expected_path: Path, results_path: Path) -> list[dict]:
    """One row per expected submission: what was expected, what came back, and whether it matches."""
    expected = json.loads(Path(expected_path).read_text(encoding="utf-8"))
    results = {str(r["id"]): r for r in json.loads(Path(results_path).read_text(encoding="utf-8"))}
    rows = []
    for id_, exp in expected.items():
        if id_.startswith("_"):
            continue
        got = results.get(id_, {})
        ok_cats, ok_routes = as_list(exp["category"]), as_list(exp["route"])
        cat_ok = got.get("category") in ok_cats
        if "duplicate_of" in exp:
            cat_ok = cat_ok and f"duplicate_of_{exp['duplicate_of']}" in got.get("flags", [])
        rows.append({"id": id_, "exp": exp, "got": got, "ok_cats": ok_cats, "ok_routes": ok_routes,
                     "cat_ok": cat_ok, "route_ok": got.get("route") in ok_routes})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", default="data/expected.json")
    parser.add_argument("--results", default="results/results.json")
    args = parser.parse_args()
    rows = compare(ROOT / args.expected, ROOT / args.results)

    print(f"{'#':>3}  {'expected':<11} {'got':<13} {'route exp/got':<26} source")
    for r in rows:
        mark = "ok " if r["cat_ok"] else "XX "
        routes = f"{'|'.join(r['ok_routes'])}/{r['got'].get('route')}" + ("" if r["route_ok"] else " !")
        print(f"{r['id']:>3}  {'|'.join(r['ok_cats']):<11} {mark}{str(r['got'].get('category')):<10} "
              f"{routes:<26} {r['exp'].get('why', r['exp']['source'])}")

    verto = [r for r in rows if r["exp"]["source"] == "verto"]
    cats, routes, n = sum(r["cat_ok"] for r in rows), sum(r["route_ok"] for r in rows), len(rows)
    if verto:
        print(f"\nVertoDigital's {len(verto)} labels: {sum(r['cat_ok'] for r in verto)}/{len(verto)} agree")
    print(f"Categories: {cats}/{n}   Routes: {routes}/{n}")
    return 0 if cats == n and routes == n else 1


if __name__ == "__main__":
    sys.exit(main())
