#!/usr/bin/env python3
"""
oauth_generate.py — Otorisasi interaktif (OAuth 2.0) untuk membuat user GSuite.
"""
import os
import sys
import json
import random
import string
import time
from pathlib import Path

# Fix Windows terminal UTF-8
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# ── Config (from gsuite/.env) ─────────────────────────────────
_ROOT = Path(__file__).parent.parent
_envfile = Path(__file__).parent / '.env'
_env = {}
if _envfile.exists():
    for line in _envfile.read_text().splitlines():
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            _env[k.strip()] = v.strip()

def _env_or(key, default): return _env.get(key, os.environ.get(key, default))

DOMAIN   = _env_or('DOMAIN', '')
COUNT    = int(_env_or('COUNT', '10'))
CREDS    = Path(__file__).parent / 'client_secret.json'
TOKEN    = Path(__file__).parent / 'token.json'
OUT      = Path(__file__).parent / 'accounts.txt'
PASSWORD = _env_or('PASSWORD', '')

SCOPES = ['https://www.googleapis.com/auth/admin.directory.user']

def rand_password(length=16):
    lower = string.ascii_lowercase
    upper = string.ascii_uppercase
    digits = string.digits
    special = '!@#$'
    pwd = [
        random.choice(lower),
        random.choice(upper),
        random.choice(digits),
        random.choice(special)
    ]
    all_chars = lower + upper + digits + special
    pwd += random.choices(all_chars, k=length - 4)
    random.shuffle(pwd)
    return ''.join(pwd)

def rand_username():
    adj = ['happy','cool','fast','smart','brave','kind','wild','calm','bold','free']
    noun = ['eagle','wolf','tiger','panda','shark','lion','bear','fox','hawk','deer']
    num = random.randint(100, 999)
    return f"{random.choice(adj)}{random.choice(noun)}{num}"

def rand_name():
    first_names = ['Alex','Jordan','Casey','Riley','Morgan','Taylor','Jamie','Drew']
    last_names = ['Smith','Johnson','Williams','Brown','Jones','Miller','Davis']
    return random.choice(first_names), random.choice(last_names)

def get_credentials():
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError:
        print("ERROR: Install dependencies: pip install google-auth-oauthlib google-api-python-client")
        sys.exit(1)

    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
        
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS.exists():
                print(f"ERROR: {CREDS.name} tidak ditemukan di folder gsuite/")
                sys.exit(1)
            # Jalankan alur login interaktif via browser
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS), SCOPES)
            # Gunakan port 0 agar otomatis cari port yang kosong
            creds = flow.run_local_server(port=0)
            
        # Simpan token untuk run berikutnya
        with open(TOKEN, 'w') as token_file:
            token_file.write(creds.to_json())
            
    return creds

def main():
    if not DOMAIN:
        print("ERROR: Set DOMAIN di gsuite/.env")
        sys.exit(1)

    from googleapiclient.discovery import build
    
    print("="*60)
    print("GOOGLE WORKSPACE OAUTH GENERATOR")
    print("="*60)
    print(f"Domain      : {DOMAIN}")
    print(f"Count       : {COUNT}")
    print()

    # Otorisasi browser akan terbuka saat pertama kali dijalankan
    creds = get_credentials()
    service = build('admin', 'directory_v1', credentials=creds)

    results = []
    ok_n = 0
    fail_n = 0

    for i in range(COUNT):
        username = rand_username()
        first, last = rand_name()
        pwd = PASSWORD or rand_password()
        email = f'{username}@{DOMAIN}'

        user = {
            'name': {'givenName': first, 'familyName': last},
            'primaryEmail': email,
            'password': pwd,
            'changePasswordAtNextLogin': False,
        }
        try:
            result = service.users().insert(body=user).execute()
            ok_n += 1
            print(f"[{i+1:03d}] OK     {result['primaryEmail']}")
            results.append({'email': email, 'password': pwd})
        except Exception as e:
            fail_n += 1
            if '409' in str(e):
                print(f"[{i+1:03d}] EXISTS {email}")
            else:
                print(f"[{i+1:03d}] FAIL   {email} — {e}")
        
        time.sleep(1.5)

    if results:
        with open(OUT, 'a') as f:
            for r in results:
                f.write(f"{r['email']}|{r['password']}\n")
        print(f"\nSaved {ok_n} accounts to {OUT.name}")

    print(f"Done: {ok_n} created, {fail_n} failed/skipped")

if __name__ == '__main__':
    main()
