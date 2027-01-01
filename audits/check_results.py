"""Check published results from tracked summaries. No downloads or dependencies."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]


def rows(path, **where):
    with (ROOT / path).open(encoding="utf-8", newline="") as src:
        return [r for r in csv.DictReader(src) if all(r[k] == value for k, value in where.items())]


def expect(actual, expected, what):
    if actual != expected:
        raise ValueError(f"{what}: expected {expected}, found {actual}")


def pct(value):
    return f"{100 * float(value):.2f}"


def check_locks():
    for name, folder in [("revision6", ROOT / "revision6"), ("confirmation_hhar", ROOT)]:
        lock = json.loads((ROOT / name / "protocol_lock.json").read_text(encoding="utf-8"))
        for path, digest in lock["files"].items():
            expect(hashlib.sha256((folder / path).read_bytes()).hexdigest(), digest, path)
    print("Protocol checks passed for the main study and HHAR.")


def check_tables():
    main = rows("revision6/summaries/overview.csv", score="LAC", tolerance="0.5")
    savings = {(r["dataset"], r["policy"]): pct(r["saving"]) for r in main}
    results = {"har": ("71.62", "64.93"), "dsads": ("4.19", "2.71"),
               "mhealth": ("45.17", "38.25"), "wisdm": ("6.59", "4.35"),
               "pamap2": ("16.20", "12.02"), "realdisp": ("18.56", "13.77"),
               "uschad": ("23.67", "17.91")}
    print("Dataset     JRC (%)   Bonferroni HG (%)")
    for name, expected in results.items():
        actual = (savings[name, "horizon"], savings[name, "hypergeom"])
        expect(actual, expected, name)
        print(f"{name:12s}{actual[0]:>6s}{actual[1]:>18s}")
    hhar = rows("confirmation_hhar/summaries/overview.csv")
    h = {(r["score"], r["N"], r["policy"]): pct(r["saving"]) for r in hhar}
    for score, n, jrc, hg in [("LAC", "240", "34.03", "28.58"), ("LAC", "120", "23.79", "17.37"),
                              ("APS", "240", "33.29", "27.57"), ("APS", "120", "23.02", "16.96")]:
        expect((h[score, n, "JRC"], h[score, n, "HG"]), (jrc, hg), f"HHAR {score} {n}")
    print(f"{'hhar':12s}{h['LAC','240','JRC']:>6s}{h['LAC','240','HG']:>18s}")
    expect(h["LAC", "240", "CS_beta_9_1"], "25.13", "HHAR beta prior")
    by_policy = {r["policy"]: r for r in rows("audits/class_omissions.csv")}
    for policy, lost, rate in [("Fixed 75%", 5727, "4.27"), ("JRC", 287, "0.28"),
                               ("Bonferroni HG", 64, "0.03"), ("Uniform-prior CS", 4, "0.00")]:
        r = by_policy[policy]
        expect((int(r["runs"]), int(r["true_class_lost_runs"])), (16800, lost), policy)
        expect(f"{float(r['true_class_loss_per_1000']):.2f}", rate, policy)
    gains = {r["policy"]: pct(r["coverage"]) for r in main if r["dataset"] == "uschad"}
    expect((gains["fixed_75"], gains["full_reference"]), ("90.36", "90.36"), "USC-HAD coverage")
    print("Table 5: fixed 75% and JRC lose 4.27 and 0.28 correct choices per 1,000 windows.")
    for name, expected in [("uschad", "2.87"), ("hhar", "2.46")]:
        s = {r["method"]: float(r["saved_pct"]) for r in rows("audits/mechanism.csv", dataset=name)}
        expect(f"{s['JRC'] - s['sum']:.2f}", expected, name)
        print(f"Table 7: {name} gains {expected} percentage points over summed tails.")
    for d, saved, failures in [("0.01", "26.02", 4), ("0.05", "30.57", 10),
                               ("0.1", "33.32", 15), ("0.2", "38.93", 34)]:
        group = rows("revision6/sensitivity.csv", delta=d, mode="whole")
        risk = sum(r["containment_failure"] == "True" or r["inflation_exceeded"] == "True" for r in group)
        expect((len(group), pct(mean(float(r["saving"]) for r in group)), risk), (480, saved, failures), d)
    print("Sections 5.6 and 5.8: confidence-level and secondary HHAR results matched.")


if __name__ == "__main__":
    check_locks()
    check_tables()
