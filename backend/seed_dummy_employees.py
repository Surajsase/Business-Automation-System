import os
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.core.security import get_password_hash
from app.models.domain import User, Role, Employee, Department

def seed_employees():
    db = SessionLocal()
    try:
        employee_role = db.query(Role).filter_by(name="Employee").first()
        if not employee_role:
            print("Employee role not found.")
            return

        # Fetch departments
        depts = {d.name: d for d in db.query(Department).all()}
        
        # 10 Aliased Employees
        dummy_data = [
            {"email": "surajsase0+finance@gmail.com", "name": "Finance Specialist", "dept": "Finance", "skills": "Budgeting, Accounting, Excel"},
            {"email": "surajsase0+legal@gmail.com", "name": "Legal Counsel", "dept": "Legal", "skills": "Contracts, Compliance, NDA"},
            {"email": "surajsase0+sysadmin@gmail.com", "name": "IT Systems Admin", "dept": "Engineering", "skills": "Network, Servers, Security"},
            {"email": "surajsase0+backend@gmail.com", "name": "Backend Developer", "dept": "Engineering", "skills": "Python, Database, API"},
            {"email": "surajsas432+support1@gmail.com", "name": "Customer Support Rep", "dept": "Customer Support", "skills": "Helpdesk, Communication"},
            {"email": "surajsas432+support2@gmail.com", "name": "Customer Support Lead", "dept": "Customer Support", "skills": "Escalations, Negotiation"},
            {"email": "surajsas432+frontend@gmail.com", "name": "Frontend Developer", "dept": "Engineering", "skills": "React, TypeScript, UI"},
            {"email": "23060361263014+ops@gcoekolhapur.ac.in", "name": "Operations Manager", "dept": "Operations", "skills": "Logistics, Scheduling"},
            {"email": "23060361263014+copywriter@gcoekolhapur.ac.in", "name": "Copywriter", "dept": "Marketing", "skills": "Writing, Blogging"},
            {"email": "23060361263014+recruiter@gcoekolhapur.ac.in", "name": "HR Recruiter", "dept": "HR", "skills": "Interviews, Sourcing"},
        ]

        password_hash = get_password_hash("password123")
        count = 0

        for data in dummy_data:
            # Check if user already exists
            existing_user = db.query(User).filter_by(email=data["email"]).first()
            if existing_user:
                print(f"Skipping {data['email']}, already exists.")
                continue

            # Check if dept exists, if not fallback to Engineering
            dept = depts.get(data["dept"])
            if not dept:
                print(f"Department {data['dept']} not found, falling back to Engineering")
                dept = depts.get("Engineering")

            user = User(
                email=data["email"],
                password_hash=password_hash,
                role_id=employee_role.id,
                is_active=True
            )
            db.add(user)
            db.flush() # get user id

            name_parts = data["name"].split(" ", 1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ""

            emp = Employee(
                user_id=user.id,
                department_id=dept.id,
                first_name=first_name,
                last_name=last_name,
                job_title=data["name"],
                skills=data["skills"]
            )
            db.add(emp)
            count += 1
            print(f"Added {data['name']} ({data['email']}) to {dept.name} with skills: {data['skills']}")

        db.commit()
        print(f"Successfully added {count} new aliased employees.")
        
    except Exception as e:
        db.rollback()
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_employees()
