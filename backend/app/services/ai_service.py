import os
import re
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from uuid import UUID

import google.generativeai as genai
import httpx
from dotenv import load_dotenv

load_dotenv()

from app.models.domain import Task, IntakeRecord, AIExtraction

logger = logging.getLogger("app.services.ai_service")

SYSTEM_PROMPT = """You are an expert AI process automation agent. Analyze the provided unstructured task or document and extract the following structured details in valid JSON format.

Available Departments:
- Engineering
- HR
- Finance
- Operations
- Support
- Marketing
- Legal

Available Priorities:
- LOW
- MEDIUM
- HIGH
- CRITICAL

IMPORTANT: If the email/document appears to be a personal email, a marketing newsletter, a login security alert, or general spam that is NOT a valid business task, set `is_personal_or_spam` to true.

The JSON response MUST exactly match the following schema:
{
  "is_personal_or_spam": boolean,
  "extracted_title": "Short descriptive title of the task",
  "extracted_description": "Detailed description of the task",
  "department": "One of the departments above",
  "required_skills": ["skill1", "skill2"],
  "priority": "One of the priorities above",
  "estimated_effort": "Estimated time/effort needed (e.g., '2 hours', '3 days')",
  "deadline": "ISO-8601 date string (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS) or null if not mentioned",
  "stakeholders": ["Name or email of stakeholders involved"],
  "confidence_score": 0.0 to 1.0 representation of your confidence in this extraction
}

Respond ONLY with the raw JSON object. Do not include markdown code block formatting or any conversational text.
"""

