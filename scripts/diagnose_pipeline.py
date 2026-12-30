"""For every cleaned ground-truth fact, check whether it survives each pipeline stage."""

import argparse
import json
from pathlib import Path

from evaluation.metrics import clean_truth, in_list, in_text

TRUTH = Path("data/synthetic/ground_truth")
MASKED = Path("data/synthetic/masked")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="extracted", help="folder under data/synthetic")
    args = ap.parse_args()
    extracted = Path("data/synthetic") / args.dir
    if not extracted.exists():
        raise SystemExit(f"Folder not found: {extracted}")

    tot = {k: {"facts": 0, "in_text": 0, "extracted": 0} for k in ("diagnoses", "medications")}
    nulls = patients = 0
    for tfile in sorted(TRUTH.glob("*.json")):
        pid = tfile.stem
        if not (MASKED / pid).exists() or not (extracted / pid).exists():
            continue
        patients += 1
        truth = clean_truth(json.loads(tfile.read_text(encoding="utf-8")))
        text = " ".join(f.read_text(encoding="utf-8") for f in (MASKED / pid).glob("*.txt"))
        found: dict[str, list[str]] = {"diagnoses": [], "medications": []}
        for f in (extracted / pid).glob("*.json"):
            raw = f.read_text(encoding="utf-8").strip()
            if raw == "null":
                nulls += 1
                print(f"  NULL extraction: {pid}/{f.name}")
                continue
            data = json.loads(raw)
            found["diagnoses"] += [d["name"] for d in data["diagnoses"]]
            found["medications"] += [m["name"] for m in data["medications"]]
        for key, names in truth.items():
            for name in names:
                tot[key]["facts"] += 1
                seen = in_text(name, text)
                tot[key]["in_text"] += seen
                ok = in_list(name, found[key])
                tot[key]["extracted"] += ok
                if not seen:
                    print(f"  LOST BEFORE LLM [{key}] {pid}: {name}")
                elif not ok:
                    print(f"  LLM MISSED      [{key}] {pid}: {name}")
    print(f"\nFolder: {args.dir} | patients: {patients} | failed (null) extractions: {nulls}")
    for key, t in tot.items():
        if t["facts"]:
            print(
                f"{key}: {t['facts']} facts | readable in masked text: "
                f"{t['in_text'] / t['facts']:.0%} | extracted: {t['extracted'] / t['facts']:.0%}"
            )


if __name__ == "__main__":
    main()
