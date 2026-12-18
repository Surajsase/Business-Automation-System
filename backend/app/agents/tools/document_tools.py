import os
import io
import sys
import uuid
import logging
import traceback
from contextlib import redirect_stdout
from langchain_core.tools import tool

logger = logging.getLogger("app.agents.tools.document_tools")

# Ensure static documents directory exists
DOCS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "static", "documents"))
os.makedirs(DOCS_DIR, exist_ok=True)

@tool
def execute_document_generation(code: str) -> str:
    """
    Execute Python code for Document Generation (PDF, DOCX, PPTX). 
    The environment automatically has imported:
    - docx (python-docx)
    - pptx (python-pptx)
    - canvas (reportlab.pdfgen.canvas)
    
    If you generate a document, save it to `DOCS_DIR` (e.g., `doc.save(f"{DOCS_DIR}/report.docx")`)
    and print the exact filename so it can be referenced by the user.
    
    The function captures and returns any printed output (stdout) or raised exceptions.
    Use print() to output the absolute path to the generated file!
    """
    logger.info("Executing Python Document Generation Code...")
    
    # Pre-import common libraries to inject into the local scope
    try:
        import docx
        import pptx
        from reportlab.pdfgen import canvas
    except ImportError as e:
        return f"ImportError: Failed to import required document libraries. {e}"

    # Setup the execution environment
    exec_globals = {
        "docx": docx,
        "pptx": pptx,
        "canvas": canvas,
        "os": os,
        "DOCS_DIR": DOCS_DIR
    }
    
    # Capture stdout
    stdout_capture = io.StringIO()
    
    try:
        with redirect_stdout(stdout_capture):
            # Execute the agent's code
            exec(code, exec_globals)
        output = stdout_capture.getvalue()
        if not output.strip():
            output = "Code executed successfully, but nothing was printed. Use print() to output the saved document path."
        return output
    except Exception as e:
        error_info = traceback.format_exc()
        logger.error(f"Document Generation Execution Error:\n{error_info}")
        return f"Error executing code: {str(e)}\n\nTraceback:\n{error_info}"
