import os
import glob
import logging
import chromadb
from chromadb.utils import embedding_functions

logger = logging.getLogger("app.services.rag_service")

# Directories
CHROMA_DB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "static", "chroma_db"))
KB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "static", "knowledge_base"))

os.makedirs(CHROMA_DB_DIR, exist_ok=True)
os.makedirs(KB_DIR, exist_ok=True)

# Initialize ChromaDB client
client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

# Use default local sentence transformer embeddings
sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

def get_or_create_collection(name="internal_docs"):
    return client.get_or_create_collection(name=name, embedding_function=sentence_transformer_ef)

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200):
    """Basic text chunking algorithm."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        # Try to find a nice breaking point
        if end < len(text):
            last_period = text.rfind(".", start, end)
            last_newline = text.rfind("\n", start, end)
            break_point = max(last_period, last_newline)
            if break_point > start:
                end = break_point + 1
        
        chunks.append(text[start:end].strip())
        start = end - overlap
    return [c for c in chunks if c]

def index_internal_documents():
    """
    Reads all .txt files from static/knowledge_base/ and indexes them into ChromaDB.
    """
    collection = get_or_create_collection()
    
    txt_files = glob.glob(os.path.join(KB_DIR, "*.txt"))
    if not txt_files:
        logger.info("No documents found in knowledge base to index.")
        return 0

    documents = []
    metadatas = []
    ids = []
    
    for filepath in txt_files:
        filename = os.path.basename(filepath)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
                
            chunks = chunk_text(content)
            for i, chunk in enumerate(chunks):
                documents.append(chunk)
                metadatas.append({"source": filename, "chunk": i})
                ids.append(f"{filename}_chunk_{i}")
        except Exception as e:
            logger.error(f"Failed to read file {filename}: {e}")

    if documents:
        # Upsert documents (inserts or updates existing based on ID)
        collection.upsert(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        logger.info(f"Indexed {len(documents)} chunks from {len(txt_files)} files into ChromaDB.")
    
    return len(documents)

def search_documents(query: str, n_results: int = 3) -> list:
    """
    Queries the ChromaDB collection for the most relevant document chunks.
    """
    try:
        collection = get_or_create_collection()
        results = collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        # Format results
        formatted_results = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results and results["metadatas"] else [{}] * len(docs)
            
            for doc, meta in zip(docs, metas):
                formatted_results.append({
                    "source": meta.get("source", "Unknown"),
                    "content": doc
                })
        return formatted_results
    except Exception as e:
        logger.error(f"Error querying ChromaDB: {e}")
        return []

# Run indexing on startup if imported (optional, but good for local dev)
try:
    index_internal_documents()
except Exception as e:
    logger.warning(f"Initial indexing failed: {e}")
