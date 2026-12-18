import logging
from datetime import datetime, timezone
from celery import shared_task
from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.domain import Task, Employee, Notification, User

logger = logging.getLogger(__name__)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@celery_app.task(name="app.tasks.scheduler.check_deadlines")
def check_deadlines():
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        # Find tasks that are OPEN, ASSIGNED, IN_PROGRESS, REVIEW and have a deadline in the past
        breached_tasks = db.query(Task).filter(
            Task.status.in_(["OPEN", "ASSIGNED", "IN_PROGRESS", "REVIEW"]),
            Task.sla_deadline < now
        ).all()

        logger.info(f"Found {len(breached_tasks)} tasks breaching SLA.")
        for task in breached_tasks:
            process_escalation.delay(str(task.id))
            
    except Exception as e:
        logger.error(f"Error checking deadlines: {e}")
    finally:
        db.close()

@celery_app.task(name="app.tasks.scheduler.process_escalation")
def process_escalation(task_id_str: str):
    db = SessionLocal()
    try:
        task_id = uuid.UUID(task_id_str)
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return

        if task.status in ["RESOLVED", "CLOSED", "TESTING"]:
            return

        assigned_emp = None
        if task.assigned_to:
            assigned_emp = db.query(Employee).filter(Employee.id == task.assigned_to).first()

        level = task.escalation_level
        target_employee = None

        if level == 0:
            # Level 0: Reminder to the assigned employee (or creator if unassigned)
            if assigned_emp:
                target_employee = assigned_emp
                msg = f"REMINDER: Task '{task.title}' has breached its SLA."
            else:
                creator = db.query(User).filter(User.id == task.created_by).first()
                if creator:
                    dispatch_notification.delay(str(creator.id), str(task.id), "REMINDER", f"Task '{task.title}' is unassigned and overdue.")
        else:
            # Level 1+: Escalate up the chain
            if not assigned_emp:
                logger.warning(f"Task {task.id} is unassigned. Cannot escalate through hierarchy.")
                return

            current_emp = assigned_emp
            # Traverse hierarchy
            for _ in range(level):
                if current_emp.manager_id:
                    current_emp = db.query(Employee).filter(Employee.id == current_emp.manager_id).first()
                else:
                    break # Reached the top
            
            target_employee = current_emp
            msg = f"ESCALATION (Level {level}): Task '{task.title}' assigned to {assigned_emp.first_name} {assigned_emp.last_name} is overdue."

        if target_employee:
            dispatch_notification.delay(str(target_employee.user_id), str(task.id), "ESCALATION" if level > 0 else "REMINDER", msg)
            
        # Increment escalation level
        task.escalation_level += 1
        db.commit()

    except Exception as e:
        logger.error(f"Error processing escalation for task {task_id_str}: {e}")
    finally:
        db.close()


import uuid

@celery_app.task(name="app.tasks.scheduler.dispatch_notification")
def dispatch_notification(user_id_str: str, task_id_str: str, n_type: str, message: str):
    db = SessionLocal()
    try:
        # Create In-App Notification Record
        notification = Notification(
            user_id=uuid.UUID(user_id_str),
            task_id=uuid.UUID(task_id_str) if task_id_str and task_id_str != 'None' else None,
            channel="IN_APP",
            type=n_type,
            message=message,
            status="SENT",
            sent_at=datetime.now(timezone.utc)
        )
        db.add(notification)
        db.commit()

        # Simulate External Dispatch (Email, Slack, Teams)
        logger.info(f"[SLACK Dispatch] To User {user_id_str}: {message}")
        logger.info(f"[TEAMS Dispatch] To User {user_id_str}: {message}")
        logger.info(f"[EMAIL Dispatch] To User {user_id_str}: {message}")

    except Exception as e:
        logger.error(f"Error dispatching notification: {e}")
    finally:
        db.close()


@celery_app.task(name="app.tasks.scheduler.train_ml_models")
def train_ml_models():
    db = SessionLocal()
    try:
        from app.ml.training_pipeline import train_and_save_models
        success = train_and_save_models(db)
        if success:
            logger.info("ML Models trained successfully in background task.")
        else:
            logger.warning("ML Models training skipped or failed.")
    except Exception as e:
        logger.error(f"Error training ML models: {e}")
    finally:
        db.close()

@celery_app.task(name="app.tasks.scheduler.auto_sync_emails")
def auto_sync_emails():
    db = SessionLocal()
    try:
        from app.models.domain import Role, User
        from app.services.email_reader_service import email_reader_service
        from app.services.intake_service import intake_service
        
        employee_emails = [
            "surajsase0@gmail.com",
            "surajsas432@gmail.com",
            "23060361263014@gcoekolhapur.ac.in"
        ]
            
        emails = email_reader_service.fetch_unread_emails(employee_emails=employee_emails)
        
        for em in emails:
            title = f"Email: {em['subject']}"
            description = f"From: {em['sender']}\n\n{em['body']}"
            try:
                intake_service.create_unified_task(
                    db=db, 
                    title=title, 
                    description=description, 
                    source_channel="GMAIL", 
                    source_id=em['id'], 
                    extracted_text=em['body'], 
                    metadata_dict={"from": em['sender'], "subject": em['subject']}
                )
            except Exception as e:
                logger.error(f"Error creating auto-sync task: {e}")
                
        if emails:
            logger.info(f"Auto-synced {len(emails)} emails from employees.")
    except Exception as e:
        logger.error(f"Error in auto_sync_emails: {e}")
    finally:
        db.close()
