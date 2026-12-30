"""Does any patient name survive in the masked text?"""

import json
from pathlib import Path

from rapidfuzz import fuzz

TRUTH = Path("data/synthetic/ground_truth")
MASKED = Path("data/synthetic/masked")


def main() -> None:
    docs = leaks = 0
    for tfile in sorted(TRUTH.glob("*.json")):
        pid = tfile.stem
        if not (MASKED / pid).exists():
            continue
        name = json.loads(tfile.read_text(encoding="utf-8"))["name"]
        tokens = [t for t in name.split() if len(t) > 2]
        for f in sorted((MASKED / pid).glob("*.txt")):
            docs += 1
            words = f.read_text(encoding="utf-8").split()
            hit = [t for t in tokens if any(fuzz.ratio(t.lower(), w.lower()) >= 90 for w in words)]
            if hit:
                leaks += 1
                print(f"  LEAK {pid}/{f.name}: {hit}")
    print(f"\nDocuments checked: {docs} | with a patient-name leak: {leaks}")


if __name__ == "__main__":
    main()
