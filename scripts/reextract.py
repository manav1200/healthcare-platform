"""Re-run LLM extraction on masked text into a named output folder (resumable)."""

import argparse
import asyncio
import time
from pathlib import Path

from libs.common.config import settings
from services.ingestion.extract import extract

MASKED = Path("data/synthetic/masked")


async def main(out_name: str, limit: int | None) -> None:
    out_root = Path("data/synthetic") / out_name
    print(f"Model: {settings.llm_model} -> {out_root}")
    for pdir in sorted(p for p in MASKED.iterdir() if p.is_dir())[:limit]:
        for txt in sorted(pdir.glob("*.txt")):
            out = out_root / pdir.name / f"{txt.stem}.json"
            if out.exists() and out.read_text(encoding="utf-8").strip() != "null":
                continue
            start = time.time()
            text = txt.read_text(encoding="utf-8").replace("\n\n--- page ---\n\n", "\n")
            result = await extract(text, txt.stem)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(result.model_dump_json(indent=2) if result else "null", encoding="utf-8")
            status = "ok" if result else "FAILED"
            print(f"[{pdir.name}] {txt.stem}: {status} ({time.time() - start:.0f}s)", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="output folder name under data/synthetic")
    ap.add_argument("--limit", type=int, default=None, help="max patients")
    args = ap.parse_args()
    asyncio.run(main(args.out, args.limit))
