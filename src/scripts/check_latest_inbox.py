import os
import imaplib
import email
from email.header import decode_header
from dotenv import load_dotenv

load_dotenv('D:/Projects/PRACTICE/firecrawl_test/.env')

def clean_header(val):
    if not val:
        return ""
    decoded_list = decode_header(val)
    parts = []
    for text, encoding in decoded_list:
        if isinstance(text, bytes):
            parts.append(text.decode(encoding or "utf-8", errors="ignore"))
        else:
            parts.append(str(text))
    return "".join(parts)

pw = os.getenv('GMAIL_APP_PASSWORD') or os.getenv('IMAP_PASSWORD')
pw = pw.replace(' ', '')
mail = imaplib.IMAP4_SSL('imap.gmail.com', 993)
mail.login('jays.iitkgp@gmail.com', pw)
mail.select('INBOX')

status, messages = mail.search(None, 'ALL')
msg_ids = messages[0].split()
print('Total msgs in INBOX:', len(msg_ids))

for mid in msg_ids[-10:]:
    res, data = mail.fetch(mid, '(RFC822)')
    msg = email.message_from_bytes(data[0][1])
    sender = clean_header(msg.get("From"))
    subject = clean_header(msg.get("Subject"))
    date_str = msg.get("Date")
    print(f"ID {mid.decode()}: From: {sender} | Subj: {subject} | Date: {date_str}")
    
    # print body if Oracle or DP World or verification
    if any(k in (sender + subject).lower() for k in ["oracle", "dp world", "verification", "code", "identity"]):
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                ctype = part.get_content_type()
                if ctype == "text/plain":
                    body += part.get_payload(decode=True).decode("utf-8", errors="ignore")
                elif ctype == "text/html" and not body:
                    body += part.get_payload(decode=True).decode("utf-8", errors="ignore")
        else:
            body = msg.get_payload(decode=True).decode("utf-8", errors="ignore")
        print("BODY SNIPPET:", body[:300].strip())
        print("-" * 50)

mail.logout()
