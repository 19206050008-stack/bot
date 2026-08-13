import asyncio
import time
import email
from aiosmtpd.controller import Controller
from email_service.db import get_db

class MailDBHandler:
    async def handle_DATA(self, server, session, envelope):
        peer = session.peer
        mail_from = envelope.mail_from
        rcpt_tos = envelope.rcpt_tos
        data = envelope.content.decode('utf-8', errors='replace')
        
        # Parse email
        msg = email.message_from_string(data)
        subject = msg.get("Subject", "(No Subject)")
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body += part.get_payload(decode=True).decode(errors='replace')
        else:
            body = msg.get_payload(decode=True).decode(errors='replace')

        conn = get_db()
        cursor = conn.cursor()
        
        for rcpt in rcpt_tos:
            # Cek apakah email recipient aktif & belum expired
            cursor.execute("SELECT 1 FROM active_emails WHERE address = ? AND expires_at > ?", (rcpt.lower(), int(time.time())))
            is_active = cursor.fetchone()
            
            if is_active:
                cursor.execute("""
                    INSERT INTO messages (recipient, sender, subject, body, received_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (rcpt.lower(), mail_from, subject, body, int(time.time())))
                print(f"[SMTP] Email saved for: {rcpt}")
            else:
                print(f"[SMTP] Ignored email for inactive/expired: {rcpt}")
                
        conn.commit()
        conn.close()
        return '250 Message accepted for delivery'

def start_smtp():
    handler = MailDBHandler()
    # Gunakan port 25, fallback ke 1025 jika permission denied
    try:
        controller = Controller(handler, hostname='127.0.0.1', port=25)
        controller.start()
        print("[SMTP] Server started on port 25")
    except PermissionError:
        controller = Controller(handler, hostname='127.0.0.1', port=1025)
        controller.start()
        print("[SMTP] Permission denied for port 25. Server started on port 1025")
    
    # Keep running
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_forever()
    except KeyboardInterrupt:
        controller.stop()

if __name__ == "__main__":
    start_smtp()
