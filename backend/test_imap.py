import imaplib
import os
from dotenv import load_dotenv

load_dotenv(override=True)

username = os.getenv("SMTP_USER")
password = os.getenv("SMTP_PASSWORD", "")

print(f"Connecting as {username}... password length: {len(password)}")
password = password.replace(" ", "")
try:
    mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    mail.login(username, password)
    mail.select("inbox")
    status, messages = mail.search(None, "UNSEEN")
    
    if status == "OK":
        email_ids = messages[0].split()
        print(f"Found {len(email_ids)} UNSEEN emails.")
    else:
        print(f"Search failed: {status}")
    
    mail.logout()
except Exception as e:
    print(f"Error: {e}")
