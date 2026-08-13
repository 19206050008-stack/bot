#!/usr/bin/env python3
"""
generate.py — Generate akun Google Workspace via Admin SDK API.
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

DOMAIN       = _env_or('DOMAIN', '')
COUNT        = int(_env_or('COUNT', '10'))
ADMIN_EMAIL  = _env_or('ADMIN_EMAIL', '')
PASSWORD     = _env_or('PASSWORD', '')
CREDS        = Path(__file__).parent / 'service_account_credentials.json'
OUT          = Path(__file__).parent / 'accounts.txt'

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

def build_service():
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        print("ERROR: Install dependencies: pip install google-auth google-api-python-client")
        sys.exit(1)

    if not CREDS.exists():
        print(f"ERROR: {CREDS.name} tidak ditemukan di folder gsuite/")
        sys.exit(1)

    admin_mail = ADMIN_EMAIL or f'admin@{DOMAIN}'
    
    # Authenticate dengan delegasi Super Admin
    credentials = service_account.Credentials.from_service_account_file(
        str(CREDS), scopes=SCOPES
    ).with_subject(admin_mail)

    return build('admin', 'directory_v1', credentials=credentials)

def create_user(service, domain, pwd_fixed):
    username = rand_username()
    first, last = rand_name()
    password = pwd_fixed or rand_password()
    email = f'{username}@{domain}'

    user = {
        'name': {'givenName': first, 'familyName': last},
        'primaryEmail': email,
        'password': password,
        'changePasswordAtNextLogin': False,
    }
    try:
        result = service.users().insert(body=user).execute()
        return {'email': result['primaryEmail'], 'password': password, 'status': 'ok'}
    except Exception as e:
        # 409 = User already exists
        if '409' in str(e):
            return {'email': email, 'password': password, 'status': 'exists'}
        return {'email': email, 'password': password, 'status': f'error: {e}'}

def main():
    if not DOMAIN:
        print("ERROR: Set DOMAIN di gsuite/.env")
        sys.exit(1)

    print("="*60)
    print("GOOGLE WORKSPACE BATCH USER GENERATOR")
    print("="*60)
    print(f"Domain      : {DOMAIN}")
    print(f"Count       : {COUNT}")
    print(f"Admin Email : {ADMIN_EMAIL or f'admin@{DOMAIN}'}")
    print()

    service = build_service()
    results = []
    ok_n = 0
    fail_n = 0

    for i in range(COUNT):
        res = create_user(service, DOMAIN, PASSWORD)
        status = res['status']
        if status == 'ok':
            ok_n += 1
            print(f"[{i+1:03d}] OK     {res['email']}")
            results.append(res)
        elif status == 'exists':
            fail_n += 1
            print(f"[{i+1:03d}] EXISTS {res['email']}")
        else:
            fail_n += 1
            print(f"[{i+1:03d}] FAIL   {res['email']} — {status}")
        
        # Google limit: max 10 users per second untuk fresh accounts
        time.sleep(1.5)

    if results:
        with open(OUT, 'a') as f:
            for r in results:
                f.write(f"{r['email']}|{r['password']}\n")
        print(f"\nSaved {ok_n} accounts to {OUT.name}")

    print(f"Done: {ok_n} created, {fail_n} failed/skipped")

if __name__ == '__main__':
    main()
