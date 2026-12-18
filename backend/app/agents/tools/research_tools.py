import os
import json
import logging
from langchain_core.tools import tool
from app.services.rag_service import search_documents, KB_DIR

logger = logging.getLogger("app.agents.tools.research_tools")

@tool
def search_knowledge_base(query: str, num_results: int = 5) -> str:
    """
    Search the company internal knowledge base for policies, manuals, and documents.
    Pass a clear, natural language query.
    Returns the most relevant chunks of text along with their source filenames.
    """
    logger.info(f"Research Agent searching KB for: {query}")
    try:
        results = search_documents(query, n_results=num_results)
        if not results:
            return "No relevant information found in the knowledge base."
        
        formatted_output = [f"Found {len(results)} relevant snippets:"]
        for i, res in enumerate(results, 1):
            source = res.get("source", "Unknown Source")
            content = res.get("content", "").strip()
            formatted_output.append(f"\n--- Snippet {i} (Source: {source}) ---\n{content}\n")
            
        return "\n".join(formatted_output)
    except Exception as e:
        logger.error(f"search_knowledge_base failed: {e}")
        return f"Error executing search: {str(e)}"

@tool
def read_internal_document(filename: str) -> str:
    """
    Reads the complete text of a specific internal document from the knowledge base.
    Only pass the exact filename (e.g. 'leave_policy.txt') found in the search results.
    """
    try:
        # Prevent directory traversal
        secure_filename = os.path.basename(filename)
        filepath = os.path.join(KB_DIR, secure_filename)
        
        if not os.path.exists(filepath):
            return f"Error: Document '{secure_filename}' not found in the knowledge base."
            
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
            
        return f"--- Contents of {secure_filename} ---\n{content}"
    except Exception as e:
        logger.error(f"read_internal_document failed: {e}")
        return f"Error reading document: {str(e)}"
