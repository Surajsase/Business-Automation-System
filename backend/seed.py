import uuid
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.core.security import get_password_hash
from app.models import Role, User, Department, Employee, Task

def seed_db():
    db = SessionLocal()
    try:
        print("Starting seeding...")
        
        # 1. Create Roles
        admin_role = db.query(Role).filter(Role.name == "Admin").first()
        if not admin_role:
            admin_role = Role(name="Admin", description="System administrator with full access")
            db.add(admin_role)
            print("Added Admin role")
            
        employee_role = db.query(Role).filter(Role.name == "Employee").first()
        if not employee_role:
            employee_role = Role(name="Employee", description="Standard corporate employee")
            db.add(employee_role)
            print("Added Employee role")
            
        agent_role = db.query(Role).filter(Role.name == "Agent").first()
        if not agent_role:
            agent_role = Role(name="Agent", description="Autonomous background processing agent")
            db.add(agent_role)
            print("Added Agent role")
            
        db.commit()
        
        # Refresh roles
        db.refresh(admin_role)
        db.refresh(employee_role)
        db.refresh(agent_role)
        
        # 2. Create Users
        admin_user = db.query(User).filter(User.email == "admin@example.com").first()
        if not admin_user:
            admin_user = User(
                email="admin@example.com",
                password_hash=get_password_hash("password123"),
                role_id=admin_role.id,
                is_active=True
            )
            db.add(admin_user)
            print("Added Admin user")
            
        employee_user = db.query(User).filter(User.email == "employee@example.com").first()
        if not employee_user:
            employee_user = User(
                email="employee@example.com",
                password_hash=get_password_hash("password123"),
                role_id=employee_role.id,
                is_active=True
            )
            db.add(employee_user)
            print("Added Employee user")
            
        agent_user = db.query(User).filter(User.email == "agent@example.com").first()
        if not agent_user:
            agent_user = User(
                email="agent@example.com",
                password_hash=get_password_hash("password123"),
                role_id=agent_role.id,
                is_active=True
            )
            db.add(agent_user)
            print("Added Agent user")

        # Seed Rahul, Amit, Priya users
        rahul_user = db.query(User).filter(User.email == "rahul@example.com").first()
        if not rahul_user:
            rahul_user = User(
                email="rahul@example.com",
                password_hash=get_password_hash("password123"),
                role_id=employee_role.id,
                is_active=True
            )
            db.add(rahul_user)
            print("Added Rahul user")

        amit_user = db.query(User).filter(User.email == "amit@example.com").first()
        if not amit_user:
            amit_user = User(
                email="amit@example.com",
                password_hash=get_password_hash("password123"),
                role_id=employee_role.id,
                is_active=True
            )
            db.add(amit_user)
            print("Added Amit user")

        priya_user = db.query(User).filter(User.email == "priya@example.com").first()
        if not priya_user:
            priya_user = User(
                email="priya@example.com",
                password_hash=get_password_hash("password123"),
                role_id=employee_role.id,
                is_active=True
            )
            db.add(priya_user)
            print("Added Priya user")
            
        db.commit()
        
        # Refresh users
        db.refresh(admin_user)
        db.refresh(employee_user)
        db.refresh(agent_user)
        db.refresh(rahul_user)
        db.refresh(amit_user)
        db.refresh(priya_user)
        
        # 3. Create Departments
        finance_dept = db.query(Department).filter(Department.name == "Finance").first()
        if not finance_dept:
            finance_dept = Department(name="Finance")
            db.add(finance_dept)
            print("Added Finance department")
            
        operations_dept = db.query(Department).filter(Department.name == "Operations").first()
        if not operations_dept:
            operations_dept = Department(name="Operations")
            db.add(operations_dept)
            print("Added Operations department")
            
        hr_dept = db.query(Department).filter(Department.name == "HR").first()
        if not hr_dept:
            hr_dept = Department(name="HR")
            db.add(hr_dept)
            print("Added HR department")

        it_dept = db.query(Department).filter(Department.name == "IT").first()
        if not it_dept:
            it_dept = Department(name="IT")
            db.add(it_dept)
            print("Added IT department")
            
        db.commit()
        
        # Refresh departments
        db.refresh(finance_dept)
        db.refresh(operations_dept)
        db.refresh(hr_dept)
        db.refresh(it_dept)
        
        # 4. Create Employees
        admin_emp = db.query(Employee).filter(Employee.user_id == admin_user.id).first()
        if not admin_emp:
            admin_emp = Employee(
                user_id=admin_user.id,
                department_id=operations_dept.id,
                first_name="Admin",
                last_name="User",
                job_title="System Administrator",
                skills="System Administration, Operations, Troubleshooting",
                certifications="AWS Architect",
                experience_years=12,
                availability_status="AVAILABLE"
            )
            db.add(admin_emp)
            print("Added Admin employee profile")
            
        employee_emp = db.query(Employee).filter(Employee.user_id == employee_user.id).first()
        if not employee_emp:
            employee_emp = Employee(
                user_id=employee_user.id,
                department_id=hr_dept.id,
                first_name="Bob",
                last_name="Jones",
                job_title="HR Associate",
                skills="Recruiting, Sourcing, Hiring",
                certifications="PHR",
                experience_years=4,
                availability_status="AVAILABLE"
            )
            db.add(employee_emp)
            print("Added Bob Jones employee profile")

        # Seed IT department employees
        rahul_emp = db.query(Employee).filter(Employee.user_id == rahul_user.id).first()
        if not rahul_emp:
            rahul_emp = Employee(
                user_id=rahul_user.id,
                department_id=it_dept.id,
                first_name="Rahul",
                last_name="Sharma",
                job_title="DevOps Engineer",
                skills="Kubernetes, Docker, AWS, DevOps, Go",
                certifications="CKA, AWS Professional",
                experience_years=8,
                availability_status="AVAILABLE"
            )
            db.add(rahul_emp)
            print("Added Rahul Sharma employee profile")

        amit_emp = db.query(Employee).filter(Employee.user_id == amit_user.id).first()
        if not amit_emp:
            amit_emp = Employee(
                user_id=amit_user.id,
                department_id=it_dept.id,
                first_name="Amit",
                last_name="Patel",
                job_title="Linux Engineer",
                skills="Kubernetes, Linux, Python, CI/CD",
                certifications="CKA",
                experience_years=5,
                availability_status="AVAILABLE"
            )
            db.add(amit_emp)
            print("Added Amit Patel employee profile")

        priya_emp = db.query(Employee).filter(Employee.user_id == priya_user.id).first()
        if not priya_emp:
            priya_emp = Employee(
                user_id=priya_user.id,
                department_id=it_dept.id,
                first_name="Priya",
                last_name="Nair",
                job_title="Fullstack Developer",
                skills="Docker, Git, Javascript, Webdev",
                certifications="None",
                experience_years=3,
                availability_status="AVAILABLE"
            )
            db.add(priya_emp)
            print("Added Priya Nair employee profile")
            
        db.commit()
        
        # Update departments with managers
        finance_dept.manager_id = admin_emp.id
        operations_dept.manager_id = admin_emp.id
        hr_dept.manager_id = employee_emp.id
        it_dept.manager_id = rahul_emp.id
        
        # Establish Management Hierarchy:
        # Director (Admin) -> Manager (Bob) -> Team Lead (Rahul) -> Employees (Amit, Priya)
        employee_emp.manager_id = admin_emp.id
        rahul_emp.manager_id = employee_emp.id
        amit_emp.manager_id = rahul_emp.id
        priya_emp.manager_id = rahul_emp.id
        
        db.commit()

        
        # 5. Create Tasks
        tasks_count = db.query(Task).count()
        if tasks_count == 0:
            tasks_list = [
                Task(title="Process Q3 Invoice Batch", status="IN_PROGRESS", priority="HIGH", created_by=admin_user.id),
                Task(title="Send Weekly Performance Report", status="CLOSED", priority="MEDIUM", created_by=employee_user.id),
                Task(title="Onboard New HR Employees", status="OPEN", priority="CRITICAL", created_by=employee_user.id),
                Task(title="Audit Finance Department Logs", status="OPEN", priority="HIGH", created_by=admin_user.id),
                Task(title="Generate Monthly Analytics", status="REVIEW", priority="MEDIUM", created_by=admin_user.id),
                Task(title="Update Vendor Contracts", status="IN_PROGRESS", priority="LOW", created_by=employee_user.id),
            ]
            db.add_all(tasks_list)
            print("Added default tasks")
            db.commit()
            
        print("Seeding completed successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
