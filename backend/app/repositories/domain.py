from sqlalchemy.orm import Session
from typing import Optional, List, Any
from app.repositories.base import BaseRepository
from app.models import Role, User, Department, Employee, Task

class RoleRepository(BaseRepository[Role]):
    def __init__(self):
        super().__init__(Role)

    def get_by_name(self, db: Session, name: str) -> Optional[Role]:
        return db.query(Role).filter(Role.name == name).first()

class UserRepository(BaseRepository[User]):
    def __init__(self):
        super().__init__(User)

    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()

class DepartmentRepository(BaseRepository[Department]):
    def __init__(self):
        super().__init__(Department)

    def get_by_name(self, db: Session, name: str) -> Optional[Department]:
        return db.query(Department).filter(Department.name == name).first()

class EmployeeRepository(BaseRepository[Employee]):
    def __init__(self):
        super().__init__(Employee)

    def get_by_user_id(self, db: Session, user_id: Any) -> Optional[Employee]:
        return db.query(Employee).filter(Employee.user_id == user_id).first()

class TaskRepository(BaseRepository[Task]):
    def __init__(self):
        super().__init__(Task)

    def get_by_creator(self, db: Session, user_id: Any, skip: int = 0, limit: int = 100) -> List[Task]:
        return db.query(Task).filter(Task.created_by == user_id).offset(skip).limit(limit).all()

# Singletons for dependency injection
role_repo = RoleRepository()
user_repo = UserRepository()
dept_repo = DepartmentRepository()
emp_repo = EmployeeRepository()
task_repo = TaskRepository()
