import imaplib, email, os
from email.header import decode_header
from dotenv import load_dotenv

load_dotenv()
user = os.getenv('GMAIL_USER') or os.getenv('EMAIL') or 'jays.iitkgp@gmail.com'
pwd = os.getenv('GMAIL_APP_PASSWORD') or os.getenv('GMAIL_PASSWORD') or os.getenv('EMAIL_PASSWORD')

mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login(user, pwd)

for folder in ['INBOX', '[Gmail]/Spam']:
    try:
        mail.select(folder)
        status, messages = mail.search(None, 'ALL')
        if messages[0]:
            msg_ids = messages[0].split()
            print(f'Folder {folder}: {len(msg_ids)} messages')
            for msg_id in reversed(msg_ids[-5:]):
                res, msg_data = mail.fetch(msg_id, '(RFC822.HEADER)')
                for part in msg_data:
                    if isinstance(part, tuple):
                        msg = email.message_from_bytes(part[1])
                        subj, enc = decode_header(msg.get('Subject', ''))[0]
                        if isinstance(subj, bytes):
                            subj = subj.decode(enc or 'utf-8', errors='ignore')
                        from_ = msg.get('From', '')
                        print(f'  [{folder}] ID {msg_id.decode()}: From={from_} | Subj={subj}')
    except Exception as e:
        print(f'Error reading {folder}: {e}')
