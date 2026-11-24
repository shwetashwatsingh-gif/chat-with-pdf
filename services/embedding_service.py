from google import genai
from core.config import GEMINI_API_KEY

client=genai.Client(api_key=GEMINI_API_KEY)

def generate_embeddings(chunks:list[str]):
    # Send text chunks to Gemini's embedding model
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=chunks
    )

    embeddings=[
    item.values for item in response.embeddings
    ]
    return embeddings

# Generate embedding for a user's question

def generate_query_embedding(question: str):
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=question
    )

    embedding = response.embeddings[0].values

    # Remove an extra nested list if present
    if isinstance(embedding[0], list):
        embedding = embedding[0]

    return embedding
