"""Reproduce Table 5 and the USC-HAD true-class gains from frozen records.

Run python get_artifacts.py once, then python audits/class_omissions.py.
Use --root for another checkout containing revision6/ and --out for a new CSV.
The audit neither refits models nor changes the archived predictions or runs.
"""

import argparse
import csv
import gzip
import io
from itertools import product
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
POLICIES = {
    "fixed_75": "Fixed 75%",
    "horizon": "JRC",
    "hypergeom": "Bonferroni HG",
    "martingale": "Uniform-prior CS",
}
# The 480 and 960 ceilings both give N=480. Retain both as in the primary analysis.
DESIGN = set(product(POLICIES, (120, 240, 480, 960), range(40)))


def collect_fit(base, stem, records):
    """Count omissions using the candidate scores and the archived thresholds."""
    with np.load(base / "results" / "predictions" / f"{stem}.npz") as data:
        scores = 1.0 - data["test_p"]
        true_scores = np.sort(scores[np.arange(len(scores)), data["test_y"]])
    all_scores = np.sort(scores.ravel())
    windows = len(scores)
    seen = set()
    source = base / "evaluation" / f"{stem}_campaign.csv.gz"
    with gzip.open(source, "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            policy = row["policy"]
            if row["score"] != "LAC" or policy not in POLICIES or float(row["tolerance"]) != 0.5:
                continue
            ceiling = int(row["ceiling"])
            key = policy, ceiling, int(row["draw"])
            identity = "_".join(row[k] for k in ("dataset", "rep", "fold", "model"))
            if identity != stem or key in seen or key not in DESIGN or int(row["N"]) != min(480, ceiling):
                raise ValueError(f"Unexpected or duplicate record in {source}: {key}")
            seen.add(key)
            ref, upper = float(row["reference_q"]), float(row["upper"])
            # A common threshold makes these sets nested. Right insertion counts
            # scores <= q, including every tie at the threshold. Only one direction
            # of change (loss or gain) is possible within a run.
            removed = all_scores.searchsorted(ref, "right") - all_scores.searchsorted(upper, "right")
            delta = true_scores.searchsorted(ref, "right") - true_scores.searchsorted(upper, "right")
            if not abs(removed / windows + float(row["actual_inflation"])) < 1e-10:
                raise ValueError(f"Set-size change disagrees with {source}: {key}")
            records[policy].append((
                upper < ref, removed > 0, delta > 0, max(delta, 0) / windows, max(-delta, 0) / windows
            ))
    if seen != DESIGN:
        raise ValueError(f"Missing {len(DESIGN - seen)} records in {source}")


def summary(root):
    """Give windows equal weight within a run and then give runs equal weight."""
    records = {policy: [] for policy in POLICIES}
    for rep, fold, model in product(range(5), range(7), ("LR", "MR", "IT")):
        collect_fit(root / "revision6", f"uschad_{rep}_{fold}_{model}", records)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow([
        "policy", "runs", "low_runs", "any_class_lost_runs", "true_class_lost_runs",
        "low_pct", "any_class_lost_pct", "true_class_lost_pct",
        "true_class_loss_per_1000", "true_class_gain_per_1000",
    ])
    for policy, label in POLICIES.items():
        values = np.asarray(records[policy], dtype=float)
        if values.shape != (16800, 5):
            raise ValueError(f"Unexpected number of {policy} runs: {len(values)}")
        counts = values[:, :3].sum(axis=0).astype(int)
        percentages = counts * 100 / len(values)
        rates = values[:, 3:].mean(axis=0) * 1000
        writer.writerow([label, len(values), *counts, *(f"{x:.6f}" for x in (*percentages, *rates))])
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parent, help="Root containing revision6/")
    parser.add_argument("--out", type=Path, help="Write a new CSV file, refusing to overwrite any file")
    args = parser.parse_args()
    try:
        result = summary(args.root)
    except FileNotFoundError as exc:
        parser.error(f"Missing {exc.filename}. Run python get_artifacts.py in the experiment checkout.")
    expected = (HERE / "class_omissions.csv").read_text(encoding="utf-8")
    if result != expected:
        raise ValueError("Computed results differ from audits/class_omissions.csv")
    print(result, end="")
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="") as stream:
            stream.write(result)


if __name__ == "__main__":
    main()
