#!/usr/bin/env python3
"""grok-signup.py — Auto-register akun Grok (x.ai). DrissionPage + Chrome."""
import sys, time, re, json, os, shutil, subprocess, tempfile, platform, secrets
from pathlib import Path

# Fix Windows terminal UTF-8
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# ── Config (from .env) ────────────────────────────────────────
_env = {}
# root project = 2 level up dari signup/grok.py
_ROOT = Path(__file__).parent  # platforms/grok/

_envfile = _ROOT / '.env'
if _envfile.exists():
    for line in _envfile.read_text().splitlines():
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            _env[k.strip()] = v.strip()

def _env_or(key, default): return _env.get(key, default)

PASSWORD     = _env_or('PASSWORD', 'change-me')
ENC_DIR      = Path(__file__).parent / 'turnstilePatch'
OUT          = _ROOT / 'sso.txt'
SIGNUP       = 'https://accounts.x.ai/sign-up?redirect=grok-com'
ROUTER9      = _env_or('ROUTER9_URL', '')
ROUTER9_PASS = _env_or('ROUTER9_PASS', '')
TURNSTILE_KEY_URL = _env_or('TURNSTILE_KEY_URL', 'http://dezz.my.id/turnstile-key')

import curl_cffi.requests as creq

# ── Unlock turnstile extension ────────────────────────────────
def find_openssl():
    for c in ['openssl', r'C:\mingw64\bin\openssl.exe',
              r'C:\Program Files\Git\usr\bin\openssl.exe']:
        try:
            if subprocess.run([c, 'version'], capture_output=True).returncode == 0:
                return c
        except FileNotFoundError:
            continue
    raise RuntimeError("openssl not found")

def unlock_turnstile():
    enc_js = ENC_DIR / 'script.enc'
    enc_mf = ENC_DIR / 'manifest.enc'
    if not enc_js.exists() or not enc_mf.exists():
        raise RuntimeError(f"missing turnstilePatch/*.enc")
    r = creq.get(TURNSTILE_KEY_URL, timeout=15)
    if r.status_code != 200:
        raise RuntimeError(f"key server HTTP {r.status_code}")
    key = r.text.strip()
    openssl = find_openssl()
    tmp = Path(tempfile.mkdtemp(prefix='tsp-'))
    for src, name in ((enc_js, 'script.js'), (enc_mf, 'manifest.json')):
        p = subprocess.run(
            [openssl, 'enc', '-d', '-aes-256-cbc', '-pbkdf2',
             '-in', str(src), '-out', str(tmp / name), '-pass', f'pass:{key}'],
            capture_output=True, text=True)
        if p.returncode != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            raise RuntimeError(f"decrypt {name}: {p.stderr.strip()}")
    return str(tmp)

# ── ANSI ──────────────────────────────────────────────────────
GRN,RED,YEL,CYN,DIM,RST = '\033[32m','\033[31m','\033[33m','\033[36m','\033[2m','\033[0m'
SP = '⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'
W = 74
BAR_FILLED, BAR_EMPTY = '■', '□'

