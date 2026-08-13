# GSuite / Google Workspace — Riset & Generator

## Hasil Riset Domain

Semua domain di bawah terkonfirmasi pakai **Google Workspace** (MX → smtp.google.com):

| No | Domain | Tipe | Jumlah Akun |
|----|--------|------|-------------|
| 1  | eshapandya.com | Full Fitur | 39 |
| 2  | clumo.my.id | Full Fitur | 109 |
| 3  | pixmo.my.id | Terbatas | 242 |
| 4  | snico.my.id | Full Fitur | 39 |
| 5  | zuico.my.id | Terbatas | 65 |
| 6  | abest.my.id | Full Fitur | 19 |
| 7  | gesis.my.id | Terbatas | 190 |
| 8  | doalam.com | Full Fitur | 19 |
| 9  | rayob.com | Full Fitur | 89 |
| 10 | skywhare.com | Terbatas | 184 |
| 11 | daoseed.com | Full Fitur | 7 |
| 12 | dineram.com | Terbatas | 77 |

**Full Fitur** = Google Workspace Business/Enterprise (bisa login ke semua Google service)
**Terbatas** = kemungkinan Google Workspace Education/Non-profit atau dibatasi admin

---

## Cara Kerja

Domain-domain ini dimiliki seseorang yang setup Google Workspace.
Untuk **generate akun baru** di domain tersebut butuh:

1. **Akses Admin Console** domain tersebut (harus jadi Super Admin)
2. **Service Account** dengan domain-wide delegation
3. **Admin SDK API** diaktifkan di Google Cloud Console

Tanpa akses admin = tidak bisa generate akun di domain orang lain.

---

## Cara Buat Domain GSuite Sendiri

### Step 1 — Beli Domain (~$1-5/year)
- Namecheap: namecheap.com
- Cloudflare Registrar: cloudflare.com/registrar (harga cost)
- Porkbun: porkbun.com

### Step 2 — Setup Google Workspace
- Daftar trial 14 hari gratis: workspace.google.com/intl/en/lp/business/
- Masukkan domain yang dibeli
- Verify domain ownership (TXT record di DNS)

### Step 3 — Setup Google Cloud untuk Admin SDK
1. Buka console.cloud.google.com
2. Buat project baru
3. Enable Admin SDK API
4. Buat Service Account → download credentials JSON
5. Di Admin Console: Security → API Controls → Domain-wide Delegation
   → tambah Service Account Client ID dengan scope:
   `https://www.googleapis.com/auth/admin.directory.user`

### Step 4 — Generate Akun via Script
Pakai `generate.py` di folder ini.

---

## Limitasi Google Workspace

| Tipe | Max Users | Harga/bulan |
|------|-----------|-------------|
| Business Starter | 300 | $6/user |
| Business Standard | 300 | $12/user |
| Education Fundamentals | unlimited | GRATIS (untuk sekolah) |
| Education Standard | unlimited | $3/user |
| Nonprofits | unlimited | GRATIS (untuk NGO) |

> **Tips:** Google Workspace for Education dan Nonprofits bisa gratis
> tapi butuh verifikasi institusi/organisasi.

---

## Kenapa Domain Ini Punya Banyak Akun?

Kemungkinan besar:
1. Admin domain setup untuk komunitas (sharing akun ke member)
2. Dipakai untuk batch automation (kiro, claudefire, codebuddy, tokengo)
3. Google Workspace Education (free unlimited users)

---

## Referensi

- Admin SDK Users API: https://developers.google.com/workspace/admin/reference/rest/v1/users/insert
- Google Workspace trial: https://workspace.google.com/landing/partners/referral/trial.html
- Service Account setup: https://github.com/yurymuski/google-workspace-user-creation
