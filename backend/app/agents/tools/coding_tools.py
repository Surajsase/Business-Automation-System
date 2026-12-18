import os
import ast
import json
import logging
import subprocess
from langchain_core.tools import tool

logger = logging.getLogger("app.agents.tools.coding_tools")

CODE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "static", "code_artifacts"))
os.makedirs(CODE_DIR, exist_ok=True)

@tool
def write_code_artifact(filename: str, content: str) -> str:
    """
    Saves generated code (Python, SQL, JS, etc.) to the code_artifacts directory.
    Provide the exact filename (e.g. 'script.py' or 'query.sql') and the complete code content.
    Returns the absolute path to the saved file.
    """
    try:
        secure_filename = os.path.basename(filename)
        filepath = os.path.join(CODE_DIR, secure_filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        logger.info(f"Saved code artifact to {filepath}")
        return f"Code successfully written to {filepath}"
    except Exception as e:
        logger.error(f"write_code_artifact failed: {e}")
        return f"Error writing code: {str(e)}"

@tool
def validate_code_syntax(filename: str) -> str:
    """
    Performs static syntax checking on a saved file in the code_artifacts directory.
    Supports .py (Python) and .json files.
    """
    try:
        secure_filename = os.path.basename(filename)
        filepath = os.path.join(CODE_DIR, secure_filename)
        
        if not os.path.exists(filepath):
            return f"Error: File '{secure_filename}' not found."
            
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
            
        if filename.endswith(".py"):
            try:
                ast.parse(content)
                return "Syntax check passed. No syntax errors found."
            except SyntaxError as e:
                return f"Syntax Error at line {e.lineno}, offset {e.offset}: {e.msg}\nText: {e.text}"
                
        elif filename.endswith(".json"):
            try:
                json.loads(content)
                return "JSON syntax check passed."
            except json.JSONDecodeError as e:
                return f"JSON Parse Error: {str(e)}"
                
        else:
            return f"Validation skipped: No static checker available for {filename.split('.')[-1]} files."
            
    except Exception as e:
        return f"Error during validation: {str(e)}"

@tool
def execute_python_test(filename: str) -> str:
    """
    Executes a Python script from the code_artifacts directory to run unit tests.
    Returns the stdout and stderr output.
    """
    try:
        secure_filename = os.path.basename(filename)
        filepath = os.path.join(CODE_DIR, secure_filename)
        
        if not os.path.exists(filepath):
            return f"Error: File '{secure_filename}' not found."
            
        if not filename.endswith(".py"):
            return "Error: execute_python_test only supports .py files."
            
        logger.info(f"Executing python test: {filepath}")
        
        # Run the script in a subprocess
        # NOTE: This runs in the backend environment. In a production system, use a sandbox like gVisor or Docker.
        result = subprocess.run(
            ["python", filepath],
            capture_output=True,
            text=True,
            timeout=15  # Prevent infinite loops
        )
        
        output = []
        if result.stdout:
            output.append("--- STDOUT ---")
            output.append(result.stdout)
        if result.stderr:
            output.append("--- STDERR ---")
            output.append(result.stderr)
            
        if result.returncode == 0:
            return "Execution successful.\n" + "\n".join(output)
        else:
            return f"Execution failed with return code {result.returncode}.\n" + "\n".join(output)
            
    except subprocess.TimeoutExpired:
        return "Execution failed: Timeout expired (15 seconds). Check for infinite loops."
    except Exception as e:
        logger.error(f"execute_python_test failed: {e}")
        return f"Error during execution: {str(e)}"
