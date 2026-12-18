from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.api.deps import RoleChecker
from app.schemas import EmployeeResponse, EmployeeCreate, EmployeeUpdate
from app.services import emp_service
from app.models import User

router = APIRouter()

# Enforce Admin or Manager role for employee APIs
staff_required = RoleChecker(["Admin", "Manager"])

@router.get("/", response_model=List[EmployeeResponse])
def read_employees(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(staff_required)
):
    employees = emp_service.get_employees(db, skip=skip, limit=limit)
    result = []
    for emp in employees:
        user = db.query(User).filter(User.id == emp.user_id).first()
        emp_dict = emp.__dict__.copy()
        if user:
            emp_dict['email'] = user.email
            emp_dict['is_active'] = user.is_active
            
        if emp.department_id:
            from app.models.domain import Department
            dept = db.query(Department).filter(Department.id == emp.department_id).first()
            if dept:
                emp_dict['department_name'] = dept.name
                
        result.append(emp_dict)
    return result

@router.patch("/{emp_id}/approve")
def approve_employee(
    emp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_required)
):
    emp = emp_service.get_employee(db, emp_id=emp_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
        
    user = db.query(User).filter(User.id == emp.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Associated user not found")
        
    user.is_active = True
    db.commit()
    return {"message": "Employee approved successfully"}

@router.get("/{emp_id}", response_model=EmployeeResponse)
def read_employee_by_id(
    emp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_required)
):
    emp = emp_service.get_employee(db, emp_id=emp_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return emp

@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    obj_in: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_required)
):
    try:
        return emp_service.create(db, obj_in=obj_in)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{emp_id}", response_model=EmployeeResponse)
def update_employee(
    emp_id: UUID,
    obj_in: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_required)
):
    emp = emp_service.get_employee(db, emp_id=emp_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return emp_service.update(db, db_obj=emp, obj_in=obj_in)

@router.delete("/{emp_id}", response_model=EmployeeResponse)
def delete_employee(
    emp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_required)
):
    emp = emp_service.get_employee(db, emp_id=emp_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return emp_service.remove(db, id=emp_id)
