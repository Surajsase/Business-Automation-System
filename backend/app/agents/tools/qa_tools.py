import os
import ast
import json
import logging
from langchain_core.tools import tool
from pydantic import BaseModel, Field

logger = logging.getLogger("app.agents.tools.qa_tools")

# Reference the existing code artifacts directory
CODE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "static", "code_artifacts"))

@tool
def evaluate_text_output(text: str, criteria: str) -> str:
    """
    Evaluates a generated report or drafted text against specific criteria.
    Returns a structural pass/fail summary and feedback.
    """
    try:
        # Simple heuristic check: in a full implementation this could call an LLM grader.
        # For now, we perform basic completeness and keyword checks.
        feedback = []
        passed = True
        
        # Look for minimum length
        if len(text.split()) < 10:
            passed = False
            feedback.append("Text is suspiciously short (under 10 words).")
            
        # Look for criteria keywords
        keywords = [k.strip().lower() for k in criteria.split(",") if k.strip()]
        text_lower = text.lower()
        for kw in keywords:
            if kw not in text_lower:
                passed = False
                feedback.append(f"Missing required criteria/keyword: '{kw}'")
                
        if passed:
            return "STATUS: APPROVED\nFeedback: Text meets minimum completeness and criteria."
        else:
            return "STATUS: CORRECTION REQUIRED\nFeedback:\n- " + "\n- ".join(feedback)
            
    except Exception as e:
        logger.error(f"evaluate_text_output failed: {e}")
        return f"Error evaluating text: {str(e)}"

@tool
def evaluate_code_artifact(filename: str, criteria: str) -> str:
    """
    Reads a generated code file from static/code_artifacts/ and evaluates it
    against criteria and best practices.
    """
    try:
        secure_filename = os.path.basename(filename)
        filepath = os.path.join(CODE_DIR, secure_filename)
        
        if not os.path.exists(filepath):
            return f"Error: Code artifact '{secure_filename}' not found for evaluation."
            
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
            
        feedback = []
        passed = True
        
        # 1. Static Syntax Check
        if filename.endswith(".py"):
            try:
                ast.parse(content)
            except SyntaxError as e:
                passed = False
                feedback.append(f"Syntax Error at line {e.lineno}: {e.msg}")
                
        # 2. Heuristic QA Checks
        if "TODO" in content or "FIXME" in content:
            passed = False
            feedback.append("Code contains unresolved TODO or FIXME comments.")
            
        if filename.endswith(".py") and "def " in content and '"""' not in content:
            feedback.append("Warning: Missing docstrings in Python functions.")
            # Note: Missing docstrings is a warning, doesn't strictly fail the build unless strict mode.
            
        if not content.strip():
            passed = False
            feedback.append("File is empty.")
            
        if passed:
            return f"STATUS: APPROVED\nFeedback: Code artifact '{secure_filename}' passed QA checks.\nWarnings:\n" + "\n".join(feedback)
        else:
            return f"STATUS: CORRECTION REQUIRED\nFeedback:\n- " + "\n- ".join(feedback)
            
    except Exception as e:
        logger.error(f"evaluate_code_artifact failed: {e}")
        return f"Error evaluating code: {str(e)}"

@tool
def generate_confidence_score(agent_output: str) -> str:
    """
    Generates a numeric confidence score (0.0 to 1.0) and justification based on the output.
    """
    # Simple length/quality heuristic scoring
    score = 0.5
    justification = []
    
    if len(agent_output) > 500:
        score += 0.2
        justification.append("Output is highly detailed.")
    elif len(agent_output) < 50:
        score -= 0.3
        justification.append("Output is extremely brief.")
        
    if "Error" in agent_output or "failed" in agent_output.lower():
        score -= 0.4
        justification.append("Output contains error messages or failure indications.")
    else:
        score += 0.2
        justification.append("No obvious errors detected.")
        
    score = max(0.0, min(1.0, score))
    
    return json.dumps({
        "confidence_score": round(score, 2),
        "justification": " ".join(justification)
    }, indent=2)