if platform.system() == 'Windows':
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleMode(ctypes.windll.kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass

def clear_line(): sys.stdout.write('\r\033[K'); sys.stdout.flush()
def step(n, msg):  print(f"\n  {CYN}[{n:02d}]{RST} {msg}")
def ok(msg):       print(f"    {GRN}✓{RST} {msg}")
def no(msg):       print(f"    {RED}✗{RST} {msg}")
def wait(msg):     print(f"    {YEL}→{RST} {msg}")
def table_sep():   print(f"  {DIM}{'─'*70}{RST}")
def prog_bar(cur, total, width=40):
    if not total: return ""
    filled = int(cur / total * width)
    return f"[{GRN}{BAR_FILLED*filled}{RST}{DIM}{BAR_EMPTY*(width-filled)}{RST}]"

def header(count, total, ok_n, fail_n, t_start):
    print(f"\n{CYN} ─── [ GROK SIGNUP RUNNER ] ──{'─'*(W-31)}{RST}")
    state = f"[●] Running: {count}/{total}" if count < total else f"[✓] Done: {total}/{total}"
    print(f"  {state}  |  [✓] {ok_n} SUCCESS  |  [×] {fail_n} FAILED  |  {time.time()-t_start:.1f}s")
    print(f"{CYN}{'─'*W}{RST}")

def footer(ok_n, total, t_start):
    print(f"\n {DIM}[ Diagnostics ]{'─'*(W-17)}{RST}")
    rate = ok_n / max(1, (time.time()-t_start)/60)
    print(f"  Health {ok_n/max(1,total)*100:.1f}%  |  Speed {rate:.1f}/m  |  Errors {total-ok_n}")
    print(f"  TOTAL {prog_bar(ok_n,total)} {ok_n}/{total} {int(ok_n/total*100) if total else 0}%")

# ── Temp Mail (tempmail.lol) ─────────────────────────────────
class Mail:
    """tempmail.lol v2 — free, no signup, random domains."""
    _API = 'https://api.tempmail.lol/v2'

    def __init__(self):
        self.s = creq.Session()
        self.s.headers.update({'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json',
                               'Content-Type': 'application/json'})
        self.addr = None
        self._token = None

    def create(self):
        r = self.s.post(f'{self._API}/inbox/create', json={}, timeout=15)
        r.raise_for_status()
        data = r.json()
        self.addr = data.get('address') or data.get('email', '')
        self._token = data.get('token', '')
        if not self.addr:
            raise RuntimeError(f'tempmail.lol: empty email: {data}')
        return self.addr

    def peek_code(self):
        r = self.s.get(f'{self._API}/inbox', params={'token': self._token}, timeout=15)
        if r.status_code != 200: return None
        for m in r.json().get('emails', []):
            txt = ' '.join([m.get('subject',''), m.get('body',''), m.get('html','')])
            g = re.search(r'\b([A-Z0-9]{3}-[A-Z0-9]{3})\b', txt, re.I)
            if g: return g.group(1).replace('-', '')
            g = re.search(r'\b([0-9]{6})\b', txt)
            if g: return g.group(1)
        return None

    def wait_code(self, timeout=120):
        t = time.time()
        while time.time() - t < timeout:
            c = self.peek_code()
            if c: return c
            time.sleep(4)
        return None

# ── 9Router ──────────────────────────────────────────────────
class Router9:
    def __init__(self):
        self.s = creq.Session()
        self.s.headers.update({'Accept':'application/json','Content-Type':'application/json'})
    def login(self):
        r = self.s.post(f'{ROUTER9}/api/auth/login', json={'password':ROUTER9_PASS}, timeout=15)
        return r.json().get('success', False)
    def device_code(self):
        return self.s.get(f'{ROUTER9}/api/oauth/grok-cli/device-code', timeout=10).json()
    def poll(self, device_code, code_verifier):
        return self.s.post(f'{ROUTER9}/api/oauth/grok-cli/poll',
                           json={'deviceCode': device_code, 'codeVerifier': code_verifier}, timeout=10).json()
    def list_providers(self):
        conns = self.s.get(f'{ROUTER9}/api/providers', timeout=15).json().get('connections', [])
        return [c for c in conns if c.get('provider') == 'grok-cli']

# ── DrissionPage helpers ──────────────────────────────────────
def make_browser(ext_path=None):
    from DrissionPage import ChromiumPage, ChromiumOptions
    co = ChromiumOptions()
    co.auto_port()
    co.set_argument('--no-sandbox')
    co.set_argument('--disable-dev-shm-usage')
    co.set_argument('--disable-blink-features=AutomationControlled')
    co.set_argument('--window-size=1280,1024')
    co.set_timeouts(base=1)
    if ext_path:
        co.add_extension(ext_path)
    return ChromiumPage(co)

def solve_turnstile(page):
    """Klik checkbox turnstile di dalam shadow DOM iframe — teknik ReinerBRO."""
    page.run_js("try { turnstile.reset() } catch(e) {}")
    for i in range(15):
        try:
            tok = page.run_js("try { return turnstile.getResponse() } catch(e) { return null }")
            if tok:
                return tok
            inp = page.ele('@name=cf-turnstile-response')
            if inp:
                wrapper = inp.parent()
                iframe = wrapper.shadow_root.ele('tag:iframe')
                iframe.run_js("""
                    window.dtp = 1;
                    let sx = Math.floor(Math.random()*(1200-800+1))+800;
                    let sy = Math.floor(Math.random()*(600-400+1))+400;
                    Object.defineProperty(MouseEvent.prototype,'screenX',{value:sx});
                    Object.defineProperty(MouseEvent.prototype,'screenY',{value:sy});
                """)
                body = iframe.ele('tag:body').shadow_root
                btn = body.ele('tag:input')
                if btn:
                    btn.click()
                    ok(f"turnstile clicked at {i}s")
        except Exception as e:
            pass
        time.sleep(1)
    raise RuntimeError("Turnstile timeout 15s")

def set_input(page, selector, value):
    """Set input value React-safe."""
    page.run_js(f"""
        const inp = document.querySelector('{selector}');
        if (!inp) return;
        const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set;
        const tracker = inp._valueTracker;
        if (tracker) tracker.setValue('');
        setter.call(inp, {json.dumps(value)});
        inp.dispatchEvent(new InputEvent('input',{{bubbles:true}}));
        inp.dispatchEvent(new Event('change',{{bubbles:true}}));
    """)

# ── Main flow ─────────────────────────────────────────────────
def run_one(browser, ext_path):
    page = browser

    # 1
    step(1, "Open x.ai signup")
    page.get(SIGNUP)
    time.sleep(3)
    ok("page loaded")

    # 2
    step(2, "Sign up with email")
    clicked = page.run_js(r"""
        const btn = [...document.querySelectorAll('button,a,[role=button]')]
            .find(n => /sign.?up.*email|email/i.test(n.innerText||''));
        if (btn) { btn.click(); return true; }
        return false;
    """)
    if not clicked:
        raise RuntimeError("Sign up with email button not found")
    page.wait.eles_loaded('@type=email', timeout=10)
    ok("email form")

    # 3
    step(3, "Create temp email")
    mail = Mail()
    addr = mail.create()
    wait(addr)
    set_input(page, 'input[type=email]', addr)
    time.sleep(0.5)
    # submit
    page.run_js(r"""
        const btn = [...document.querySelectorAll('button')]
            .find(n => /sign.?up|continue|next/i.test(n.innerText||''));
        if (btn) btn.click();
    """)
    page.wait.eles_loaded('@name=code', timeout=20)
    ok("email submitted")

    # 4
    step(4, "Wait for OTP")
    t = time.time(); sp = 0; code = None
    while time.time() - t < 120:
        code = mail.peek_code()
        if code: break
        sys.stdout.write(f"\r    {CYN}{SP[sp%len(SP)]}{RST} waiting OTP {int(time.time()-t)}s")
        sys.stdout.flush(); sp += 1; time.sleep(0.3)
    clear_line()
    if not code: raise RuntimeError("OTP timeout 120s")
    ok(f"OTP: {code}")

    # 5
    step(5, "Submit OTP")
    inp = page.ele('@name=code')
    if inp:
        inp.clear()
        inp.input(code)
    time.sleep(0.5)
    page.run_js(r"""
        const btn = [...document.querySelectorAll('button')]
            .find(n => /confirm|verify|continue|next/i.test(n.innerText||''));
        if (btn) btn.click();
    """)
    page.wait.eles_loaded('@name=givenName', timeout=20)
    ok("verified")

    # 6
    step(6, "Fill name & password")
    local = addr.split('@')[0]
    parts = re.split(r'[._\-]', local)
    given  = parts[0].capitalize()
    family = (parts[1] if len(parts) > 1 else 'Xyz').capitalize()
    wait(f"{given} {family}")
    set_input(page, 'input[name=givenName]', given)
    set_input(page, 'input[name=familyName]', family)
    set_input(page, 'input[name=password]', PASSWORD)
    ok("form filled")

    # 7
    step(7, "Solve turnstile & submit")
    tok = solve_turnstile(page)
    ok(f"turnstile solved")
    # submit
    page.run_js(r"""
        const btn = [...document.querySelectorAll('button')]
            .find(n => /complete|sign.?up|create/i.test(n.innerText||''));
        if (btn) btn.click();
    """)
    ok("submitted")

    # 8
    step(8, "Redirect → grok.com")
    for _ in range(30):
        time.sleep(2)
        try:
            url = page.url
        except Exception:
            continue
        if 'grok.com' in url:
            ok(f"→ {url}")
            break
        try:
            txt = page.run_js("document.body.innerText") or ''
            for err in ['too weak','already','invalid','try again','failed']:
                if err.lower() in txt.lower():
                    no(f"page err: {txt[max(0,txt.lower().find(err)-20):txt.lower().find(err)+50]}")
        except Exception:
            pass
    else:
        raise RuntimeError(f"no redirect (last: {page.url})")

    # 9
    step(9, "Save credentials")
    cookies = page.cookies(all_domains=True, all_info=True) or []
    cookie_list = []
    for c in cookies:
        if isinstance(c, dict):
            cookie_list.append(c)
        else:
            cookie_list.append({'name': c.name, 'value': c.value,
                                'domain': getattr(c, 'domain', ''),
                                'path': getattr(c, 'path', '/')})
    data = {
        'email': addr, 'password': PASSWORD, 'code': code,
        'sso_cookies': cookie_list, 'final_url': page.url,
        'timestamp': int(time.time()),
    }
    with open(OUT, 'a') as f:
        f.write(json.dumps(data) + '\n')
    ok(f"saved → {OUT}")
    return data

# ── add_to_router ─────────────────────────────────────────────
def add_to_router(accounts):
    from patchright.sync_api import sync_playwright
    import shutil
    print(f"\n {CYN}─── [ 9ROUTER ADD ] ──{'─'*(W-21)}{RST}")
    r9 = Router9()
    if not r9.login():
        no("9router login failed"); return
    ok("9router login")
    existing = {c.get('email') for c in r9.list_providers()}
    ok(f"existing: {len(existing)}")

    added = skipped = failed = 0
    with sync_playwright() as p:
        for i, acc in enumerate(accounts):
            email = acc['email']
            print(f"\n  {DIM}[{i+1}/{len(accounts)}]{RST} {email}")
            if email in existing:
                wait("skip"); skipped += 1; continue
            try:
                # rate limit check
                d = r9.device_code()
                retry = 0
                while 'error' in d and retry < 5:
                    wait(f"rate limit, wait 30s... ({retry+1}/5)")
                    time.sleep(30)
                    d = r9.device_code()
                    retry += 1
                if 'error' in d:
                    no(f"device code error: {d.get('error')}"); failed += 1; continue
                wait(f"user_code: {d['user_code']}")

                profile = Path(tempfile.mkdtemp(prefix='router-'))
                ctx = p.chromium.launch_persistent_context(
                    user_data_dir=str(profile), headless=False,
                    args=['--no-sandbox','--disable-blink-features=AutomationControlled'],
                    viewport={'width':1280,'height':1024},
                    ignore_default_args=['--enable-automation'],
                )
                page = ctx.new_page()
                # inject SSO cookies
                page.goto('https://x.ai', wait_until='domcontentloaded', timeout=20000)
                for c in acc.get('sso_cookies', []):
                    if not isinstance(c, dict) or not c.get('domain'): continue
                    try:
                        ctx.add_cookies([{'name':c['name'],'value':c['value'],
                                          'domain':c['domain'],'path':c.get('path','/')}])
                    except Exception:
                        pass

                page.goto(d['verification_uri_complete'], wait_until='domcontentloaded', timeout=20000)
                page.wait_for_timeout(3000)

                # cek SSO expired
                if page.locator('input[type=email], input[type=password]').count() > 0:
                    no("SSO expired"); ctx.close(); shutil.rmtree(profile, ignore_errors=True)
                    failed += 1; continue

                # klik Continue
                try:
                    page.get_by_role('button', name='Continue').click(timeout=5000)
                    page.wait_for_timeout(2000)
                    ok("continue")
                except Exception:
                    pass

                # klik Allow All / Allow
                try:
                    page.get_by_role('button', name='Allow All').click(timeout=5000)
                    ok("allow all")
                except Exception:
                    try:
                        page.get_by_role('button', name='Allow').click(timeout=3000)
                        ok("allow")
                    except Exception:
                        no("no allow btn")
                page.wait_for_timeout(2000)
                ctx.close()
                shutil.rmtree(profile, ignore_errors=True)

                # poll
                for _ in range(30):
                    res = r9.poll(d['device_code'], d['codeVerifier'])
                    if res.get('success'):
                        ok("added ✓"); added += 1; break
                    elif not res.get('pending'):
                        no(f"poll err: {res.get('error')}"); failed += 1; break
                    time.sleep(3)
                else:
                    no("poll timeout"); failed += 1

                time.sleep(5)  # delay antar akun
            except Exception as e:
                no(f"err: {e}"); failed += 1

    print(f"\n  {GRN}added{RST}: {added}  {YEL}skipped{RST}: {skipped}  {RED}failed{RST}: {failed}")
    print(f"\n  {GRN}added{RST}: {added}  {YEL}skipped{RST}: {skipped}  {RED}failed{RST}: {failed}")

# ── Main ──────────────────────────────────────────────────────
def main():
    args = sys.argv[1:]

    if args and args[0] == '--router':
        accounts = []
        if OUT.exists():
            for l in OUT.read_text().splitlines():
                if l.strip() and '"email"' in l:
                    try: accounts.append(json.loads(l))
                    except: pass
        if len(args) > 1:
            accounts = accounts[-int(args[1]):]
        if not accounts:
            no("no accounts in sso.txt"); return
        wait(f"{len(accounts)} accounts")
        add_to_router(accounts); return

    count = int(args[0]) if args else 1
    t_start = time.time()
    header(0, count, 0, 0, t_start)

    print(f"\n  {CYN}unlock turnstile...{RST}")
    try:
        ext_path = unlock_turnstile()
    except Exception as e:
        no(f"turnstile unlock: {e}"); return
    ok(f"decrypted → {ext_path}")

    browser = make_browser(ext_path)
    results = []; ok_n = 0; fail_n = 0; log_lines = []

    try:
        for i in range(count):
            t_acc = time.time()
            try:
                res = run_one(browser, ext_path)
                results.append(res); ok_n += 1
                elapsed = f"{time.time()-t_acc:.1f}s"
                table_sep()
                print(f"  {DIM}{i+1:<3}{RST} {res['email'][:34]:<34} {GRN}SUCCESS{RST} {DIM}{elapsed}{RST}")
                table_sep()
                log_lines.append((f"[{i+1:03d}] {res['email']} → grok.com ({elapsed})", GRN, 'DONE'))
            except Exception as e:
                fail_n += 1
                elapsed = f"{time.time()-t_acc:.1f}s"
                table_sep()
                print(f"  {DIM}{i+1:<3}{RST} {'—failed—':<34} {RED}FAILED{RST} {DIM}{elapsed}{RST}")
                table_sep()
                log_lines.append((f"[{i+1:03d}] {e} ({elapsed})", RED, 'FAIL'))
                results.append({'error': str(e)})
            # clear cookies for next account
            try:
                browser.clear_cache(cookies=True)
            except Exception:
                pass
            print(f"  {DIM}[{ok_n}✓ {fail_n}×]  queue: {count-i-1}  elapsed: {time.time()-t_start:.0f}s{RST}")
    finally:
        browser.quit()
        shutil.rmtree(ext_path, ignore_errors=True)

    print(f"\n {CYN}┌── [ SYSTEM LOGS ] ──{'─'*(W-21)}{RST}")
    for msg, color, tag in log_lines:
        print(f" {CYN}│{RST} {color}{tag:<6}{RST} {msg}")
    print(f" {CYN}└{'─'*(W-2)}{RST}")
    footer(ok_n, count, t_start)

    success_accs = [r for r in results if 'email' in r]
    if success_accs and ROUTER9 and ROUTER9_PASS:
        print(f"\n  {YEL}→{RST} Auto-add {len(success_accs)} akun ke 9router...")
        add_to_router(success_accs)
    elif success_accs:
        print()
        try:
            ans = input(f"  {YEL}?{RST} Add {len(success_accs)} akun ke 9router? [y/N] ").strip().lower()
        except EOFError:
            ans = ''
        if ans == 'y':
            add_to_router(success_accs)

if __name__ == '__main__':
    main()
