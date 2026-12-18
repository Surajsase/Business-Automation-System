from sqlalchemy.orm import Session
from typing import Optional, List, Any
from uuid import UUID

from app.core.security import get_password_hash, verify_password
from app.repositories import role_repo, user_repo, dept_repo, emp_repo, task_repo
from app.models import User, Role, Department, Employee, Task
from app.schemas import (
    UserCreate, UserUpdate,
    EmployeeCreate, EmployeeUpdate,
    DepartmentCreate, DepartmentUpdate,
    TaskCreate, TaskUpdate
)

class UserService:
    def get_user(self, db: Session, user_id: UUID) -> Optional[User]:
        return user_repo.get(db, id=user_id)

    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return user_repo.get_by_email(db, email=email)

    def get_users(self, db: Session, skip: int = 0, limit: int = 100) -> List[User]:
        return user_repo.get_multi(db, skip=skip, limit=limit)

    def create(self, db: Session, *, obj_in: UserCreate) -> User:
        # Check if email duplicate
        existing = user_repo.get_by_email(db, email=obj_in.email)
        if existing:
            raise ValueError("Email already registered")
            
        hashed_password = get_password_hash(obj_in.password)
        db_obj = User(
            email=obj_in.email,
            password_hash=hashed_password,
            role_id=obj_in.role_id,
            is_active=obj_in.is_active
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, *, db_obj: User, obj_in: UserUpdate) -> User:
        update_data = obj_in.model_dump(exclude_unset=True)
        if "password" in update_data and update_data["password"]:
            hashed_password = get_password_hash(update_data["password"])
            update_data["password_hash"] = hashed_password
            del update_data["password"]
        return user_repo.update(db, db_obj=db_obj, obj_in=update_data)

    def remove(self, db: Session, *, id: UUID) -> Optional[User]:
        return user_repo.remove(db, id=id)


class AuthService:
    def authenticate(self, db: Session, *, email: str, password: str) -> Optional[User]:
        user = user_repo.get_by_email(db, email=email)
        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user


class EmployeeService:
    def get_employee(self, db: Session, emp_id: UUID) -> Optional[Employee]:
        return emp_repo.get(db, id=emp_id)

    def get_employees(self, db: Session, skip: int = 0, limit: int = 100) -> List[Employee]:
        return emp_repo.get_multi(db, skip=skip, limit=limit)

    def create(self, db: Session, *, obj_in: EmployeeCreate) -> Employee:
        # Check if user already has profile
        existing = emp_repo.get_by_user_id(db, user_id=obj_in.user_id)
        if existing:
            raise ValueError("Employee profile already exists for this user")
        return emp_repo.create(db, obj_in=obj_in)

    def update(self, db: Session, *, db_obj: Employee, obj_in: EmployeeUpdate) -> Employee:
        return emp_repo.update(db, db_obj=db_obj, obj_in=obj_in)

    def remove(self, db: Session, *, id: UUID) -> Optional[Employee]:
        return emp_repo.remove(db, id=id)


class DepartmentService:
    def get_department(self, db: Session, dept_id: UUID) -> Optional[Department]:
        return dept_repo.get(db, id=dept_id)

    def get_departments(self, db: Session, skip: int = 0, limit: int = 100) -> List[Department]:
        return dept_repo.get_multi(db, skip=skip, limit=limit)

    def create(self, db: Session, *, obj_in: DepartmentCreate) -> Department:
        existing = dept_repo.get_by_name(db, name=obj_in.name)
        if existing:
            raise ValueError("Department already exists")
        return dept_repo.create(db, obj_in=obj_in)

    def update(self, db: Session, *, db_obj: Department, obj_in: DepartmentUpdate) -> Department:
        return dept_repo.update(db, db_obj=db_obj, obj_in=obj_in)

    def remove(self, db: Session, *, id: UUID) -> Optional[Department]:
        return dept_repo.remove(db, id=id)


class TaskService:
    def get_task(self, db: Session, task_id: UUID) -> Optional[Task]:
        from sqlalchemy.orm import joinedload
        return db.query(Task).options(
            joinedload(Task.assigned_employee),
            joinedload(Task.ai_extraction),
            joinedload(Task.assignment_log)
        ).filter(Task.id == task_id).first()

    def get_tasks(self, db: Session, skip: int = 0, limit: int = 100) -> List[Task]:
        from sqlalchemy.orm import joinedload
        return db.query(Task).options(
            joinedload(Task.assigned_employee),
            joinedload(Task.ai_extraction),
            joinedload(Task.assignment_log)
        ).order_by(Task.created_at.desc()).offset(skip).limit(limit).all()

    def create(self, db: Session, *, obj_in: TaskCreate) -> Task:
        return task_repo.create(db, obj_in=obj_in)

    def update(self, db: Session, *, db_obj: Task, obj_in: TaskUpdate) -> Task:
        return task_repo.update(db, db_obj=db_obj, obj_in=obj_in)

    def remove(self, db: Session, *, id: UUID) -> Optional[Task]:
        return task_repo.remove(db, id=id)

# Singletons for dependency injection
user_service = UserService()
auth_service = AuthService()
emp_service = EmployeeService()
dept_service = DepartmentService()
task_service = TaskService()
