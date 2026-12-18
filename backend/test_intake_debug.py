import os
from dotenv import load_dotenv
load_dotenv(override=True)

from app.services.email_reader_service import email_reader_service
from app.services.intake_service import intake_service
from app.core.database import SessionLocal
from traceback import print_exc

db = SessionLocal()
print("Fetching emails...")
emails = email_reader_service.fetch_unread_emails()
print(f"Fetched {len(emails)} emails.")

for em in emails:
    title = f"Email: {em['subject']}"
    description = f"From: {em['sender']}\n\n{em['body']}"
    print(f"Processing email: {title}")
    
    try:
        db_task = intake_service.create_unified_task(
            db=db,
            title=title,
            description=description,
            source_channel="EMAIL",
            source_id=em['id'],
            extracted_text=em['body'],
            metadata_dict={
                "sender": em['sender'],
                "subject": em['subject']
            },
            created_by=None
        )
        print(f"Successfully created task: {db_task.id}")
    except Exception as e:
        print(f"Failed to process email into task:")
        print_exc()

