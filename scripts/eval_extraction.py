"""Recall of diagnoses and medications vs. cleaned Synthea ground truth."""

import argparse
import json
from pathlib import Path

from evaluation.metrics import clean_truth, in_list

TRUTH = Path("data/synthetic/ground_truth")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="extracted", help="folder under data/synthetic")
    args = ap.parse_args()
    extracted = Path("data/synthetic") / args.dir

    scores: dict[str, list[float]] = {"diagnoses": [], "medications": []}
    patients = 0
    for tfile in sorted(TRUTH.glob("*.json")):
        edir = extracted / tfile.stem
        if not edir.exists():
            continue
        patients += 1
        truth = clean_truth(json.loads(tfile.read_text(encoding="utf-8")))
        found: dict[str, list[str]] = {"diagnoses": [], "medications": []}
        for f in edir.glob("*.json"):
            data = json.loads(f.read_text(encoding="utf-8"))
            if data:
                found["diagnoses"] += [d["name"] for d in data["diagnoses"]]
                found["medications"] += [m["name"] for m in data["medications"]]
        row = [tfile.stem]
        for key in scores:
            if truth[key]:
                r = sum(in_list(t, found[key]) for t in truth[key]) / len(truth[key])
                scores[key].append(r)
                row.append(f"{key}={r:.2f}")
        print("  ".join(row))

    print(f"\nFolder: {args.dir} | patients evaluated: {patients}")
    for key, vals in scores.items():
        if vals:
            print(f"MEAN {key} recall: {sum(vals) / len(vals):.2f}")


if __name__ == "__main__":
    main()
