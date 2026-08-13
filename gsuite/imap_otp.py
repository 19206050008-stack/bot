#!/usr/bin/env python3
"""
imap_otp.py — Membaca OTP dari Gmail Catch-All secara otomatis.
"""
import imaplib
import email
import re
import time

# ── CONFIG ────────────────────────────────────────────────────
IMAP_SERVER = "imap.gmail.com"
EMAIL_USER  = "emailku@gmail.com"      # Ganti dengan Gmail Anda
EMAIL_PASS  = "your-app-password"      # Ganti dengan Google App Password (bukan password biasa)
# ──────────────────────────────────────────────────────────────

def get_otp_from_gmail(target_email, timeout=120):
    """
    Koneksi ke Gmail via IMAP, cari email masuk untuk target_email, 
    lalu ekstrak 6 digit OTP atau format XXX-XXX.
    """
    print(f"Connecting to Gmail IMAP for {target_email}...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            mail = imaplib.IMAP4_SSL(IMAP_SERVER)
            mail.login(EMAIL_USER, EMAIL_PASS)
            mail.select("inbox")
            
            # Cari email belum terbaca (UNSEEN)
            status, messages = mail.search(None, "UNSEEN")
            if status != "OK":
                time.sleep(5)
                continue
                
            mail_ids = messages[0].split()
            for m_id in reversed(mail_ids):
                status, data = mail.fetch(m_id, "(RFC822)")
                if status != "OK":
                    continue
                
                raw_email = data[0][1]
                msg = email.message_from_bytes(raw_email)
                
                # Cek penerima (To) apakah cocok dengan email catch-all
                to_header = msg.get("To", "")
                if target_email.lower() not in to_header.lower():
                    continue
                
                # Ekstrak subject dan body
                subject = msg.get("Subject", "")
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body += part.get_payload(decode=True).decode(errors='replace')
                else:
                    body = msg.get_payload(decode=True).decode(errors='replace')
                
                full_text = f"{subject} {body}"
                
                # Cari OTP
                g = re.search(r'\b([A-Z0-9]{3}-[A-Z0-9]{3})\b', full_text, re.I)
                if g: 
                    mail.store(m_id, '+FLAGS', '\\Seen') # mark as read
                    mail.logout()
                    return g.group(1).replace('-', '')
                
                g2 = re.search(r'\b([0-9]{6})\b', full_text)
                if g2:
                    mail.store(m_id, '+FLAGS', '\\Seen')
                    mail.logout()
                    return g2.group(1)
            
            mail.logout()
        except Exception as e:
            print(f"IMAP Error: {e}")
            
        time.sleep(5)
        
    return None

if __name__ == "__main__":
    # Test run
    # code = get_otp_from_gmail("test@botku.xyz")
    # print("OTP:", code)
    pass
