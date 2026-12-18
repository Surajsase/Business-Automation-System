import imaplib
import email
import os
from email.header import decode_header
import logging

logger = logging.getLogger(__name__)

class EmailReaderService:
    def __init__(self):
        self.host = "imap.gmail.com"
        self.port = 993
        self.username = os.getenv("SMTP_USER")
        self.password = os.getenv("SMTP_PASSWORD")

    def fetch_unread_emails(self, employee_emails=None):
        if not self.username or not self.password:
            logger.error("IMAP credentials not found in environment variables (SMTP_USER / SMTP_PASSWORD)")
            return []

        try:
            # Connect to the server
            mail = imaplib.IMAP4_SSL(self.host, self.port)
            mail.login(self.username, self.password)
            mail.select("inbox")

            all_email_ids = []

            # If employee emails are provided, only search for those specific senders
            if employee_emails:
                for email_addr in employee_emails:
                    # Search for UNSEEN from this specific employee
                    status, messages = mail.search(None, f'(UNSEEN FROM "{email_addr}")')
                    if status == "OK" and messages[0]:
                        all_email_ids.extend(messages[0].split())
            else:
                # Fallback to fetching all UNSEEN if no list provided
                status, messages = mail.search(None, "UNSEEN")
                if status == "OK" and messages[0]:
                    all_email_ids.extend(messages[0].split())

            if not all_email_ids:
                mail.close()
                mail.logout()
                return []

            # Sort IDs to get the most recent ones
            all_email_ids.sort(key=lambda x: int(x))
            
            # Fetch the 5 most recent ones to prevent timeouts
            email_ids = all_email_ids[-5:]
            
            parsed_emails = []

            for e_id in email_ids:
                # Fetch the email body
                res, msg_data = mail.fetch(e_id, "(RFC822)")
                if res != "OK":
                    continue

                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        # Parse the bytes into an email object
                        msg = email.message_from_bytes(response_part[1])
                        
                        # Decode subject
                        subject, encoding = decode_header(msg["Subject"])[0]
                        if isinstance(subject, bytes):
                            subject = subject.decode(encoding if encoding else "utf-8")

                        # Get sender
                        from_ = msg.get("From", "")

                        # Get body and attachments
                        body = ""
                        attachments_text = ""
                        
                        if msg.is_multipart():
                            from app.services.file_processor import file_processor
                            for part in msg.walk():
                                content_type = part.get_content_type()
                                content_disposition = str(part.get("Content-Disposition"))
                                
                                # Extract text body
                                if content_type == "text/plain" and "attachment" not in content_disposition:
                                    try:
                                        body_part = part.get_payload(decode=True)
                                        if body_part:
                                            body += body_part.decode(errors='replace')
                                    except:
                                        pass
                                
                                # Extract attachments
                                elif "attachment" in content_disposition or part.get_filename():
                                    filename = part.get_filename()
                                    if filename:
                                        try:
                                            # Decode filename if encoded
                                            decoded_filename, enc = decode_header(filename)[0]
                                            if isinstance(decoded_filename, bytes):
                                                filename = decoded_filename.decode(enc if enc else "utf-8", errors='replace')
                                                
                                            attachment_bytes = part.get_payload(decode=True)
                                            if attachment_bytes:
                                                logger.info(f"Extracting attached file: {filename}")
                                                
                                                # Save file to disk for pandas analysis
                                                import uuid
                                                safe_filename = f"{uuid.uuid4().hex[:8]}_{filename}"
                                                upload_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "static", "uploads"))
                                                os.makedirs(upload_dir, exist_ok=True)
                                                file_path = os.path.join(upload_dir, safe_filename)
                                                
                                                with open(file_path, "wb") as f:
                                                    f.write(attachment_bytes)
                                                
                                                # Use file_processor for extraction based on extension
                                                ext = filename.split(".")[-1].lower() if "." in filename else ""
                                                
                                                if ext == "pdf" or "pdf" in content_type:
                                                    extracted = file_processor.parse_pdf(attachment_bytes)
                                                elif ext in ["doc", "docx"] or "word" in content_type or "officedocument" in content_type:
                                                    extracted = file_processor.parse_docx(attachment_bytes)
                                                elif ext == "csv" or "csv" in content_type:
                                                    extracted = file_processor.parse_csv(attachment_bytes)
                                                elif ext in ["txt", "text"] or "text/plain" in content_type:
                                                    extracted = file_processor.parse_txt(attachment_bytes)
                                                elif ext in ["jpg", "jpeg", "png", "webp", "gif"] or "image" in content_type:
                                                    extracted = file_processor.parse_image_ocr(attachment_bytes)
                                                else:
                                                    extracted = f"[Unsupported Format, size: {len(attachment_bytes)} bytes]"
                                                
                                                attachments_text += f"\n\n--- Attachment: {filename} ---\nSaved locally at: {file_path}\n{extracted.strip()}"
                                        except Exception as e:
                                            logger.warning(f"Failed to extract attachment {filename}: {e}")

                        else:
                            body_part = msg.get_payload(decode=True)
                            if body_part:
                                body = body_part.decode(errors='replace')
                        
                        # Combine body and attachments
                        full_body = body.strip() + attachments_text


                        parsed_emails.append({
                            "subject": subject,
                            "sender": from_,
                            "body": full_body,
                            "id": e_id.decode()
                        })

            # Optional: We could mark them as seen here, or rely on fetch doing it automatically. 
            # Note: Fetching (RFC822) automatically flags them as \Seen.

            mail.close()
            mail.logout()
            
            return parsed_emails

        except Exception as e:
            logger.error(f"Error fetching emails via IMAP: {str(e)}")
            return []

email_reader_service = EmailReaderService()
