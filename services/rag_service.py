
from services.embedding_service import generate_query_embedding
from services.retrieval_service import search_similar_chunks
from services.llm_service import generate_answer

import time


def generate_rag_answer(
    question: str,
    documents_id: str,
    distance_threshold: float = 1.2
):
    start = time.perf_counter()

    # Step 1: Generate embedding for the user's question
    query_embedding = generate_query_embedding(question)

    embedding_time = time.perf_counter()

    # Step 2: Search for similar chunks in ChromaDB
    results = search_similar_chunks(
        query_embedding=query_embedding,
        document_id=documents_id,
        top_k=3
    )

    retrieval_time = time.perf_counter()

    # Step 3: Extract retrieved data
    retrieved_chunks = results["documents"][0]
    retrieved_metadata = results["metadatas"][0]
    retrieved_distances = results["distances"][0]

    # Step 4: Print debugging information
    print("\n========== RETRIEVAL DEBUG ==========")
    print("Question:", question)
    print("Retrieved chunks:", len(retrieved_chunks))
    print("Retrieved distances:", retrieved_distances)
    print("Distance threshold:", distance_threshold)

    # Step 5: Filter chunks based on distance
    relevant_chunks = []

    for chunk, metadata, distance in zip(
        retrieved_chunks,
        retrieved_metadata,
        retrieved_distances
    ):
        print(
            f"Chunk index: {metadata['chunk_index']} | "
            f"Distance: {distance:.4f}"
        )

        if distance <= distance_threshold:
            relevant_chunks.append({
                "content": chunk,
                "metadata": metadata,
                "distance": distance
            })

    print("Relevant chunks:", len(relevant_chunks))
    print("=====================================\n")

    # Step 6: Return if no relevant chunks were found
    if not relevant_chunks:
        return {
            "question": question,
            "answer": "No sufficiently relevant information found in the uploaded document.",
            "sources": []
        }

    # Step 7: Combine relevant chunks into context
    context = "\n\n".join(
        item["content"]
        for item in relevant_chunks
    )

    # Step 8: Generate answer using Gemini
    answer = generate_answer(
        question=question,
        context=context
    )

    llm_time = time.perf_counter()

    # Step 9: Prepare source information
    sources = []

    for item in relevant_chunks:
        metadata = item["metadata"]

        sources.append({
            "filename": metadata["filename"],
            "document_id": metadata["document_id"],
            "chunk_index": metadata["chunk_index"],
            "content": item["content"],
            "distance": item["distance"]
        })

    # Step 10: Print execution timings
    print("\n========== EXECUTION TIME ==========")
    print(
        "Embedding time:",
        round(embedding_time - start, 2),
        "seconds"
    )

    print(
        "Retrieval time:",
        round(retrieval_time - embedding_time, 2),
        "seconds"
    )

    print(
        "LLM time:",
        round(llm_time - retrieval_time, 2),
        "seconds"
    )

    print(
        "Total time:",
        round(llm_time - start, 2),
        "seconds"
    )

    print("====================================\n")

    # Step 11: Return final response
    return {
        "question": question,
        "answer": answer,
        "sources": sources
    }
