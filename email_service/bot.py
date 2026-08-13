import telebot
from telebot import types
import os
import time
import secrets
from pathlib import Path
from email_service.db import get_db, init_db
from email_service.qris import generate_qris

# Gunakan token dari config
TOKEN = "8844609892:AAE91Z6I-r0dgv7z1nhx55XJLtF5KhGi8tY"
bot = telebot.TeleBot(TOKEN)

# Inisialisasi DB jika belum ada
init_db()

# State management sederhana untuk alur user
USER_STATE = {} # user_id -> {'action': ..., 'data': ...}

def get_or_create_user(user_id, username):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        cursor.execute("INSERT INTO users (user_id, username, balance) VALUES (?, ?, ?)", (user_id, username or "User", 0))
        conn.commit()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = cursor.fetchone()
    conn.close()
    return user

def format_idr(val):
    return f"Rp {val:,.0f}".replace(",", ".")

@bot.message_handler(commands=['start', 'menu'])
def send_welcome(message):
    user_id = message.from_user.id
    username = message.from_user.username
    user = get_or_create_user(user_id, username)
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_order = types.KeyboardButton("🛒 Order Email")
    btn_deposit = types.KeyboardButton("💳 Top Up Saldo")
    btn_my_emails = types.KeyboardButton("📬 Email Saya")
    btn_dashboard = types.KeyboardButton("🖥️ Web Dashboard")
    markup.add(btn_order, btn_deposit, btn_my_emails, btn_dashboard)
    
    text = (
        f"👋 Halo, *{user['username']}*!\n\n"
        f"Selamat datang di *PIKEY Private Mail Bot*.\n"
        f"Layanan temporary email local hosting, aman dari blokir x.ai (Grok) & AWS (Kiro).\n\n"
        f"💵 Saldo Anda: *{format_idr(user['balance'])}*\n\n"
        f"Pilih menu di bawah untuk bertransaksi."
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=markup)

# ── ALUR DEPOSIT ──
@bot.message_handler(func=lambda msg: msg.text == "💳 Top Up Saldo")
def handle_deposit(message):
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton("Rp 5.000", callback_data="dep_5000")
    btn2 = types.InlineKeyboardButton("Rp 10.000", callback_data="dep_10000")
    btn3 = types.InlineKeyboardButton("Rp 50.000", callback_data="dep_50000")
    btn4 = types.InlineKeyboardButton("Rp 100.000", callback_data="dep_100000")
    markup.add(btn1, btn2, btn3, btn4)
    bot.send_message(message.chat.id, "Pilih nominal deposit Anda:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("dep_"))
def process_deposit_callback(call):
    amount = int(call.data.split("_")[1])
    user_id = call.from_user.id
    
    bot.answer_callback_query(call.id, f"Menyiapkan QRIS Rp {amount}...")
    
    # Generate static QRIS
    qr_bio = generate_qris(amount, merchant_name="PIKEY STORE")
    
    bot.send_photo(
        call.message.chat.id,
        qr_bio,
        caption=(
            f"🛒 *TOP UP SALDO*\n\n"
            f"Nominal: *{format_idr(amount)}*\n"
            f"Merchant: *PIKEY STORE*\n\n"
            f"Silakan scan QRIS di atas menggunakan GoPay, DANA, OVO, LinkAja, atau Mobile Banking.\n"
            f"Setelah bayar, klik tombol konfirmasi di bawah."
        ),
        parse_mode="Markdown",
        reply_markup=types.InlineKeyboardMarkup().add(
            types.InlineKeyboardButton("✅ Saya Sudah Bayar", callback_data=f"confirm_dep_{amount}")
        )
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("confirm_dep_"))
def confirm_payment(call):
    amount = int(call.data.split("_")[2])
    user_id = call.from_user.id
    
    # Update balance (Auto Approve untuk dummy QRIS)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()
    
    bot.edit_message_caption(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        caption=f"✅ *Deposit Sukses!*\n\nSaldo sebesar *{format_idr(amount)}* telah ditambahkan ke akun Anda.",
        parse_mode="Markdown"
    )

# ── ALUR ORDER EMAIL ──
@bot.message_handler(func=lambda msg: msg.text == "🛒 Order Email")
def handle_order(message):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM domains")
    domains = cursor.fetchall()
    conn.close()
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    for d in domains:
        tag = "⭐ Premium" if d['is_premium'] else "📦 Biasa"
        price_info = f"{format_idr(d['price_daily'])}/hari"
        markup.add(types.InlineKeyboardButton(f"{d['domain']} ({tag} — {price_info})", callback_data=f"sel_dom_{d['domain']}"))
        
    bot.send_message(message.chat.id, "Pilih domain email yang ingin Anda buat:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("sel_dom_"))
def select_duration(call):
    domain = call.data.split("_")[2]
    user_id = call.from_user.id
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM domains WHERE domain = ?", (domain,))
    d = cursor.fetchone()
    conn.close()
    
    USER_STATE[user_id] = {'domain': domain}
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton(f"1 Hari ({format_idr(d['price_daily'])})", callback_data="dur_1"),
        types.InlineKeyboardButton(f"7 Hari ({format_idr(d['price_weekly'])})", callback_data="dur_7"),
        types.InlineKeyboardButton(f"30 Hari ({format_idr(d['price_monthly'])})", callback_data="dur_30")
    )
    bot.edit_message_text(f"Pilih durasi aktif untuk domain *{domain}*:", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("dur_"))
def choose_password_mode(call):
    duration = int(call.data.split("_")[1])
    user_id = call.from_user.id
    
    if user_id not in USER_STATE:
        bot.send_message(call.message.chat.id, "Sesi kedaluwarsa. Silakan mulai ulang.")
        return
        
    USER_STATE[user_id]['duration'] = duration
    
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("🎲 Random Password", callback_data="pwd_random"),
        types.InlineKeyboardButton("✍️ Custom Password", callback_data="pwd_custom")
    )
    bot.edit_message_text("Pilih tipe password email:", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("pwd_"))
