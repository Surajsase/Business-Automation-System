"""
Multi-Agent State Models
========================
Defines all TypedDict state containers used across the LangGraph multi-agent system.
"""
from typing import TypedDict, List, Optional, Annotated, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class SubTask(TypedDict):
    """Represents a single decomposed unit of work assigned to a worker agent."""
    id: str                     # e.g. "subtask-1"
    description: str            # What the agent should accomplish
    assigned_agent: str         # Name of the agent to execute this subtask
    status: str                 # "PENDING" | "IN_PROGRESS" | "DONE" | "FAILED"
    result: Optional[str]       # Agent's returned output / summary
    error: Optional[str]        # Any error if failed


class AgentMemory(TypedDict):
    """Persistent working memory injected into the Manager on each iteration."""
    completed_subtask_ids: List[str]   # Which subtasks are done
    iteration: int                      # How many manager iterations have happened
    context_notes: List[str]            # Free-form notes accumulated across subtasks


class MultiAgentState(TypedDict):
    """
    The shared state object that flows through every node in the multi-agent LangGraph.
    All agents read from and write to this state on each execution step.
    """
    # --- Core Request Context ---
    task_id: str
    input_request: str          # The raw text describing the work to be done
    department: Optional[str]   # Resolved department from classifier

    # --- Manager Orchestration ---
    subtasks: List[SubTask]           # The manager's decomposition plan
    next_agent: Optional[str]         # Which agent/node to invoke next; "FINISH" to stop
    memory: AgentMemory               # Working memory for the manager

    # --- Conversation & Reasoning History ---
    # add_messages is a LangGraph reducer: appends new messages rather than replacing
    messages: Annotated[List[BaseMessage], add_messages]

    # --- Final Output ---
    final_output: Optional[dict]      # Aggregated result: summary + draft + db_updates

    # --- Execution Metadata ---
    errors: List[str]
    workflow_logs: List[dict]
