from opensearchpy import OpenSearch

from libs.common.config import settings

EMBED_DIM = 768  # nomic-embed-text


def get_client() -> OpenSearch:
    return OpenSearch(hosts=[settings.opensearch_url], use_ssl=False, timeout=60)


def ensure_index(client: OpenSearch) -> None:
    if client.indices.exists(index=settings.index_name):
        return
    client.indices.create(
        index=settings.index_name,
        body={
            "settings": {"index": {"knn": True}},
            "mappings": {
                "properties": {
                    "text": {"type": "text"},
                    "embedding": {
                        "type": "knn_vector",
                        "dimension": EMBED_DIM,
                        "method": {
                            "name": "hnsw",
                            "engine": "lucene",
                            "space_type": "cosinesimil",
                        },
                    },
                    "patient_id": {"type": "keyword"},
                    "doc_type": {"type": "keyword"},
                    "section": {"type": "keyword"},
                    "source_file": {"type": "keyword"},
                    "page": {"type": "integer"},
                }
            },
        },
    )
