from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Dict, Any, List

from app.core.database import get_db
from app.api.deps import get_current_user
from app.schemas.schemas import TaskAssignmentResponse
from app.models.domain import TaskAssignment, Task, Employee, Department, AIExtraction
from app.services.assignment_engine import assignment_engine
from app.models import User

router = APIRouter()

@router.get("/explain/{task_id}", response_model=TaskAssignmentResponse)
def explain_task_assignment_endpoint(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    assignment = db.query(TaskAssignment).filter(TaskAssignment.task_id == task_id).first()
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment explainability log not found for this task"
        )
    return TaskAssignmentResponse.model_validate(assignment)

@router.post("/evaluate/{task_id}", response_model=List[Dict[str, Any]])
def evaluate_task_assignment_candidates_endpoint(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found"
        )

    # Resolve task department/skills from AI Extraction
    ai_extraction = db.query(AIExtraction).filter(AIExtraction.task_id == task_id).first()
    task_skills = []
    dept_name = "Operations"
    
    if ai_extraction:
        dept_name = ai_extraction.department or "Operations"
        if ai_extraction.required_skills:
            task_skills = [s.strip() for s in ai_extraction.required_skills.split(",") if s.strip()]

    # Query candidate employees
    dept = db.query(Department).filter(Department.name.like(f"%{dept_name}%")).first()
    candidates = []
    if dept:
        candidates = db.query(Employee).filter(Employee.department_id == dept.id).all()
    if not candidates:
        candidates = db.query(Employee).all()

    results = []
    for cand in candidates:
        eval_res = assignment_engine.score_employee(
            db=db,
            employee=cand,
            task_skills=task_skills,
            task_title=task.title,
            task_desc=task.description or ""
        )
        results.append({
            "employee_id": str(cand.id),
            "name": f"{cand.first_name} {cand.last_name}",
            "job_title": cand.job_title,
            "department": dept_name,
            "score": eval_res["score"],
            "breakdown": eval_res["breakdown"]
        })

    # Sort candidates by score descending
    results.sort(key=lambda x: x["score"], reverse=True)
    return results
