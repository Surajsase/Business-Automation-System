import os
import json
import logging
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from uuid import UUID, uuid4

from app.models.domain import Task, Employee, Department, TaskAssignment, AIExtraction
from app.models import User

logger = logging.getLogger("app.services.assignment_engine")

class EmployeeAssignmentEngine:
    def score_employee(
        self,
        db: Session,
        employee: Employee,
        task_skills: List[str],
        task_title: str,
        task_desc: str
    ) -> Dict[str, Any]:
        # 1. Parse Employee Attributes
        emp_skills = [s.strip().lower() for s in employee.skills.split(",") if s.strip()] if employee.skills else []
        emp_certs = [c.strip().lower() for c in employee.certifications.split(",") if c.strip()] if employee.certifications else []
        
        # 2. Skill Matching (up to 50 points)
        skill_score = 0.0
        matched_skills = []
        
        if task_skills:
            for ts in task_skills:
                ts_lower = ts.lower().strip()
                # Check exact or substring matches
                if any(ts_lower in es or es in ts_lower for es in emp_skills):
                    matched_skills.append(ts)
            
            skill_score = 50.0 * (len(matched_skills) / len(task_skills))
        else:
            # If task requires no specific skills, all candidates get full skill score
            skill_score = 50.0

        # 3. Certifications (up to 15 points)
        cert_score = 0.0
        matched_certs = []
        
        # Look for certification matching keywords
        task_text = f"{task_title} {task_desc}".lower()
        if "kubernetes" in task_text or "k8s" in task_text:
            k8s_certs = ["cka", "ckad", "cks"]
            for kc in k8s_certs:
                if kc in emp_certs:
                    matched_certs.append(kc.upper())
            if matched_certs:
                cert_score = 15.0
                
        if cert_score == 0.0 and ("aws" in task_text or "cloud" in task_text):
            aws_certs = ["aws", "cloud", "azure", "gcp"]
            for ac in aws_certs:
                if ac in emp_certs:
                    matched_certs.append(ac.upper())
            if matched_certs:
                cert_score = 15.0
                
        # If no specific cert matches, give credit for having any certs
        if cert_score == 0.0 and emp_certs:
            cert_score = 5.0
            matched_certs = [c.upper() for c in emp_certs[:2]]

        # 4. Experience Years (up to 15 points)
        # Cap at 10 years for full points
        exp_score = 15.0 * min(employee.experience_years / 10.0, 1.0)

        # 5. Workload Balancing (up to 20 points)
        # Query count of pending/running tasks assigned to this employee
        active_tasks = db.query(Task).filter(
            Task.assigned_to == employee.id,
            Task.status.in_(["PENDING", "RUNNING"])
        ).count()
        
        # Penalize 5 points per active task
        workload_score = max(0.0, 20.0 - (active_tasks * 5.0))

        # 6. Availability Multiplier
        availability = employee.availability_status or "AVAILABLE"
        multiplier = 1.0
        if availability == "ON_LEAVE":
            multiplier = 0.0
        elif availability == "BUSY":
            multiplier = 0.5

        # Calculate final score
        raw_score = skill_score + cert_score + exp_score + workload_score
        final_score = raw_score * multiplier

        # Compile reasons
        reasons = []
        if multiplier == 0.0:
            reasons.append("Disqualified: Employee is currently ON LEAVE.")
        else:
            if matched_skills:
                reasons.append(f"Matched skills: {', '.join(matched_skills)} (+{skill_score:.1f} pts).")
            elif task_skills:
                reasons.append(f"No matching skills found (+0.0 pts).")
            else:
                reasons.append("No specific skills required for task (+50.0 pts).")

            if matched_certs:
                reasons.append(f"Relevant certifications: {', '.join(matched_certs)} (+{cert_score:.1f} pts).")
            elif emp_certs:
                reasons.append(f"Holds generic certifications (+{cert_score:.1f} pts).")

            reasons.append(f"{employee.experience_years} years of professional experience (+{exp_score:.1f} pts).")
            reasons.append(f"{active_tasks} active task(s) currently assigned (+{workload_score:.1f} pts).")
            
            if availability == "BUSY":
                reasons.append("Availability penalty (50% score reduction): Status is BUSY.")

        return {
            "score": round(final_score, 1),
            "breakdown": {
                "skills": round(skill_score, 1),
                "certifications": round(cert_score, 1),
                "experience": round(exp_score, 1),
                "workload": round(workload_score, 1),
                "multiplier": multiplier,
                "active_tasks": active_tasks,
                "matched_skills": matched_skills,
                "matched_certs": matched_certs,
                "availability": availability,
                "reasons": reasons
            }
        }

    def evaluate_and_assign(self, db: Session, task_id: UUID) -> TaskAssignment:
        # 1. Fetch Task
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise ValueError(f"Task with ID {task_id} not found")

        # 2. Get AI Ingestion metadata to retrieve skills list
        ai_extraction = db.query(AIExtraction).filter(AIExtraction.task_id == task_id).first()
        task_skills = []
        dept_name = "Operations"
        
        if ai_extraction:
            dept_name = ai_extraction.department or "Operations"
            if ai_extraction.required_skills:
                task_skills = [s.strip() for s in ai_extraction.required_skills.split(",") if s.strip()]

        # 3. Find candidates in the target department
        dept = db.query(Department).filter(Department.name.like(f"%{dept_name}%")).first()
        candidates = []
        if dept:
            candidates = db.query(Employee).filter(Employee.department_id == dept.id).all()
        
        if not candidates:
            # Global fallback to all employees
            candidates = db.query(Employee).all()

        if not candidates:
            raise ValueError("No employees available in the database for task assignment")

        # 4. Evaluate candidates
        best_candidate = None
        best_score = -1.0
        best_breakdown = {}

        candidate_scores = []
        for candidate in candidates:
            eval_res = self.score_employee(
                db=db,
                employee=candidate,
                task_skills=task_skills,
                task_title=task.title,
                task_desc=task.description or ""
            )
            candidate_scores.append((candidate, eval_res["score"], eval_res["breakdown"]))
            
            if eval_res["score"] > best_score:
                best_score = eval_res["score"]
                best_candidate = candidate
                best_breakdown = eval_res["breakdown"]

        if not best_candidate:
            best_candidate = candidates[0]
            best_score = 0.0
            best_breakdown = {"reasons": ["Auto-assigned: Default fallback candidate."]}

        # Add candidate overview log to the breakdown
        all_evals = []
        for cand, score, bd in candidate_scores:
            all_evals.append({
                "employee_id": str(cand.id),
                "name": f"{cand.first_name} {cand.last_name}",
                "score": score
            })
        best_breakdown["all_candidates"] = all_evals

        # 5. Save assignment update on Task
        task.assigned_to = best_candidate.id
        
        # 6. Save explainable TaskAssignment log
        assignment_log = db.query(TaskAssignment).filter(TaskAssignment.task_id == task_id).first()
        if not assignment_log:
            assignment_log = TaskAssignment(
                id=uuid4(),
                task_id=task_id,
                employee_id=best_candidate.id,
                score=best_score,
                breakdown_json=json.dumps(best_breakdown)
            )
            db.add(assignment_log)
        else:
            assignment_log.employee_id = best_candidate.id
            assignment_log.score = best_score
            assignment_log.breakdown_json = json.dumps(best_breakdown)

        db.commit()
        db.refresh(assignment_log)

        # 7. Dispatch assignment notification email
        self._notify_employee(db, best_candidate, task)

        return assignment_log

    def _notify_employee(self, db: Session, employee: Employee, task: Task):
        user = db.query(User).filter(User.id == employee.user_id).first()
        if not user or not user.email:
            logger.warning(f"Unable to send notification email. User email for employee {employee.id} not found.")
            return

        subject = f"[Task Assignment] {task.title}"
        deadline_str = task.due_date.strftime("%Y-%m-%d") if task.due_date else "None"
        
        body = f"""Hello {employee.first_name} {employee.last_name},

You have been assigned a new task:

Title: {task.title}
Priority: {task.priority}
Deadline: {deadline_str}

Description:
{task.description or 'No description provided.'}

Please log into your agent portal to review: http://localhost:5173/tasks

Best regards,
Autonomous Business Automation System
"""

        smtp_host = os.getenv("SMTP_HOST")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_user = os.getenv("SMTP_USER")
        smtp_pass = os.getenv("SMTP_PASSWORD")

        if smtp_host and smtp_user:
            try:
                msg = MIMEText(body)
                msg["Subject"] = subject
                msg["From"] = smtp_user
                msg["To"] = user.email

                with smtplib.SMTP(smtp_host, smtp_port) as server:
                    server.starttls()
                    server.login(smtp_user, smtp_pass)
                    server.send_message(msg)
                logger.info(f"Assignment notification email sent successfully to {user.email}")
            except Exception as e:
                logger.error(f"Failed to send assignment notification email to {user.email}: {e}")
        else:
            # Fallback terminal logging
            logger.info("\n" + "="*70 + f"\n[SMTP NOT CONFIGURED - NOTIFICATION EMAIL SIMULATION]\nTo: {user.email}\nSubject: {subject}\nBody:\n{body}\n" + "="*70)

assignment_engine = EmployeeAssignmentEngine()
