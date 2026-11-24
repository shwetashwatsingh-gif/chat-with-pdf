
from database.chroma import collection


def search_similar_chunks(
    query_embedding: list[float],
    document_id: str,
    top_k: int = 3
):
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={
            "document_id": document_id
        }
    )

    return results
