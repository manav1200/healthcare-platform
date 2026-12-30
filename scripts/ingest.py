"""Ingest scanned PDFs: blob -> OCR -> mask -> extract -> chunk -> embed -> index."""

import argparse
import asyncio
import json
from pathlib import Path

from azure.storage.blob import BlobServiceClient
from opensearchpy import helpers

from libs.common.config import settings
from libs.common.llm import get_llm
from services.ingestion.chunk import chunk_page
from services.ingestion.extract import extract
from services.ingestion.index import ensure_index, get_client
from services.ingestion.ocr import ocr_pdf
from services.ingestion.phi import mask

SCANNED = Path("data/synthetic/scanned")
MASKED = Path("data/synthetic/masked")
EXTRACTED = Path("data/synthetic/extracted")
TRUTH = Path("data/synthetic/ground_truth")  # stand-in for the patient registry / FHIR Patient


def registry_names(pid: str) -> list[str]:
    f = TRUTH / f"{pid}.json"
    if not f.exists():
        return []
    name = json.loads(f.read_text(encoding="utf-8"))["name"]
    return [t for t in name.split() if len(t) > 2]


async def main(limit: int | None, skip_extract: bool) -> None:
    llm = get_llm()
    os_client = get_client()
    ensure_index(os_client)
    container = BlobServiceClient.from_connection_string(
        settings.blob_connection_string
    ).get_container_client("raw-documents")
    if not container.exists():
        container.create_container()

    for pdir in sorted(p for p in SCANNED.iterdir() if p.is_dir())[:limit]:
        pid = pdir.name
        for pdf in sorted(pdir.glob("*.pdf")):
            doc_type = pdf.stem
            print(f"[{pid}] {doc_type}", flush=True)

            with open(pdf, "rb") as f:
                container.upload_blob(f"{pid}/{pdf.name}", f, overwrite=True)

            pages = [mask(t, registry_names(pid)) for t in ocr_pdf(pdf)]
            (MASKED / pid).mkdir(parents=True, exist_ok=True)
            (MASKED / pid / f"{doc_type}.txt").write_text(
                "\n\n--- page ---\n\n".join(pages), encoding="utf-8"
            )

            if not skip_extract:
                out = EXTRACTED / pid / f"{doc_type}.json"
                done = out.exists() and out.read_text(encoding="utf-8").strip() != "null"
                if done:
                    print("  extraction already done, skipping")
                else:
                    result = await extract("\n".join(pages), doc_type)
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_text(
                        result.model_dump_json(indent=2) if result else "null", encoding="utf-8"
                    )
                    if result is None:
                        print("  extraction FAILED (will retry on next run)")

            chunks = [c for n, t in enumerate(pages, 1) for c in chunk_page(t, n)]
            if not chunks:
                print("  (no chunks)")
                continue
            vectors = await llm.embed([f"search_document: {c['text']}" for c in chunks])
            actions = [
                {
                    "_index": settings.index_name,
                    "_id": f"{pid}-{doc_type}-{i}",
                    "_source": {
                        **c,
                        "embedding": v,
                        "patient_id": pid,
                        "doc_type": doc_type,
                        "source_file": f"{pid}/{pdf.name}",
                    },
                }
                for i, (c, v) in enumerate(zip(chunks, vectors, strict=True))
            ]
            helpers.bulk(os_client, actions, refresh=True)
            print(f"  indexed {len(chunks)} chunks")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="max patients to process")
    ap.add_argument("--skip-extract", action="store_true", help="skip the slow LLM extraction")
    args = ap.parse_args()
    asyncio.run(main(args.limit, args.skip_extract))