class AIService:
    def analyze_task(self, db: Session, task_id: UUID) -> AIExtraction:
        # 1. Retrieve the task
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise ValueError(f"Task with ID {task_id} not found")

        # 2. Gather text context
        text_source = []
        if task.title:
            text_source.append(f"Title: {task.title}")
        if task.description:
            text_source.append(f"Description: {task.description}")

        # Check intake record for full extracted text
        intake_record = db.query(IntakeRecord).filter(IntakeRecord.task_id == task_id).first()
        if intake_record and intake_record.extracted_text:
            text_source.append(f"Source Channel: {intake_record.source_channel}")
            text_source.append(f"Extracted Content:\n{intake_record.extracted_text}")

        full_content = "\n\n".join(text_source)

        # 3. Call LLM or Heuristics Fallback
        extracted_data = None
        raw_response = None
        engine_used = None

        gemini_api_key = os.getenv("GEMINI_API_KEY")
        openai_api_key = os.getenv("OPENAI_API_KEY")
        grok_api_key = os.getenv("GROK_API_KEY")

        if grok_api_key:
            try:
                logger.info("Triggering Grok LLM extraction...")
                extracted_data, raw_response = self._call_grok(full_content, grok_api_key)
                engine_used = "GROK"
            except Exception as e:
                logger.error(f"Grok API execution failed: {e}. Falling back...")

        if not extracted_data and openai_api_key:
            try:
                logger.info("Triggering OpenAI LLM extraction...")
                extracted_data, raw_response = self._call_openai(full_content, openai_api_key)
                engine_used = "OPENAI"
            except Exception as e:
                logger.error(f"OpenAI API execution failed: {e}. Falling back...")

        if not extracted_data and gemini_api_key:
            try:
                logger.info("Triggering Gemini LLM extraction...")
                extracted_data, raw_response = self._call_gemini(full_content, gemini_api_key)
                engine_used = "GEMINI"
            except Exception as e:
                logger.error(f"Gemini API execution failed: {e}. Falling back...")

        if not extracted_data:
            logger.info("Using heuristic/regex backup extraction...")
            extracted_data = self._run_heuristics(full_content)
            raw_response = json.dumps(extracted_data)
            engine_used = "HEURISTIC"

        if extracted_data.get("is_personal_or_spam"):
            logger.info(f"AI determined task {task_id} is personal or spam. Deleting task.")
            db.delete(task)
            db.commit()
            return None

        # 4. Save or Update AIExtraction
        ai_extraction = db.query(AIExtraction).filter(AIExtraction.task_id == task_id).first()

        # Parse deadline
        deadline_dt = None
        if extracted_data.get("deadline"):
            try:
                # Handle dates like '2026-06-15' or ISO strings
                date_str = extracted_data["deadline"]
                if "T" in date_str:
                    deadline_dt = datetime.fromisoformat(date_str)
                else:
                    deadline_dt = datetime.strptime(date_str, "%Y-%m-%d")
            except Exception:
                logger.warning(f"Failed to parse deadline string: {extracted_data['deadline']}")

        # Handle lists as comma-separated strings for DB storage
        skills_list = extracted_data.get("required_skills") or []
        skills_str = ", ".join(skills_list) if isinstance(skills_list, list) else str(skills_list)

        stakeholders_list = extracted_data.get("stakeholders") or []
        stakeholders_str = ", ".join(stakeholders_list) if isinstance(stakeholders_list, list) else str(stakeholders_list)

        if not ai_extraction:
            ai_extraction = AIExtraction(
                task_id=task_id,
                extracted_title=extracted_data.get("extracted_title") or task.title,
                extracted_description=extracted_data.get("extracted_description") or task.description,
                department=extracted_data.get("department") or "Operations",
                required_skills=skills_str,
                priority=extracted_data.get("priority") or "MEDIUM",
                estimated_effort=extracted_data.get("estimated_effort"),
                deadline=deadline_dt,
                stakeholders=stakeholders_str,
                confidence_score=float(extracted_data.get("confidence_score", 0.5)),
                raw_response=f"Engine: {engine_used}\n\nResponse:\n{raw_response}"
            )
            db.add(ai_extraction)
        else:
            ai_extraction.extracted_title = extracted_data.get("extracted_title") or task.title
            ai_extraction.extracted_description = extracted_data.get("extracted_description") or task.description
            ai_extraction.department = extracted_data.get("department") or "Operations"
            ai_extraction.required_skills = skills_str
            ai_extraction.priority = extracted_data.get("priority") or "MEDIUM"
            ai_extraction.estimated_effort = extracted_data.get("estimated_effort")
            ai_extraction.deadline = deadline_dt
            ai_extraction.stakeholders = stakeholders_str
            ai_extraction.confidence_score = float(extracted_data.get("confidence_score", 0.5))
            ai_extraction.raw_response = f"Engine: {engine_used}\n\nResponse:\n{raw_response}"

        db.commit()
        db.refresh(ai_extraction)
        return ai_extraction

    def chat(self, user_message: str) -> str:
        prompt = f"You are an AI workspace assistant for a business automation platform. Provide a helpful, concise, and conversational response to the user's message. User message: '{user_message}'"
        
        grok_api_key = os.getenv("GROK_API_KEY")
        openai_api_key = os.getenv("OPENAI_API_KEY")
        
        if grok_api_key:
            try:
                headers = {"Authorization": f"Bearer {grok_api_key}", "Content-Type": "application/json"}
                payload = {"model": "grok-beta", "messages": [{"role": "user", "content": prompt}]}
                with httpx.Client(timeout=15.0) as client:
                    res = client.post("https://api.x.ai/v1/chat/completions", headers=headers, json=payload)
                    res.raise_for_status()
                    return res.json()["choices"][0]["message"]["content"]
            except Exception as e:
                logger.error(f"Grok chat failed: {e}")

        if openai_api_key:
            try:
                headers = {"Authorization": f"Bearer {openai_api_key}", "Content-Type": "application/json"}
                is_groq = openai_api_key.startswith("gsk_")
                url = "https://api.groq.com/openai/v1/chat/completions" if is_groq else "https://api.openai.com/v1/chat/completions"
                payload = {"model": "llama-3.3-70b-versatile" if is_groq else "gpt-4o-mini", "messages": [{"role": "user", "content": prompt}]}
                with httpx.Client(timeout=15.0) as client:
                    res = client.post(url, headers=headers, json=payload)
                    res.raise_for_status()
                    return res.json()["choices"][0]["message"]["content"]
            except Exception as e:
                logger.error(f"OpenAI chat failed: {e}")

        return "Hello! I am your AI assistant. (Running in heuristic fallback mode since no API keys are available). How can I help you manage your workspace today?"

    def _clean_json_response(self, text: str) -> str:
        # Strip markdown syntax if LLM returns it
        cleaned = text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        return cleaned.strip()

    def _call_gemini(self, text: str, api_key: str) -> tuple[Dict[str, Any], str]:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        
        prompt = f"{SYSTEM_PROMPT}\n\nTask details to extract:\n{text}"
        response = model.generate_content(prompt)
        
        raw_text = response.text
        cleaned = self._clean_json_response(raw_text)
        return json.loads(cleaned), raw_text

    def _call_openai(self, text: str, api_key: str) -> tuple[Dict[str, Any], str]:
        prompt = f"{SYSTEM_PROMPT}\n\nTask details to extract:\n{text}"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        is_groq = api_key.startswith("gsk_")
        url = "https://api.groq.com/openai/v1/chat/completions" if is_groq else "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": "llama-3.3-70b-versatile" if is_groq else "gpt-4o-mini",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            res_json = resp.json()
            raw_text = res_json["choices"][0]["message"]["content"]
            cleaned = self._clean_json_response(raw_text)
            return json.loads(cleaned), raw_text

    def _call_grok(self, text: str, api_key: str) -> tuple[Dict[str, Any], str]:
        prompt = f"{SYSTEM_PROMPT}\n\nTask details to extract:\n{text}"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "grok-beta",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post("https://api.x.ai/v1/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            res_json = resp.json()
            raw_text = res_json["choices"][0]["message"]["content"]
            cleaned = self._clean_json_response(raw_text)
            return json.loads(cleaned), raw_text

    def _run_heuristics(self, text: str) -> Dict[str, Any]:
        """Fallback Regex and keyword matching rule engine"""
        # Department mapping
        dep_keywords = {
            "IT": ["network", "server", "software", "hardware", "bug", "crash", "database", "git", "access", "permission", "credentials", "login", "reset", "email account", "setup", "computer", "vpn", "code", "devops"],
            "HR": ["hire", "onboard", "recruit", "resume", "leave", "vacation", "benefit", "payroll", "employee", "interview", "termination", "contract", "staffing"],
            "Finance": ["invoice", "payment", "reimbursement", "budget", "cost", "receipt", "audit", "billing", "expense", "tax", "wire transfer", "bank", "credit", "ledger"],
            "Operations": ["facility", "vendor", "logistic", "office supply", "shipping", "delivery", "maintenance", "schedule", "meeting", "inventory", "procurement"],
            "Customer Support": ["ticket", "customer", "client", "complaint", "feedback", "refund", "issue", "support", "user says", "helpdesk", "angry", "dissatisfied"],
            "Marketing": ["campaign", "social media", "ad word", "seo", "newsletter", "press release", "blog post", "logo", "branding", "event", "leads"],
            "Legal": ["contract", "nda", "terms of service", "compliance", "agreement", "regulation", "law", "patent", "trademark", "suit", "litigation"]
        }

        department = "Operations"
        max_matches = 0
        text_lower = text.lower()
        for dep, keywords in dep_keywords.items():
            matches = sum(1 for kw in keywords if kw in text_lower)
            if matches > max_matches:
                max_matches = matches
                department = dep

        # Priority mapping
        priority = "MEDIUM"
        crit_keywords = ["urgent", "critical", "asap", "immediate", "broken", "blocker", "emergency", "fatal"]
        high_keywords = ["high", "important", "soon", "priority 1", "p1", "crucial"]
        low_keywords = ["low", "nice to have", "minor", "future", "backlog", "low priority"]

        if any(kw in text_lower for kw in crit_keywords):
            priority = "CRITICAL"
        elif any(kw in text_lower for kw in high_keywords):
            priority = "HIGH"
        elif any(kw in text_lower for kw in low_keywords):
            priority = "LOW"

        # Skills extraction
        common_skills = ["Python", "SQL", "Excel", "React", "TypeScript", "JavaScript", "HTML", "CSS", "Docker", "AWS", "Accounting", "Customer Service", "Negotiation", "Project Management", "Design", "Writing", "SEO"]
        skills = [skill for skill in common_skills if skill.lower() in text_lower]

        # Estimated effort extraction (regex searching for "X hours" or "Y days")
        effort = "Unknown"
        effort_match = re.search(r"(\d+\s*(?:hour|hr|day|week|min|minute)s?)", text_lower)
        if effort_match:
            effort = effort_match.group(1)

        # Deadline extraction (YYYY-MM-DD or MM/DD/YYYY or similar)
        deadline = None
        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        if date_match:
            deadline = date_match.group(1)
        else:
            date_match = re.search(r"(\d{2}/\d{2}/\d{4})", text)
            if date_match:
                try:
                    deadline_dt = datetime.strptime(date_match.group(1), "%m/%d/%Y")
                    deadline = deadline_dt.strftime("%Y-%m-%d")
                except Exception:
                    pass

        # Stakeholders extraction (looking for emails or names after "cc:" or "by:")
        stakeholders = []
        email_matches = re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", text)
        if email_matches:
            stakeholders.extend(email_matches[:3])
        
        # Heuristics yield about 0.45 confidence
        confidence = 0.45 if max_matches > 0 else 0.3

        # Extracted Title and Description
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        title = lines[0][:100] if lines else "Heuristic Extracted Task"
        description = text[:500] + ("..." if len(text) > 500 else "")

        return {
            "extracted_title": title,
            "extracted_description": description,
            "department": department,
            "required_skills": skills,
            "priority": priority,
            "estimated_effort": effort,
            "deadline": deadline,
            "stakeholders": list(set(stakeholders)),
            "confidence_score": confidence
        }

ai_service = AIService()
