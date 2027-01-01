"""Convert the audited original JRC archive to rank-indexed replay inputs.

Usage: python audits/build_rank_archive.py ORIGINAL.zip PUBLIC.zip

This release builder requires the original 2026-09-26 archive. Ordinary replay
uses the public archive directly. Only the exact, reviewed input is accepted,
since the evaluation CSVs are copied unchanged. A row's label in the output
is its zero-based true-class position in a stable descending probability sort.
Rows and benchmark group codes are kept for deterministic paired sampling.
The output contains per-window derived data and is not an aggregate-only file.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tempfile
import time
import zipfile

import numpy as np


ORIGINAL = "7b0d2e2c17804ee91bb3323080ba9af87387d68aa00a8311af8595a842301da8"
FORMAT = "stable-descending-zero-based-ranks-v1"


def check(test, description):
    if not test:
        raise ValueError(description)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def record(name, data):
    return dict(path=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def encode(obj):
    return (json.dumps(obj, indent=2, allow_nan=False) + "\n").encode()


def scores(p, kind):
    """Equivalent to revision/designs.py, including its exact order of summation."""
    if kind == "LAC":
        return 1 - p
    order = np.argsort(-p, axis=1, kind="stable")
    partial = np.cumsum(np.take_along_axis(p, order, axis=1), axis=1)
    out = np.empty_like(partial)
    np.put_along_axis(out, order, partial, axis=1)
    return out


def convert_npz(blob, name, stats):
    arrays = {}
    with np.load(io.BytesIO(blob), allow_pickle=False) as src:
        for side in ("cal", "test"):
            p, y, g = (src[side + "_" + field] for field in ("p", "y", "g"))
            n, k = p.shape
            rows = np.arange(n)
            check(y.shape == g.shape == (n,) and np.isfinite(p).all(), name)
            check(y.dtype.kind in "iu" and g.dtype.kind in "iu", name)
            check(np.all((0 <= y) & (y < k)), name)
            order = np.argsort(-p, axis=1, kind="stable")
            ranked = np.take_along_axis(p, order, axis=1)
            rank = np.argmax(order == y[:, None], axis=1).astype(y.dtype)
            check(np.array_equal(order[rows, rank], y), name)
            check(np.array_equal(ranked, np.sort(p, axis=1)[:, ::-1]), name)
            check(np.array_equal(rank == 0, np.argmax(p, axis=1) == y), name)
            for kind in ("LAC", "APS"):
                before, after = scores(p, kind), scores(ranked, kind)
                check(np.array_equal(np.sort(before, axis=1), np.sort(after, axis=1)),
                      f"{name} {side} {kind} candidate scores")
                check(np.array_equal(before[rows, y], after[rows, rank]),
                      f"{name} {side} {kind} true score")
            arrays[side + "_p"] = ranked
            arrays[side + "_y"] = rank
            arrays[side + "_g"] = g
            stats[side + "_rows"] += n
            stats["candidate_entries"] += n * k
            stats["rows_with_ties"] += int(np.any(ranked[:, 1:] == ranked[:, :-1], axis=1).sum())
        arrays["train_g"] = np.unique(src["train_g"])
    out = io.BytesIO()
    np.savez_compressed(out, **arrays)
    with np.load(io.BytesIO(out.getvalue()), allow_pickle=False) as reread:
        check(set(reread.files) == set(arrays), name)
        for key, arr in arrays.items():
            check(np.array_equal(reread[key], arr), name + " " + key)
    stats["prediction_files"] += 1
    return out.getvalue()


def metadata(name, data, hashes, stats):
    obj = json.loads(data)
    if "/predictions/" in name:
        # The original label-aware training runs supplied per-person macro-F1.
        # Their class-specific confusion matrices cannot be recovered from ranks.
        keep = ("dataset", "rep", "fold", "seed", "model", "protocol_sha256",
                "schema_exclusion", "actual_new_fit")
        selected = {key: obj[key] for key in keep if key in obj}
        selected["test_metrics"] = [
            {key: row[key] for key in ("subject", "n", "accuracy", "macro_f1")}
            for row in obj["test_metrics"]
        ]
        selected["metrics_source"] = "Original classifier fit before rank conversion"
        selected["replay_format"] = FORMAT
        stats["fit_files"] += 1
        return encode(selected)
    if name.endswith("_audit.json"):
        key = "prediction_sha256" if "prediction_sha256" in obj else "predictions_sha256"
        original = obj[key]
        obj["original_" + key] = original
        obj[key] = hashes[original]
        obj["replay_format"] = FORMAT
        obj["audit_source"] = (
            "Original evaluation. Timings and checks are historical. The unprefixed "
            "prediction digest identifies the score-equivalent rank file."
        )
        stats["audit_files"] += 1
        return encode(obj)
    if name == "revision6/schema_sensitivity/protocol.json":
        # The original comments identify an activity class and a source file.
        selected = {key: obj[key] for key in ("recorded_at_utc", "basis", "excluded_windows",
                                               "evaluation", "primary_protocol_sha256")}
        selected["reason"] = "One trial had conflicting activity metadata."
        selected["description"] = "Public summary of the original exclusion protocol"
        selected["original_protocol_sha256"] = hashlib.sha256(data).hexdigest()
        return encode(selected)
    check(name in {"revision6/summaries/facts.json", "confirmation_hhar/summaries/facts.json",
                   "revision6/schema_sensitivity/audit.json"}, name)
    return data


def put(archive, name, data):
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    if name.endswith((".gz", ".npz")):
        archive.writestr(info, data, compress_type=zipfile.ZIP_STORED)
    else:
        archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


def build(source, target):
    start = time.monotonic()
    check(not target.exists() and source.resolve() != target.resolve(), "Use a new output path")
    check(digest(source) == ORIGINAL, "Unrecognized original archive")
    target.parent.mkdir(parents=True, exist_ok=True)
    stats, hashes, entries = Counter(), {}, []
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        built = Path(tmp) / "rank.zip"
        with zipfile.ZipFile(source) as src, zipfile.ZipFile(built, "w") as dst:
            original = {r["path"]: r for r in json.loads(src.read("MANIFEST.json"))}
            check(len(original) == 2540 and set(src.namelist()) == set(original) | {"MANIFEST.json"},
                  "Unexpected source layout")
            # Process every prediction before resolving its evaluation audit.
            for name in sorted(original, key=lambda p: (not p.endswith(".npz"), p)):
                data = src.read(name)
                check(original[name] == record(name, data), name + " original checksum")
                if name.endswith(".npz"):
                    data = convert_npz(data, name, stats)
                    old, new = original[name]["sha256"], hashlib.sha256(data).hexdigest()
                    check(hashes.setdefault(old, new) == new, name + " inconsistent duplicate")
                elif name.endswith(".json"):
                    data = metadata(name, data, hashes, stats)
                else:
                    check(name.endswith((".csv", ".csv.gz")), name)
                    stats["unchanged_csv_files"] += 1
                entries.append(record(name, data))
                put(dst, name, data)
            check(stats["prediction_files"] == stats["audit_files"] == stats["fit_files"] == 504,
                  "Unexpected case count")
            check(stats["unchanged_csv_files"] == 1024, "Unexpected CSV count")
            put(dst, "MANIFEST.json", encode(entries))
        with zipfile.ZipFile(built) as dst:
            check(json.loads(dst.read("MANIFEST.json")) == entries, "Invalid output manifest")
            check(len(dst.namelist()) == len(entries) + 1, "Unexpected output layout")
            for row in entries:
                name = row["path"]
                check(record(name, dst.read(name)) == row, name + " output checksum")
        check(not target.exists(), "Output already exists")
        built.rename(target)
    print(json.dumps(dict(stats, sha256=digest(target), bytes=target.stat().st_size,
                          records=len(entries), original_sha256=ORIGINAL,
                          elapsed_seconds=round(time.monotonic() - start, 2)), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    build(args.source, args.target)
