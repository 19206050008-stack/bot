# GSuite Account Generator

Generate akun Google Workspace (GSuite) via Admin SDK API.

## Syarat

**Kamu harus jadi Super Admin** domain target.
Tidak bisa dipakai untuk domain orang lain.

## Setup

### 1. Install dependencies
```cmd
cd gsuite
pip install -r requirements.txt
```

### 2. Buat Service Account di Google Cloud
1. Buka https://console.cloud.google.com
2. Buat project baru
3. Enable **Admin SDK API**: https://console.developers.google.com/apis/api/admin.googleapis.com/
4. IAM & Admin → Service Accounts → Create Service Account
5. Download credentials JSON → simpan sebagai `gsuite/service_account_credentials.json`
6. Di Admin Console (admin.google.com): Security → API Controls → Domain-wide Delegation
   → Add Client ID dari service account dengan scope:
   `https://www.googleapis.com/auth/admin.directory.user`

### 3. Config
```cmd
copy .env.example .env
```
Edit `.env`:
```ini
DOMAIN=yourdomain.com
COUNT=10
ADMIN_EMAIL=admin@yourdomain.com
PASSWORD=        # kosong = random per akun
```

### 4. Jalankan
```cmd
python run.py gsuite 10
# atau langsung:
DOMAIN=yourdomain.com COUNT=10 python gsuite/generate.py
```

## Output

`gsuite/accounts.txt` — format siap pakai di `platforms/accounts.txt`:
```
user@yourdomain.com|password123
user2@yourdomain.com|password456
```

Setelah generate, copy ke platforms:
```cmd
copy gsuite\accounts.txt platforms\accounts.txt
```

## Domain yang Terkonfirmasi Pakai GSuite

| Domain | Tipe | Jumlah Akun |
|--------|------|-------------|
| eshapandya.com | Full | 39 |
| clumo.my.id | Full | 109 |
| pixmo.my.id | Terbatas | 242 |
| snico.my.id | Full | 39 |
| zuico.my.id | Terbatas | 65 |
| abest.my.id | Full | 19 |
| gesis.my.id | Terbatas | 190 |
| doalam.com | Full | 19 |
| rayob.com | Full | 89 |
| skywhare.com | Terbatas | 184 |
| daoseed.com | Full | 7 |
| dineram.com | Terbatas | 77 |

> Domain-domain ini milik komunitas/orang lain.
> Untuk generate akun di sana butuh akses admin domain tersebut.
> Minta ke admin domain atau buat domain sendiri.

## Cara Dapat Domain GSuite Murah

1. **Beli domain** ~$1-5/year di Namecheap/Porkbun/Cloudflare
2. **Google Workspace trial** 14 hari gratis di workspace.google.com
3. **Education/Nonprofit** gratis unlimited users (butuh verifikasi)

---

> Disclaimer: Untuk educational purposes only.
