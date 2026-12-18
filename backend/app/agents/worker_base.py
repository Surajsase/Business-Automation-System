"""
Base Worker Agent Framework
=============================
Provides `create_worker_node` — a factory that produces LangGraph-compatible
node functions for any worker agent. Each worker:
  1. Reads its assigned subtask from the state
  2. Invokes an LLM (with bound tools) to reason through and complete the work
  3. Calls tools via LangGraph's ToolNode pattern
  4. Updates the subtask result in the shared state
  5. Returns control to the Manager Agent
"""
import os
import json
import logging
from typing import List, Callable, Optional
from datetime import datetime

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.tools import BaseTool
from langgraph.prebuilt import ToolNode

from app.agents.state import MultiAgentState, SubTask
from app.agents.lc_tools import TOOL_MAP

logger = logging.getLogger("app.agents.worker_base")


def _get_llm(tools: Optional[List[BaseTool]] = None):
    """
    Build and return a configured LLM instance using available API keys.
    Priority: Groq (fast/free) → OpenAI → Gemini
    Binds tool schemas if tools are provided.
    """
    grok_key = os.getenv("GROK_API_KEY", "")
    openai_key = os.getenv("OPENAI_API_KEY", "")
    gemini_key = os.getenv("GEMINI_API_KEY", "")

    llm = None

    # Priority 1: Groq (OpenAI-compatible, fast, free tier)
    if openai_key and openai_key.startswith("gsk_"):
        try:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model="llama-3.3-70b-versatile",
                api_key=openai_key,
                base_url="https://api.groq.com/openai/v1",
                temperature=0.1
            )
            logger.info("Worker LLM: Groq (llama-3.3-70b-versatile)")
        except Exception as e:
            logger.warning(f"Groq LLM init failed: {e}")

    # Priority 2: OpenAI
    if not llm and openai_key and not openai_key.startswith("gsk_"):
        try:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(model="gpt-4o-mini", api_key=openai_key, temperature=0.1)
            logger.info("Worker LLM: OpenAI (gpt-4o-mini)")
        except Exception as e:
            logger.warning(f"OpenAI LLM init failed: {e}")

    # Priority 3: Gemini
    if not llm and gemini_key:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                google_api_key=gemini_key,
                temperature=0.1
            )
            logger.info("Worker LLM: Gemini (gemini-1.5-flash)")
        except Exception as e:
            logger.warning(f"Gemini LLM init failed: {e}")

    if not llm:
        raise RuntimeError("No LLM API key configured. Set OPENAI_API_KEY or GEMINI_API_KEY in .env")

    if tools:
        llm = llm.bind_tools(tools)

    return llm


def _find_pending_subtask(state: MultiAgentState, agent_name: str) -> Optional[SubTask]:
    """Find the first pending subtask assigned to this agent."""
    for st in state.get("subtasks", []):
        if st["assigned_agent"] == agent_name and st["status"] == "PENDING":
            return st
    return None


def create_worker_node(
    agent_name: str,
    system_prompt: str,
    tools: Optional[List[BaseTool]] = None,
    max_tool_calls: int = 5
) -> Callable:
    """
    Factory function. Returns a LangGraph node callable for a named worker agent.

    The returned function:
    - Finds its pending subtask in state
    - Runs an LLM reasoning loop with tool calls
    - Updates the subtask with the result
    - Returns updated state for the Manager to review
    """
    agent_tools = tools or []

    def worker_node(state: MultiAgentState) -> MultiAgentState:
        task_id = state["task_id"]
        logger.info(f"[{agent_name}] Activated for task {task_id}")

        # 1. Find subtask for this agent
        subtask = _find_pending_subtask(state, agent_name)
        if not subtask:
            logger.warning(f"[{agent_name}] No PENDING subtask found — skipping.")
            state["next_agent"] = "MANAGER"
            return state

        subtask["status"] = "IN_PROGRESS"

        # 2. Build initial messages
        system_msg = SystemMessage(content=system_prompt)
        task_msg = HumanMessage(content=(
            f"You are completing the following subtask as part of a larger task:\n\n"
            f"Task ID: {task_id}\n"
            f"Subtask Description: {subtask['description']}\n\n"
            "Use your tools to gather information. When you have enough context, "
            "provide a final JSON response with this structure:\n"
            '{"summary": "...", "draft_output": "...", "database_updates": {}}\n\n'
            "Respond ONLY with a JSON object."
        ))

        messages = [system_msg, task_msg]
        llm = _get_llm(agent_tools)
        tool_call_count = 0
        final_result = None

        # 3. Agentic reasoning loop with tool support
        for _ in range(max_tool_calls + 1):
            response: AIMessage = llm.invoke(messages)
            messages.append(response)

            # If tool calls requested
            if hasattr(response, "tool_calls") and response.tool_calls:
                tool_call_count += 1
                if tool_call_count > max_tool_calls:
                    break

                # Execute each tool call
                for tc in response.tool_calls:
                    tool_fn = TOOL_MAP.get(tc["name"])
                    if tool_fn:
                        try:
                            tool_result = tool_fn.invoke(tc["args"])
                            result_str = json.dumps(tool_result) if not isinstance(tool_result, str) else tool_result
                        except Exception as e:
                            result_str = f"Tool error: {str(e)}"
                    else:
                        result_str = f"Tool '{tc['name']}' not found."

                    from langchain_core.messages import ToolMessage
                    messages.append(ToolMessage(
                        tool_call_id=tc["id"],
                        content=result_str
                    ))
            else:
                # No tool calls — this is the final answer
                raw = response.content.strip()
                if raw.startswith("```json"):
                    raw = raw[7:]
                if raw.startswith("```"):
                    raw = raw[3:]
                if raw.endswith("```"):
                    raw = raw[:-3]
                raw = raw.strip()
                try:
                    final_result = json.loads(raw)
                except Exception:
                    final_result = {
                        "summary": raw,
                        "draft_output": raw,
                        "database_updates": {}
                    }
                break

        # 4. Update subtask in state
        updated_subtasks = []
        for st in state.get("subtasks", []):
            if st["id"] == subtask["id"]:
                if final_result:
                    st["status"] = "DONE"
                    st["result"] = json.dumps(final_result)
                else:
                    st["status"] = "FAILED"
                    st["error"] = "Max tool calls reached without completion."
            updated_subtasks.append(st)

        state["subtasks"] = updated_subtasks
        state["messages"] = messages
        state["next_agent"] = "MANAGER"

        # Log step
        state.setdefault("workflow_logs", []).append({
            "agent": agent_name,
            "subtask": subtask["id"],
            "status": "DONE" if final_result else "FAILED",
            "timestamp": datetime.utcnow().isoformat()
        })

        logger.info(f"[{agent_name}] Subtask {subtask['id']} completed → returning to MANAGER")
        return state

    worker_node.__name__ = agent_name
    return worker_node
