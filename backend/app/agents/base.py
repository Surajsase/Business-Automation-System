import os
import json
import logging
import httpx
from typing import Dict, Any, List, Callable
import google.generativeai as genai
from sqlalchemy.orm import Session
from app.models.agent_workforce import AgentExecutionRecord

logger = logging.getLogger("app.agents.base")

class BaseAgent:
    def __init__(self, name: str, role_description: str, department: str, system_prompt: str, tools: List[Callable] = None):
        self.name = name
        self.role_description = role_description
        self.department = department
        self.system_prompt = system_prompt
        self.tools = tools or []
        self.tool_map = {tool.__name__: tool for tool in self.tools}

    def get_tools_definition(self) -> List[Dict[str, Any]]:
        """Returns JSON schemas of the registered tools for the LLM to understand."""
        # A simple schema extraction for our custom agents
        definitions = []
        for tool in self.tools:
            doc = tool.__doc__ or ""
            definitions.append({
                "name": tool.__name__,
                "description": doc.strip(),
                "parameters": getattr(tool, "schema", {"type": "object", "properties": {}})
            })
        return definitions

    def execute_tool(self, name: str, arguments: Dict[str, Any], db: Session) -> str:
        """Invokes a registered tool by name with arguments."""
        if name not in self.tool_map:
            return f"Error: Tool '{name}' is not registered."
        try:
            tool_fn = self.tool_map[name]
            result = tool_fn(db=db, **arguments)
            return json.dumps(result)
        except Exception as e:
            logger.error(f"Error executing tool {name}: {e}")
            return f"Error executing tool: {str(e)}"

    def _call_llm(self, prompt: str, system_instruction: str) -> str:
        """Helper to invoke LLM with current environment keys, prioritizing Grok/OpenAI, then Gemini."""
        grok_api_key = os.getenv("GROK_API_KEY")
        openai_api_key = os.getenv("OPENAI_API_KEY")
        gemini_api_key = os.getenv("GEMINI_API_KEY")

        full_prompt = f"System: {system_instruction}\n\nUser: {prompt}"

        # 1. Grok
        if grok_api_key:
            try:
                headers = {"Authorization": f"Bearer {grok_api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": "grok-beta",
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2
                }
                with httpx.Client(timeout=30.0) as client:
                    res = client.post("https://api.x.ai/v1/chat/completions", headers=headers, json=payload)
                    res.raise_for_status()
                    return res.json()["choices"][0]["message"]["content"]
            except Exception as e:
                logger.error(f"Grok agent LLM call failed: {e}")

        # 2. OpenAI / Groq
        if openai_api_key:
            try:
                headers = {"Authorization": f"Bearer {openai_api_key}", "Content-Type": "application/json"}
                is_groq = openai_api_key.startswith("gsk_")
                url = "https://api.groq.com/openai/v1/chat/completions" if is_groq else "https://api.openai.com/v1/chat/completions"
                payload = {
                    "model": "llama-3.3-70b-versatile" if is_groq else "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2
                }
                with httpx.Client(timeout=30.0) as client:
                    res = client.post(url, headers=headers, json=payload)
                    res.raise_for_status()
                    return res.json()["choices"][0]["message"]["content"]
            except Exception as e:
                logger.error(f"OpenAI/Groq agent LLM call failed: {e}")

        # 3. Gemini
        if gemini_api_key:
            try:
                genai.configure(api_key=gemini_api_key)
                model = genai.GenerativeModel(
                    "gemini-1.5-flash",
                    system_instruction=system_instruction
                )
                response = model.generate_content(prompt)
                return response.text
            except Exception as e:
                logger.error(f"Gemini agent LLM call failed: {e}")

        # Heuristic / Error output
        return "Error: No active AI configuration or keys found to execute agent."

    def run_agent_loop(self, db: Session, task_id: str, raw_input: str, execution_record_id: str, max_steps: int = 8) -> Dict[str, Any]:
        """Main ReAct agent execution loop."""
        steps_log = []
        proposed_output = {}
        status = "RUNNING"

        # Update initial record
        record = db.query(AgentExecutionRecord).filter(AgentExecutionRecord.id == execution_record_id).first()

        tool_defs = self.get_tools_definition()
        tool_defs_str = json.dumps(tool_defs, indent=2)

        agent_prompt = f"""You are working on the following task:
Task ID: {task_id}
Task Details:
{raw_input}

Available Tools:
{tool_defs_str}

To complete this task, output your progress step-by-step.
For each step, you can EITHER call a tool OR declare the task complete with a proposed solution output.

To call a tool, return a JSON object in this format:
{{
  "thought": "Reasoning about why you want to use this tool.",
  "tool_call": {{
    "name": "tool_name",
    "arguments": {{
      "arg1": "val1"
    }}
  }}
}}

To finish the task, return a JSON object in this format:
{{
  "thought": "Reasoning about the final solution.",
  "completion": {{
    "summary": "Summary of actions taken.",
    "draft_output": "The text draft, email, document body, or updates you compiled.",
    "database_updates": {{
       "field_to_update": "new_value"
    }}
  }}
}}

Respond ONLY with a single valid JSON block containing either 'tool_call' or 'completion'. Do not include markdown code block syntax.
"""

        current_prompt = agent_prompt

        for step in range(max_steps):
            logger.info(f"Agent {self.name} executing step {step + 1}...")
            llm_response = self._call_llm(current_prompt, self.system_prompt)

            # Strip markdown quotes if any
            cleaned_response = llm_response.strip()
            if cleaned_response.startswith("```json"):
                cleaned_response = cleaned_response[7:]
            elif cleaned_response.startswith("```"):
                cleaned_response = cleaned_response[3:]
            if cleaned_response.endswith("```"):
                cleaned_response = cleaned_response[:-3]
            cleaned_response = cleaned_response.strip()

            try:
                parsed = json.loads(cleaned_response)
            except Exception as e:
                logger.error(f"Failed to parse LLM response: {llm_response}")
                # Try to feed error back to LLM
                current_prompt = f"Previous response was not valid JSON. Error: {str(e)}. Please output ONLY the raw JSON block matching the requested structure."
                steps_log.append({
                    "step": step + 1,
                    "thought": "Error parsing JSON response",
                    "error": f"LLM returned invalid JSON: {cleaned_response}"
                })
                continue

            thought = parsed.get("thought", "")

            # Check if completion
            if "completion" in parsed:
                completion = parsed["completion"]
                steps_log.append({
                    "step": step + 1,
                    "thought": thought,
                    "action": "task_completed",
                    "summary": completion.get("summary")
                })
                proposed_output = {
                    "summary": completion.get("summary"),
                    "draft_output": completion.get("draft_output"),
                    "database_updates": completion.get("database_updates", {})
                }
                status = "PENDING_APPROVAL"
                break

            # Check if tool call
            elif "tool_call" in parsed:
                tool_call = parsed["tool_call"]
                t_name = tool_call.get("name")
                t_args = tool_call.get("arguments") or {}

                logger.info(f"Agent invoking tool {t_name} with {t_args}")
                tool_result = self.execute_tool(t_name, t_args, db)

                steps_log.append({
                    "step": step + 1,
                    "thought": thought,
                    "action": f"tool_call: {t_name}",
                    "arguments": t_args,
                    "result": tool_result
                })

                # Append tool result to the prompt context
                current_prompt = f"""Task Details:
{raw_input}

We executed step {step + 1}:
Thought: {thought}
Tool Called: {t_name}
Arguments: {json.dumps(t_args)}
Result: {tool_result}

Continue resolving the task. Remember, output ONLY a single raw JSON block.
"""
            else:
                current_prompt = "Invalid JSON structure. You must specify either 'tool_call' or 'completion' at the root."

        if status == "RUNNING":
            status = "FAILED"
            proposed_output = {"error": "Maximum execution steps reached without completion."}

        # Update record in DB
        if record:
            record.status = status
            record.work_log = json.dumps(steps_log)
            record.proposed_output = json.dumps(proposed_output)
            db.commit()

        return {
            "status": status,
            "work_log": steps_log,
            "proposed_output": proposed_output
        }
