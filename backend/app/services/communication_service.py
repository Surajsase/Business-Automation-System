import os
import smtplib
import logging
from email.message import EmailMessage
import mimetypes

logger = logging.getLogger("app.services.communication_service")

class EmailSenderService:
    def __init__(self):
        self.host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.port = int(os.getenv("SMTP_PORT", 587))
        self.username = os.getenv("SMTP_USER")
        self.password = os.getenv("SMTP_PASSWORD")

    def send_email(self, recipient: str, subject: str, body: str, attachment_path: str = None) -> bool:
        if not self.username or not self.password:
            logger.warning(f"SMTP credentials not found. MOCKING email to {recipient}")
            print(f"--- MOCK EMAIL ---")
            print(f"To: {recipient}")
            print(f"Subject: {subject}")
            print(f"Attachment: {attachment_path}")
            print(f"Body:\n{body}")
            print(f"------------------")
            return True

        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = self.username
            msg["To"] = recipient
            msg.set_content(body)

            if attachment_path and os.path.exists(attachment_path):
                ctype, encoding = mimetypes.guess_type(attachment_path)
                if ctype is None or encoding is not None:
                    ctype = "application/octet-stream"
                maintype, subtype = ctype.split("/", 1)

                with open(attachment_path, "rb") as f:
                    msg.add_attachment(
                        f.read(),
                        maintype=maintype,
                        subtype=subtype,
                        filename=os.path.basename(attachment_path)
                    )

            # Send the email
            with smtplib.SMTP(self.host, self.port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)

            logger.info(f"Email successfully sent to {recipient}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email to {recipient}: {e}")
            return False

email_sender_service = EmailSenderService()
