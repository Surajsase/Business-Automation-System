from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.api.deps import RoleChecker
from app.schemas import DepartmentResponse, DepartmentCreate, DepartmentUpdate
from app.services import dept_service
from app.models import User

router = APIRouter()

# Enforce Admin or Manager role for department modification APIs
staff_required = RoleChecker(["Admin", "Manager"])

@router.get("/", response_model=List[DepartmentResponse])
def read_departments(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    return dept_service.get_departments(db, skip=skip, limit=limit)

@router.get("/{dept_id}", response_model=DepartmentResponse)
def read_department_by_id(
    dept_id: UUID,
    db: Session = Depends(get_db)
):
    dept = dept_service.get_department(db, dept_id=dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    return dept

@router.post("/", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    obj_in: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_required)
):
    try:
        return dept_service.create(db, obj_in=obj_in)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{dept_id}", response_model=DepartmentResponse)
def update_department(
    dept_id: UUID,
    obj_in: DepartmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_required)
):
    dept = dept_service.get_department(db, dept_id=dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    return dept_service.update(db, db_obj=dept, obj_in=obj_in)

@router.delete("/{dept_id}", response_model=DepartmentResponse)
def delete_department(
    dept_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_required)
):
    dept = dept_service.get_department(db, dept_id=dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    return dept_service.remove(db, id=dept_id)
