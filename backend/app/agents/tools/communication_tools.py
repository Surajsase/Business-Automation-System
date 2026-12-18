import os
import logging
from langchain_core.tools import tool
from app.services.communication_service import email_sender_service

logger = logging.getLogger("app.agents.tools.communication_tools")

STATIC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "static"))

@tool
def send_email_notification(recipient: str, subject: str, body: str, attachment_filename: str = None) -> str:
    """
    Sends an email notification to the recipient.
    Can optionally attach a file by providing the filename (e.g. 'report.pdf' or 'script.py').
    The tool will search the static/documents/, static/code_artifacts/, and static/uploads/ directories for the file.
    """
    try:
        attachment_path = None
        if attachment_filename:
            # Search for the file in known directories
            search_dirs = ["documents", "code_artifacts", "uploads"]
            for d in search_dirs:
                potential_path = os.path.join(STATIC_DIR, d, attachment_filename)
                if os.path.exists(potential_path):
                    attachment_path = potential_path
                    break
                    
            if not attachment_path:
                return f"Error: Attachment '{attachment_filename}' not found in any static directory."

        success = email_sender_service.send_email(
            recipient=recipient,
            subject=subject,
            body=body,
            attachment_path=attachment_path
        )
        
        if success:
            return f"Email successfully sent to {recipient}"
        else:
            return f"Failed to send email to {recipient}. Check logs for SMTP errors."

    except Exception as e:
        logger.error(f"send_email_notification failed: {e}")
        return f"Error sending email: {str(e)}"
