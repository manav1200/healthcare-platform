# ADR 0001: Local-first development with provider abstraction

## Status
Accepted

## Context
The platform targets Azure services (Azure OpenAI, AI Search, Document Intelligence, FHIR).
Development begins without a cloud subscription, so those services are unavailable.

## Decision
Define interfaces (ports) for LLM, embeddings, search, OCR and storage, and implement them first
with local open-source adapters (Ollama, OpenSearch, Docling, MinIO). Azure adapters are added
later and selected through configuration.

## Consequences
- Fully reproducible on a laptop, with zero cloud cost.
- Cloud migration is an adapter swap, not a rewrite.
- Small local models give weaker quality, so the evaluation suite becomes the way to measure it.