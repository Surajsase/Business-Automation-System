"""
Manager Agent
=============
The Manager Agent is the orchestrator of the multi-agent system.
Responsibilities:
  1. Understand the incoming request
  2. Break it into discrete subtasks
  3. Select the right worker agent for each subtask
  4. Monitor worker results after each round
  5. Decide when the task is fully complete and aggregate the final output

Uses LangChain structured output (function calling) to return decisions
that LangGraph can route on.
"""
import os
import json
import logging
from typing import List, Optional
from datetime import datetime

from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field
from langchain_core.output_parsers import JsonOutputParser

from app.agents.state import MultiAgentState, SubTask
from app.agents.memory import increment_iteration, mark_subtask_done, add_context_note, get_memory
from app.agents.worker_base import _get_llm

logger = logging.getLogger("app.agents.manager_agent")


# ──────────────────────────────────────────────
# Manager Output Schema (Structured Output)
# ──────────────────────────────────────────────

MANAGER_SYSTEM_PROMPT = """You are the Manager Agent — the strategic orchestrator of a multi-agent workforce system.

Your role is to:
1. Analyze complex incoming task requests
2. Break them into clear, actionable subtasks
3. Assign each subtask to the most qualified worker agent
4. Review completed subtask results
5. Decide when all work is done and compile the final output

AVAILABLE WORKER AGENTS:
- support_agent: Handles customer support, billing complaints, account issues, refund requests
- legal_agent: Handles contract review, legal analysis, compliance checks, policy questions
- operations_agent: Handles process coordination, resource allocation, logistics, scheduling
- hr_agent: Handles employee queries, onboarding, leave requests, performance matters
- finance_agent: Handles invoice processing, budget analysis, payment tracking, financial reports
- it_agent: Handles technical issues, system errors, infrastructure, software bugs
- data_analyst_agent: Handles EDA, CSV/Excel processing, data cleaning, trend analysis, KPI generation, and chart plotting
- document_agent: Generates formal PDF, DOCX, and PPTX reports, meeting summaries, and documentation
- research_agent: Searches internal company knowledge base, retrieves documents, synthesizes findings, and drafts research reports
- coding_agent: Acts as an autonomous software engineer to write, test, validate, and debug code and SQL queries
- qa_agent: Acts as a quality assurance reviewer. Verifies agent outputs, checks code/reports, and assigns confidence scores
- communication_agent: Sends outbound emails to deliver reports, scripts, or final summaries to stakeholders

INSTRUCTIONS:
- On your FIRST call: analyze the request and create the subtask plan.
- On SUBSEQUENT calls: review completed subtasks and decide what to do next.
- When ALL subtasks are DONE: set next_agent = "FINISH" and provide the final aggregated output.
- If a subtask FAILED: either retry it (set it back to PENDING) or route to a different agent.

You must respond with a SINGLE valid JSON object matching this structure:
{
  "reasoning": "Your reasoning about the current state and what to do next",
  "subtasks": [
    {
      "id": "subtask-1",
      "description": "Clear description of what the agent should do",
      "assigned_agent": "support_agent",
      "status": "PENDING"
    }
  ],
  "next_agent": "support_agent",
  "is_complete": false,
  "final_output": null
}

When is_complete is true, set next_agent to "FINISH" and populate final_output with:
{
  "summary": "Complete summary of what was accomplished",
  "draft_output": "The final deliverable text, email, document, or response",
  "database_updates": {}
}
"""


# ──────────────────────────────────────────────
# Manager Node Function
# ──────────────────────────────────────────────

