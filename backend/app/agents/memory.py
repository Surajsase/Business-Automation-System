"""
Multi-Agent Memory Store
========================
Provides thread-safe, per-task persistent memory for the Manager Agent.
Uses a simple in-process dictionary keyed by task_id so that across
manager iterations within a single run, context is preserved.

For production, swap out _store with a Redis/DB-backed implementation.
"""
import logging
from typing import Dict, Optional
from app.agents.state import AgentMemory

logger = logging.getLogger("app.agents.memory")

# In-process memory store: { task_id -> AgentMemory }
_store: Dict[str, AgentMemory] = {}


def get_memory(task_id: str) -> AgentMemory:
    """Retrieve existing memory for a task, or initialize a fresh one."""
    if task_id not in _store:
        _store[task_id] = AgentMemory(
            completed_subtask_ids=[],
            iteration=0,
            context_notes=[]
        )
    return _store[task_id]


def update_memory(task_id: str, **kwargs) -> AgentMemory:
    """Merge keyword updates into the task's memory object."""
    mem = get_memory(task_id)
    for key, val in kwargs.items():
        if key in mem:
            mem[key] = val
    _store[task_id] = mem
    logger.debug(f"[Memory] task={task_id} iteration={mem['iteration']} subtasks_done={mem['completed_subtask_ids']}")
    return mem


def increment_iteration(task_id: str) -> int:
    """Increment the manager iteration counter and return the new value."""
    mem = get_memory(task_id)
    mem["iteration"] += 1
    _store[task_id] = mem
    return mem["iteration"]


def mark_subtask_done(task_id: str, subtask_id: str) -> None:
    """Record that a subtask has been completed."""
    mem = get_memory(task_id)
    if subtask_id not in mem["completed_subtask_ids"]:
        mem["completed_subtask_ids"].append(subtask_id)
    _store[task_id] = mem


def add_context_note(task_id: str, note: str) -> None:
    """Append a contextual note to the memory (e.g., tool results, warnings)."""
    mem = get_memory(task_id)
    mem["context_notes"].append(note)
    _store[task_id] = mem


def clear_memory(task_id: str) -> None:
    """Remove a task's memory after completion (cleanup)."""
    _store.pop(task_id, None)
