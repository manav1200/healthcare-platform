1. uv sync
2. copy .env.example .env
3. docker compose -f infra/local/docker-compose.yml up -d
4. uv run uvicorn services.rag.main:app --reload