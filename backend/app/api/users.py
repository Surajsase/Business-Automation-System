from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.api.deps import get_current_user, RoleChecker
from app.schemas import UserResponse, UserCreate, UserUpdate
from app.services import user_service
from app.models import User

router = APIRouter()

# Enforce Admin role for all user management APIs
admin_required = RoleChecker(["Admin"])

@router.get("/me")
def read_user_me(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "role_id": current_user.role_id,
        "role": current_user.role.name if current_user.role else None,
        "is_active": current_user.is_active,
        "first_name": current_user.employee_profile.first_name if current_user.employee_profile else None,
        "last_name": current_user.employee_profile.last_name if current_user.employee_profile else None,
    }

@router.get("/", response_model=List[UserResponse])
def read_users(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(admin_required)
):
    return user_service.get_users(db, skip=skip, limit=limit)

@router.get("/{user_id}", response_model=UserResponse)
def read_user_by_id(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):
    user = user_service.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    obj_in: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):
    try:
        return user_service.create(db, obj_in=obj_in)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    obj_in: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):
    user = user_service.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_service.update(db, db_obj=user, obj_in=obj_in)

@router.delete("/{user_id}", response_model=UserResponse)
def delete_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):
    user = user_service.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_service.remove(db, id=user_id)
