
from database.chroma import collection


def store_embeddings(
    chunks: list[str],
    embeddings: list[list[float]],
    document_id: str,
    filename: str
):
    # Check whether every chunk has a corresponding embedding
    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count do not match")

    # Generate a unique ID for every chunk
    ids = [
        f"{document_id}_chunk_{i}"
        for i in range(len(chunks))
    ]

    # Store metadata for every chunk
    metadatas = [
        {
            "document_id": document_id,
            "filename": filename,
            "chunk_index": i
        }
        for i in range(len(chunks))
    ]

    # Save chunks, embeddings, IDs and metadata in ChromaDB
    collection.add(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return {
        "stored_chunks": len(chunks),
        "document_id": document_id,
        "collection_name": collection.name
    }


def delete_document_embeddings(document_id: str):
    # Delete all chunks belonging to this document
    collection.delete(
        where={"document_id": document_id}
    )

    return {
        "message": "Document embeddings deleted successfully",
        "document_id": document_id
    }