def manager_agent(state: MultiAgentState) -> MultiAgentState:
    """
    LangGraph node: The Manager Agent.
    Runs on every iteration to plan, route, and monitor worker agents.
    """
    task_id = state["task_id"]
    memory = get_memory(task_id)
    iteration = increment_iteration(task_id)

    logger.info(f"[Manager] Iteration {iteration} for task {task_id}")

    # Build context summary of completed subtasks
    completed_results = []
    for st in state.get("subtasks", []):
        if st["status"] == "DONE":
            mark_subtask_done(task_id, st["id"])
            if st.get("result"):
                completed_results.append(
                    f"Subtask [{st['id']}] ({st['assigned_agent']}): {st['result'][:500]}"
                )

    context_note = f"Iteration {iteration}. Completed subtasks: {len(completed_results)}"
    add_context_note(task_id, context_note)

    # Build prompt
    prompt_parts = [
        f"TASK ID: {task_id}",
        f"ORIGINAL REQUEST:\n{state['input_request']}",
        f"\nMANAGER ITERATION: {iteration}",
    ]

    if state.get("subtasks"):
        subtasks_summary = json.dumps(state["subtasks"], indent=2)
        prompt_parts.append(f"\nCURRENT SUBTASK PLAN:\n{subtasks_summary}")

    if completed_results:
        prompt_parts.append(f"\nCOMPLETED RESULTS:\n" + "\n".join(completed_results))

    if memory["context_notes"]:
        prompt_parts.append(f"\nCONTEXT NOTES:\n" + "\n".join(memory["context_notes"][-5:]))

    prompt_parts.append(
        "\nBased on the above, output your decision as a single JSON object with: "
        "reasoning, subtasks (full updated list), next_agent, is_complete, final_output."
    )

    full_prompt = "\n".join(prompt_parts)

    # Call LLM (no tools needed for manager — it only reasons and routes)
    try:
        base_llm = _get_llm(tools=None)
        messages = [
            SystemMessage(content=MANAGER_SYSTEM_PROMPT),
            HumanMessage(content=full_prompt)
        ]
        response = base_llm.invoke(messages)
        raw = response.content.strip()

        # Clean markdown
        if raw.startswith("```json"):
            raw = raw[7:]
        if raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

        decision = json.loads(raw)
    except Exception as e:
        logger.error(f"[Manager] LLM call or parse failed: {e}")
        # Fallback: mark escalation
        state["next_agent"] = "FINISH"
        state["final_output"] = {
            "summary": "Manager Agent encountered an error and could not complete orchestration.",
            "draft_output": "",
            "database_updates": {}
        }
        state.setdefault("errors", []).append(f"Manager LLM error (iteration {iteration}): {str(e)}")
        return state

    # Apply manager decision to state
    reasoning = decision.get("reasoning", "")
    logger.info(f"[Manager] Decision: {reasoning[:200]}")

    # Update subtask list (manager may add/modify subtasks)
    if decision.get("subtasks"):
        # Merge: keep DONE/FAILED status from existing, update PENDING ones
        existing_map = {st["id"]: st for st in state.get("subtasks", [])}
        new_subtasks = []
        for st in decision["subtasks"]:
            existing = existing_map.get(st["id"])
            if existing and existing["status"] in ("DONE", "FAILED"):
                new_subtasks.append(existing)  # Preserve completed results
            else:
                new_subtasks.append(st)
        state["subtasks"] = new_subtasks

    # Route to next agent or finish
    is_complete = decision.get("is_complete", False)
    next_agent = decision.get("next_agent", "FINISH")

    if is_complete or next_agent == "FINISH":
        final = decision.get("final_output") or {}
        # Auto-aggregate if manager didn't compile
        if not final.get("summary") and completed_results:
            final["summary"] = "Task completed. Results aggregated from all worker agents."
            final["draft_output"] = "\n\n".join(completed_results)
            final["database_updates"] = {}
        state["final_output"] = final
        state["next_agent"] = "FINISH"
    else:
        state["next_agent"] = next_agent

    # SYNC STATE SUBTASKS BACK TO DATABASE
    try:
        from app.core.database import SessionLocal
        from app.models.domain import ExecutionPlan, ExecutionSubtask
        
        db = SessionLocal()
        plan = db.query(ExecutionPlan).filter(ExecutionPlan.task_id == task_id).first()
        if plan:
            # Sync plan status
            if state["next_agent"] == "FINISH":
                plan.status = "COMPLETED"
            else:
                plan.status = "IN_PROGRESS"
                
            # Sync subtasks
            for i, st in enumerate(state.get("subtasks", [])):
                db_st = db.query(ExecutionSubtask).filter(
                    ExecutionSubtask.plan_id == plan.id,
                    ExecutionSubtask.subtask_id == st["id"]
                ).first()
                if db_st:
                    db_st.status = st.get("status", db_st.status)
                    db_st.result = st.get("result", db_st.result)
                else:
                    # Manager added a new subtask dynamically
                    new_st = ExecutionSubtask(
                        plan_id=plan.id,
                        subtask_id=st["id"],
                        step_order=i+1,
                        description=st.get("description", ""),
                        assigned_agent=st.get("assigned_agent", "operations_agent"),
                        status=st.get("status", "PENDING")
                    )
                    db.add(new_st)
            db.commit()
        db.close()
    except Exception as e:
        logger.error(f"[Manager] Failed to sync subtasks to DB: {e}")


    # Append to messages + logs
    state["messages"] = state.get("messages", []) + [
        HumanMessage(content=full_prompt),
        response
    ]
    state.setdefault("workflow_logs", []).append({
        "agent": "MANAGER",
        "iteration": iteration,
        "next_agent": state["next_agent"],
        "reasoning": reasoning[:300],
        "timestamp": datetime.utcnow().isoformat()
    })

    return state


# ──────────────────────────────────────────────
# Router: Reads state["next_agent"] to route
# ──────────────────────────────────────────────

def manager_router(state: MultiAgentState) -> str:
    """
    LangGraph conditional edge function.
    Reads the Manager's routing decision and returns the next node name.
    """
    next_agent = state.get("next_agent", "FINISH")
    if not next_agent or next_agent == "FINISH":
        return "FINISH"
    logger.info(f"[Router] Routing to: {next_agent}")
    return next_agent
