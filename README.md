# pikey2

Auto signup + token harvesting + 9Router manager + Local Email Hosting & Telegram Bot.

## Struktur

```
pikey2/
├── platforms/
│   ├── .env                 # config Node.js platforms
│   ├── accounts.txt         # akun Google (kiro/claudefire/codebuddy/tokengo)
│   ├── grok/
│   │   ├── .env             # config grok
│   │   ├── signup.py        # Python - auto signup Grok
│   │   ├── sso.txt          # output akun Grok (auto-generated)
│   │   └── turnstilePatch/  # encrypted Turnstile bypass
│   ├── kiro/harvest.js      # harvest Kiro refresh token
│   ├── claudefire/harvest.js # harvest Cloudflare AI token
│   ├── codebuddy/harvest.js  # harvest Codebuddy OAuth token
│   ├── tokengo/harvest.js   # harvest TokenGo API key
│   └── shared/              # shared lib Node.js
├── email_service/           # local email hosting & bot telegram (SQLite DB)
│   ├── bot.py               # Telegram Bot (Topup QRIS, Order email, list email)
│   ├── smtp_server.py       # SMTP Server port 25 (menangkap email masuk)
│   ├── dashboard.py         # Web Dashboard port 3000 (UI baca email masuk)
│   ├── qris.py              # QRIS static EMVCo generator
│   ├── db.py                # Database SQLite helper
│   ├── mail.db              # Database file (auto-generated)
│   └── templates/
│       └── index.html       # Web UI dashboard
├── gsuite/
│   ├── generate.py          # generate akun Google Workspace via Admin SDK
│   ├── oauth_generate.py    # generate via OAuth interaktif
│   └── RISET.md             # riset domain GSuite
├── router/
│   ├── status.py            # cek status semua provider
│   ├── test_chat.py         # test chat completion
│   └── sync_vscode.py       # sync model ke VSCode
├── run.py                   # entry point utama
└── README.md
```

---

## Install

### Python (Grok, GSuite, Router, Email Service)
```cmd
python -m venv .venv
.venv\Scripts\pip install playwright patchright curl_cffi DrissionPage requests google-auth google-auth-httplib2 google-api-python-client pyTelegramBotAPI aiosmtpd fastapi uvicorn qrcode
.venv\Scripts\playwright install chromium
.venv\Scripts\patchright install chromium
```

### Node.js (Kiro / Claudefire / Codebuddy / TokenGo)
```cmd
cd platforms
npm install
```

---

## Cara Jalankan Local Email Service + Telegram Bot

Layanan ini sepenuhnya lokal (pure local), tidak menggunakan API luar (mail.tm dll). Semua data disimpan di SQLite DB `email_service/mail.db`.

Jalankan perintah ini:
```cmd
python run.py email
```
Ini akan otomatis menjalankan 3 process secara paralel:
1. **SMTP Server** (port 25 atau port 1025 jika permission error)
2. **Telegram Bot** (polling active)
3. **Web Dashboard** (http://localhost:3000)

### Fitur Bot Telegram
- **Top Up Saldo**: Mengirim gambar QRIS statis merchant "PIKEY STORE" dengan nominal yang dipilih. Klik "Saya Sudah Bayar" untuk otomatis top up saldo.
- **Order Email**: Pilih domain, pilih durasi aktif (1/7/30 hari), masukkan nama email custom/random, dan set password. Beda domain & durasi beda harga.
- **Email Saya**: Menampilkan email aktif yang dimiliki beserta password dan tanggal kadaluarsa.
- **Web Dashboard**: Menyediakan link untuk membaca inbox email secara real-time.

### Cara Baca Email Masuk
Buka browser Anda dan akses:
**`http://localhost:3000`**
Pilih email aktif Anda dari list sebelah kiri, dan baca semua email/OTP masuk secara real-time di panel sebelah kanan.

---

## Domain List & Harga Default (Biasa vs Premium)

| Domain | Jenis | Harga/Hari | Harga/Minggu | Harga/Bulan |
|--------|-------|------------|--------------|-------------|
| eshapandya.com | ⭐ Premium | Rp 5.000 | Rp 25.000 | Rp 80.000 |
| clumo.my.id | ⭐ Premium | Rp 4.000 | Rp 20.000 | Rp 70.000 |
| pixmo.my.id | 📦 Biasa | Rp 1.000 | Rp 5.000 | Rp 15.000 |
| snico.my.id | ⭐ Premium | Rp 4.000 | Rp 20.000 | Rp 70.000 |
| zuico.my.id | 📦 Biasa | Rp 1.000 | Rp 5.000 | Rp 15.000 |
| abest.my.id | ⭐ Premium | Rp 5.000 | Rp 25.000 | Rp 80.000 |
| gesis.my.id | 📦 Biasa | Rp 1.500 | Rp 7.000 | Rp 20.000 |
| doalam.com | ⭐ Premium | Rp 4.000 | Rp 20.000 | Rp 70.000 |
| rayob.com | ⭐ Premium | Rp 4.000 | Rp 20.000 | Rp 70.000 |
| skywhare.com | 📦 Biasa | Rp 1.000 | Rp 5.000 | Rp 15.000 |
| daoseed.com | ⭐ Premium | Rp 6.000 | Rp 30.000 | Rp 100.000 |
| dineram.com | 📦 Biasa | Rp 1.500 | Rp 7.000 | Rp 20.000 |

*Harga dan status domain disimpan di database `domains` table dan bisa dicustom manual lewat database editor.*

---

## Requirements

- **Python 3.11+**
- **Node.js 16+**
- **Google Chrome** stable (sudah terinstall)
- **OpenSSL** (Git for Windows / MinGW)

---

> Disclaimer: Untuk educational purposes only.
