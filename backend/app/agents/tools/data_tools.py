import os
import io
import sys
import uuid
import logging
import traceback
from contextlib import redirect_stdout
from langchain_core.tools import tool

logger = logging.getLogger("app.agents.tools.data_tools")

# Ensure static charts directory exists
CHARTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "static", "charts"))
os.makedirs(CHARTS_DIR, exist_ok=True)

@tool
def execute_data_analysis(code: str) -> str:
    """
    Execute Python code for Data Analysis. 
    The environment automatically has imported:
    - pd (pandas)
    - np (numpy)
    - plt (matplotlib.pyplot)
    - go (plotly.graph_objects)
    - px (plotly.express)
    
    If you generate a plot using matplotlib, save it to `CHARTS_DIR` using `plt.savefig(f"{CHARTS_DIR}/my_chart.png")` 
    and print the exact filename so it can be referenced.
    
    The function captures and returns any printed output (stdout) or raised exceptions.
    Use print() to output results like df.head() or summary statistics.
    """
    logger.info("Executing Python Data Analysis Code...")
    
    # Pre-import common libraries to inject into the local scope
    try:
        import pandas as pd
        import numpy as np
        import matplotlib.pyplot as plt
        import plotly.graph_objects as go
        import plotly.express as px
    except ImportError as e:
        return f"ImportError: Failed to import required libraries. {e}"

    # Setup the execution environment
    exec_globals = {
        "pd": pd,
        "np": np,
        "plt": plt,
        "go": go,
        "px": px,
        "os": os,
        "CHARTS_DIR": CHARTS_DIR
    }
    
    # Capture stdout
    stdout_capture = io.StringIO()
    
    try:
        with redirect_stdout(stdout_capture):
            # Execute the agent's code
            exec(code, exec_globals)
        output = stdout_capture.getvalue()
        if not output.strip():
            output = "Code executed successfully, but nothing was printed. Use print() to output data."
        return output
    except Exception as e:
        error_info = traceback.format_exc()
        logger.error(f"Data Analysis Execution Error:\n{error_info}")
        return f"Error executing code: {str(e)}\n\nTraceback:\n{error_info}"
