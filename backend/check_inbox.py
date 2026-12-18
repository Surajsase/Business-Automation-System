import os
import imaplib
from dotenv import load_dotenv

load_dotenv()

mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login(os.getenv('SMTP_USER'), os.getenv('SMTP_PASSWORD'))
mail.select('inbox')
status, messages = mail.search(None, 'ALL')
print('Inbox count:', len(messages[0].split()) if messages[0] else 0)

status, messages = mail.search(None, 'UNSEEN')
print('Unseen count:', len(messages[0].split()) if messages[0] else 0)

try:
    mail.select('"[Gmail]/Spam"')
    status, messages = mail.search(None, 'ALL')
    print('Spam count:', len(messages[0].split()) if messages[0] else 0)
except Exception as e:
    print("Spam error:", e)

mail.logout()
