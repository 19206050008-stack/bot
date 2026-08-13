#!/usr/bin/env python3
"""run.py - Entry point utama pikey2."""
import sys, os, subprocess
from pathlib import Path

ROOT = Path(__file__).parent

def usage():
    lines = [
        "",
        "pikey2 - Auto Signup + Token Harvest + 9Router Manager",
        "",
        "PLATFORM        | BUTUH          | EMAIL GENERATOR",
        "----------------|----------------|--------------------",
        "grok            | tidak ada      | tempmail.lol (AUTO)",
        "kiro            | akun Google    | manual / gsuite",
        "claudefire      | akun Google    | manual / gsuite",
        "codebuddy       | Google + proxy | manual / gsuite",
        "tokengo         | akun Google    | manual / gsuite",
        "",
        "SIGNUP / HARVEST:",
        "  python run.py grok [N]          Signup N akun Grok (default: 1)",
        "  python run.py grok --router [N] Add N akun sso.txt ke 9router",
        "  python run.py kiro              Harvest Kiro refresh tokens",
        "  python run.py claudefire        Harvest Cloudflare AI tokens",
        "  python run.py codebuddy         Harvest Codebuddy OAuth tokens",
        "  python run.py tokengo           Harvest TokenGo API keys",
        "  python run.py gsuite [N] [domain]  Generate N akun Google Workspace",
        "",
        "EMAIL SERVICE (SMTP + Telegram Bot + Dashboard):",
        "  python run.py email             Start SMTP server, Telegram bot, and Dashboard",
        "",
        "9ROUTER TOOLS:",
        "  python run.py status            Cek status semua provider",
        "  python run.py test              Test chat completion",
        "  python run.py sync              Sync model ke VSCode",
        "",
        "CATATAN:",
        "  - Grok: fully automated, tidak butuh akun apapun",
        "  - Kiro/Claudefire/Codebuddy/TokenGo: isi accounts.txt dulu",
        "    Format: email@domain.com|password",
        "  - Codebuddy: wajib pakai residential proxy",
        "",
    ]
    print('\n'.join(lines))

def run_node(platform):
    run_js = ROOT / 'platforms' / platform / 'run.js'
    if not run_js.exists():
        print(f"ERROR: platforms/{platform}/run.js tidak ditemukan")
        return
    result = subprocess.run(['node', str(run_js)], cwd=str(ROOT / 'platforms'))
    sys.exit(result.returncode)

def run_email_service():
    """Jalankan SMTP server, Telegram bot, dan Web Dashboard secara paralel via subprocess."""
    import subprocess
    import sys
    
    py_bin = sys.executable
    
    print("[SYSTEM] Starting all email services...")
    
    # Set PYTHONPATH agar module imports bekerja
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.path.pathsep + env.get("PYTHONPATH", "")
    
    p_smtp = subprocess.Popen([py_bin, str(ROOT / 'email_service' / 'smtp_server.py')], env=env)
    p_bot = subprocess.Popen([py_bin, str(ROOT / 'email_service' / 'bot.py')], env=env)
    p_dash = subprocess.Popen([py_bin, str(ROOT / 'email_service' / 'dashboard.py')], env=env)
    
    print("  - SMTP server running on port 25 (or 1025)")
    print("  - Telegram bot running...")
    print("  - Web Dashboard running on http://localhost:3000")
    
    try:
        p_smtp.wait()
        p_bot.wait()
        p_dash.wait()
    except KeyboardInterrupt:
        print("[SYSTEM] Stopping all services...")
        p_smtp.terminate()
        p_bot.terminate()
        p_dash.terminate()

def main():
    args = sys.argv[1:]
    if not args:
        usage(); return

    cmd = args[0].lower()

    if cmd == 'grok':
        sys.argv = ['grok.py'] + args[1:]
        from platforms.grok.signup import main as grok_main
        grok_main()

    elif cmd == 'gsuite':
        if len(args) > 1: os.environ['COUNT'] = args[1]
        if len(args) > 2: os.environ['DOMAIN'] = args[2]
        env_file = ROOT / 'gsuite' / '.env'
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                if '=' in line and not line.startswith('#'):
                    k, v = line.split('=', 1)
                    os.environ.setdefault(k.strip(), v.strip())
        sys.path.insert(0, str(ROOT / 'gsuite'))
        
        if (ROOT / 'gsuite' / 'client_secret.json').exists():
            from gsuite.oauth_generate import main as gsuite_main
        else:
            from gsuite.generate import main as gsuite_main
        gsuite_main()

    elif cmd in ('kiro', 'claudefire', 'codebuddy', 'tokengo'):
        run_node(cmd)

    elif cmd == 'email':
        run_email_service()

    elif cmd == 'status':
        from router.status import main as m; m()

    elif cmd == 'test':
        from router.test_chat import main as m; m()

    elif cmd == 'sync':
        from router.sync_vscode import main as m; m()

    else:
        print(f"Unknown command: {cmd}")
        usage()

if __name__ == '__main__':
    main()
