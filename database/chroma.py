
import os

import chromadb

# Create a persistent ChromaDB client
chroma_client = chromadb.PersistentClient(
    path=os.getenv("CHROMA_PATH", "./chroma_db")
)

# Create or retrieve a collection
collection = chroma_client.get_or_create_collection(
    name="pdf_documents"
)
