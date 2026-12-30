1. uv sync
2. copy .env.example .env
3. docker compose -f infra/local/docker-compose.yml up -d
4. uv run uvicorn services.rag.main:app --reload


## Synthetic data
1. java -jar tools/synthea.jar -p 10 -s 42 -a 40-90 --exporter.fhir.export=true --exporter.baseDirectory=./data/synthea Massachusetts
2. uv run python -m scripts.make_documents
3. uv run python -m scripts.make_scans


## Masking
layered de-identification, tested on synthetic data", not as proven HIPAA de-identification.
