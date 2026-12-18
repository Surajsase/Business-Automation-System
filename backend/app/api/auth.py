from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app.core.database import get_db
from app.core.security import create_access_token
from app.schemas import Token, UserResponse, UserCreate
from app.services import auth_service, user_service

router = APIRouter()

@router.post("/login", response_model=Token)
def login(
    db: Session = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends()
):
    user = auth_service.authenticate(db, email=form_data.username, password=form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password"
        )
    elif not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer"
    }

@router.post("/register", response_model=UserResponse)
def register(
    obj_in: UserCreate,
    db: Session = Depends(get_db)
):
    try:
        user = user_service.create(db, obj_in=obj_in)
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

from app.schemas.schemas import EmployeeRegistrationRequest
from app.models.domain import Role, Employee, Department
import uuid

@router.post("/register-employee")
def register_employee(
    obj_in: EmployeeRegistrationRequest,
    db: Session = Depends(get_db)
):
    try:
        role = db.query(Role).filter(Role.name == "Employee").first()
        if not role:
            role = Role(id=uuid.uuid4(), name="Employee")
            db.add(role)
            db.commit()
            db.refresh(role)
        
        dept_id = None
        if obj_in.department_name:
            dept = db.query(Department).filter(Department.name == obj_in.department_name).first()
            if not dept:
                dept = Department(id=uuid.uuid4(), name=obj_in.department_name)
                db.add(dept)
                db.commit()
                db.refresh(dept)
            dept_id = dept.id

        user_create = UserCreate(
            email=obj_in.email,
            password=obj_in.password,
            is_active=False,
            role_id=role.id
        )
        
        user = user_service.create(db, obj_in=user_create)
        
        employee = Employee(
            id=uuid.uuid4(),
            user_id=user.id,
            department_id=dept_id,
            first_name=obj_in.first_name,
            last_name=obj_in.last_name,
            job_title=obj_in.job_title,
            skills=obj_in.skills,
            certifications=obj_in.certifications,
            experience_years=obj_in.experience_years
        )
        db.add(employee)
        db.commit()
        
        return {"message": "Registration successful. Please wait for Admin approval."}
    except ValueError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )
