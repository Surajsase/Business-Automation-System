import os
import imaplib
from dotenv import load_dotenv

load_dotenv()

mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login(os.getenv('SMTP_USER'), os.getenv('SMTP_PASSWORD'))
mail.select('inbox')

employees = ['surajsase0@gmail.com', 'surajsas432@gmail.com', '23060361263014@gcoekolhapur.ac.in']

for emp in employees:
    status, messages = mail.search(None, f'(UNSEEN FROM "{emp}")')
    print(f'Unseen from {emp}:', len(messages[0].split()) if messages[0] else 0)

mail.logout()