def process_password(call):
    mode = call.data.split("_")[1]
    user_id = call.from_user.id
    
    if user_id not in USER_STATE:
        bot.send_message(call.message.chat.id, "Sesi kedaluwarsa. Silakan mulai ulang.")
        return
        
    if mode == "random":
        USER_STATE[user_id]['password'] = secrets.token_urlsafe(10)
        ask_username(call.message, user_id)
    else:
        # Prompt custom password
        USER_STATE[user_id]['action'] = 'input_password'
        msg = bot.send_message(call.message.chat.id, "Masukkan password kustom Anda (min 8 karakter):")
        bot.register_next_step_handler(msg, save_custom_password)

def save_custom_password(message):
    user_id = message.from_user.id
    pwd = message.text.strip()
    
    if len(pwd) < 8:
        msg = bot.reply_to(message, "Password terlalu pendek. Masukkan password minimal 8 karakter:")
        bot.register_next_step_handler(msg, save_custom_password)
        return
        
    USER_STATE[user_id]['password'] = pwd
    ask_username(message, user_id)

def ask_username(message, user_id):
    USER_STATE[user_id]['action'] = 'input_username'
    msg = bot.send_message(message.chat.id, "Masukkan nama email yang ingin Anda buat (contoh: *budi* untuk budi@domain.com):", parse_mode="Markdown")
    bot.register_next_step_handler(msg, execute_order)

def execute_order(message):
    user_id = message.from_user.id
    username = message.text.strip().lower()
    
    # Validasi karakter username
    if not re.match("^[a-z0-9._-]+$", username):
        msg = bot.reply_to(message, "Format username salah. Gunakan hanya huruf, angka, titik (.), dash (-) dan underscore (_):")
        bot.register_next_step_handler(msg, execute_order)
        return
        
    state = USER_STATE.get(user_id)
    if not state:
        bot.send_message(message.chat.id, "Sesi kedaluwarsa. Silakan mulai ulang.")
        return
        
    domain = state['domain']
    duration = state['duration']
    password = state['password']
    email_address = f"{username}@{domain}"
    
    # Hitung harga
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM domains WHERE domain = ?", (domain,))
    d = cursor.fetchone()
    
    if duration == 1:
        price = d['price_daily']
        exp_time = int(time.time()) + 86400
    elif duration == 7:
        price = d['price_weekly']
        exp_time = int(time.time()) + 86400 * 7
    else:
        price = d['price_monthly']
        exp_time = int(time.time()) + 86400 * 30
        
    # Cek saldo
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    balance = cursor.fetchone()['balance']
    
    if balance < price:
        bot.send_message(message.chat.id, f"❌ Saldo Anda tidak cukup. Harga: {format_idr(price)}, Saldo Anda: {format_idr(balance)}")
        conn.close()
        return
        
    # Potong saldo dan simpan email
    try:
        cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (price, user_id))
        cursor.execute("""
            INSERT INTO active_emails (address, user_id, password, expires_at)
            VALUES (?, ?, ?, ?)
        """, (email_address, user_id, password, exp_time))
        conn.commit()
        
        # Sukses response
        text = (
            f"🎉 *EMAIL BERHASIL DICREATE!*\n\n"
            f"📧 Address: `{email_address}`\n"
            f"🔑 Password: `{password}`\n"
            f"⏰ Berlaku s/d: *{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(exp_time))}*\n\n"
            f"Anda bisa langsung login di dashboard web app untuk membaca inbox email ini."
        )
        bot.send_message(message.chat.id, text, parse_mode="Markdown")
    except sqlite3.IntegrityError:
        bot.send_message(message.chat.id, f"❌ Email `{email_address}` sudah dipakai orang lain. Coba username lain.")
    finally:
        conn.close()
        USER_STATE.pop(user_id, None)

# ── EMAIL SAYA ──
@bot.message_handler(func=lambda msg: msg.text == "📬 Email Saya")
def handle_my_emails(message):
    user_id = message.from_user.id
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM active_emails WHERE user_id = ? AND expires_at > ?", (user_id, int(time.time())))
    emails = cursor.fetchall()
    conn.close()
    
    if not emails:
        bot.send_message(message.chat.id, "Anda belum memiliki email aktif saat ini.")
        return
        
    text = "📬 *Daftar Email Aktif Anda:*\n\n"
    for e in emails:
        text += (
            f"📧 `{e['address']}`\n"
            f"🔑 Password: `{e['password']}`\n"
            f"⏰ Expired: *{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(e['expires_at']))}*\n"
            f"───────────────────\n"
        )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# ── WEB DASHBOARD ──
@bot.message_handler(func=lambda msg: msg.text == "🖥️ Web Dashboard")
def handle_dashboard_link(message):
    text = (
        f"🖥️ *WEB DASHBOARD EMAIL*\n\n"
        f"Akses web dashboard berikut untuk membaca & memantau pesan masuk dari email-email Anda secara real-time:\n\n"
        f"🔗 [http://localhost:3000](http://localhost:3000)\n\n"
        f"_Dashboard terupdate otomatis tiap ada email masuk._"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

def start_bot():
    print("[BOT] Telegram Bot started...")
    bot.infinity_polling()

if __name__ == "__main__":
    start_bot()
