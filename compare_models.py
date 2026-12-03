"""
Runs the same submissions through several models and puts accuracy and cost side by side,
so the model choice is made on numbers, not on feel.

Each model runs both test sets (the brief's 12 and my 17 harder cases) a few times, because
the same model can answer a judgement call differently from one run to the next.

Run:  python compare_models.py                 (Haiku, Sonnet, Opus, 3 runs each)
      python compare_models.py --runs 1 --models claude-haiku-5-5
      python compare_models.py --backup        (also runs the backup provider, via --simulate-outage)
Writes comparison/summary.md and the raw results under comparison/.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SETS = {
    "brief": ("data/submissions.json", "data/expected.json"),
    "edge": ("data/edge_cases.json", "data/edge_expected.json"),
}


def score(expected_path: Path, results_path: Path) -> tuple[int, int, int]:
    """(categories right, routes right, total), using the same rules as check.py."""
    sys.path.insert(0, str(ROOT))
    from check import compare
    rows = compare(expected_path, results_path)
    return sum(r["cat_ok"] for r in rows), sum(r["route_ok"] for r in rows), len(rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"])
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--backup", action="store_true", help="also measure the backup provider")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    plans = [(m, []) for m in args.models] + ([("backup", ["--simulate-outage"])] if args.backup else [])
    table = []
    for label, extra in plans:
        row = {"model": label, "brief": [], "edge": [], "per_100": [], "per_draft": [], "seconds": []}
        for run in range(1, args.runs + 1):
            for set_name, (inp, exp) in SETS.items():
                out = f"comparison/{label.replace('/', '_')}/{set_name}-{run}"
                cmd = [sys.executable, "triage.py", "--no-slack", "--input", inp, "--out", out] + extra
                if label != "backup":
                    cmd += ["--model", label]
                print(f"{label} {set_name} run {run} ...", flush=True)
                done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
                if done.returncode:
                    print(done.stdout[-500:], done.stderr[-500:])
                    return 1
                summary = json.loads((ROOT / out / "summary.json").read_text(encoding="utf-8"))
                if label == "backup":
                    row["model"] = f"{summary['backup_model']} (backup)"
                row[set_name].append(score(ROOT / exp, ROOT / out / "results.json"))
                row["per_100"].append(summary["triage_cost_per_100_usd"])
                if summary["cost_per_draft_usd"]:
                    row["per_draft"].append(summary["cost_per_draft_usd"])
                row["seconds"].append(summary["seconds"] / summary["submissions"])
        table.append(row)

    def results(runs):  # "12/12, 12/12, 11/12" for categories, routes shown separately
        return ", ".join(f"{c}/{n}" for c, _, n in runs), ", ".join(f"{r}/{n}" for _, r, n in runs)

    def avg(xs):
        return sum(xs) / len(xs) if xs else 0

    lines = [f"Runs per model: {args.runs}. Each run = the brief's 12 + the 17 edge cases.", "",
             "| Model | Brief categories | Brief routes | Edge categories | Edge routes | Triage per 100 | Per reply draft | Seconds per lead |",
             "|---|---|---|---|---|---|---|---|"]
    for row in table:
        bc, br = results(row["brief"])
        ec, er = results(row["edge"])
        lines.append(f"| {row['model']} | {bc} | {br} | {ec} | {er} | ${avg(row['per_100']):.3f} | "
                     f"${avg(row['per_draft']):.4f} | {avg(row['seconds']):.1f} |")
    text = "\n".join(lines) + "\n"
    (ROOT / "comparison").mkdir(exist_ok=True)
    (ROOT / "comparison" / "summary.md").write_text(text, encoding="utf-8")
    print("\n" + text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
