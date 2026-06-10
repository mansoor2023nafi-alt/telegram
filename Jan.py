import telebot
import sqlite3
import re
import time
import traceback
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# ========== Config ==========
TOKEN = "8827625244:AAGs4zuDTVCuif45ml7kK8H25Fgy0lR44Yg"
OWNER_ID = 7232063992  # Replace with your Telegram user ID
TRX_WALLET = "TYvqmQxcSCzG1mZf1VPFYyDA5LaYEeysjG"

DEFAULT_FORCE_CHANNEL_1 = "@UploaderiFars"
DEFAULT_FORCE_CHANNEL_2 = "@FarsOrders"
DEFAULT_ORDER_CHANNEL = "@FarsOrders"
DEFAULT_PAYMENT_CHANNEL = "@Bnnnaj"
DEFAULT_REPORT_CHANNEL = "@hjgfyuugc"

bot = telebot.TeleBot(TOKEN)

# ========== Database ==========
DB_NAME = "bot.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY,
                  username TEXT,
                  balance REAL DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS settings
                 (key TEXT PRIMARY KEY,
                  value TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS orders
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  member_type TEXT,
                  link TEXT,
                  quantity INTEGER,
                  cost REAL,
                  fee REAL DEFAULT 0,
                  speed TEXT DEFAULT 'medium',
                  status TEXT DEFAULT 'pending',
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS payments
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  amount REAL,
                  txid TEXT,
                  status TEXT DEFAULT 'pending',
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS reports
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  order_id INTEGER,
                  problem TEXT,
                  status TEXT DEFAULT 'pending',
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('ethical_price', '500')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('unethical_price', '300')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('fee', '100')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('orders_enabled', '1')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('min_charge', '10')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('force_channel_1', ?)", (DEFAULT_FORCE_CHANNEL_1,))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('force_channel_2', ?)", (DEFAULT_FORCE_CHANNEL_2,))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('order_channel', ?)", (DEFAULT_ORDER_CHANNEL,))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('payment_channel', ?)", (DEFAULT_PAYMENT_CHANNEL,))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('report_channel', ?)", (DEFAULT_REPORT_CHANNEL,))
    conn.commit()
    conn.close()

def get_setting(key):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def set_setting(key, value):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

def get_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT user_id, username, balance FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row

def register_user(user_id, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, username, balance) VALUES (?, ?, 0)", (user_id, username))
    conn.commit()
    conn.close()

def update_balance(user_id, delta):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (delta, user_id))
    conn.commit()
    conn.close()
    if delta > 0:
        try:
            bot.send_message(user_id, f"✅ {delta} TRX به حساب شما افزوده شد.")
        except:
            pass

def set_balance(user_id, new_balance):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, user_id))
    conn.commit()
    conn.close()

def get_total_users():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    count = c.fetchone()[0]
    conn.close()
    return count

def add_order(user_id, member_type, link, quantity, cost, fee, speed):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""INSERT INTO orders (user_id, member_type, link, quantity, cost, fee, speed, status) 
                 VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')""",
              (user_id, member_type, link, quantity, cost, fee, speed))
    order_id = c.lastrowid
    conn.commit()
    conn.close()
    return order_id

def get_user_orders(user_id, limit=10):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""SELECT id, member_type, link, quantity, cost, status, created_at 
                 FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT ?""", (user_id, limit))
    orders = c.fetchall()
    conn.close()
    return orders

def get_order_by_id(order_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, user_id, member_type, link, quantity, cost, fee, speed, status FROM orders WHERE id = ?", (order_id,))
    order = c.fetchone()
    conn.close()
    return order

def update_order_status(order_id, status):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    conn.commit()
    conn.close()

def get_all_orders(limit=50):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""SELECT id, user_id, member_type, link, quantity, cost, status, created_at 
                 FROM orders ORDER BY created_at DESC LIMIT ?""", (limit,))
    orders = c.fetchall()
    conn.close()
    return orders

def get_orders_by_status(status):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""SELECT id, user_id, member_type, link, quantity, cost, status, created_at 
                 FROM orders WHERE status = ? ORDER BY created_at DESC""", (status,))
    orders = c.fetchall()
    conn.close()
    return orders

def add_payment_request(user_id, amount, txid):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO payments (user_id, amount, txid, status) VALUES (?, ?, ?, 'pending')",
              (user_id, amount, txid))
    payment_id = c.lastrowid
    conn.commit()
    conn.close()
    return payment_id

def get_pending_payments():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, user_id, amount, txid, created_at FROM payments WHERE status = 'pending' ORDER BY created_at ASC")
    payments = c.fetchall()
    conn.close()
    return payments

def get_payment_by_id(payment_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, user_id, amount, txid, status FROM payments WHERE id = ?", (payment_id,))
    row = c.fetchone()
    conn.close()
    return row

def update_payment_status(payment_id, status):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE payments SET status = ? WHERE id = ?", (status, payment_id))
    conn.commit()
    conn.close()

def add_report(user_id, order_id, problem):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO reports (user_id, order_id, problem, status) VALUES (?, ?, ?, 'pending')", 
              (user_id, order_id, problem))
    report_id = c.lastrowid
    conn.commit()
    conn.close()
    return report_id

def get_report_by_id(report_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, user_id, order_id, problem, status FROM reports WHERE id = ?", (report_id,))
    report = c.fetchone()
    conn.close()
    return report

def get_all_reports():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, user_id, order_id, problem, status, created_at FROM reports WHERE status = 'pending' ORDER BY created_at ASC")
    reports = c.fetchall()
    conn.close()
    return reports

def update_report_status(report_id, status):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE reports SET status = ? WHERE id = ?", (status, report_id))
    conn.commit()
    conn.close()

# ========== Helper Functions ==========
def is_user_joined(user_id):
    fc1 = get_setting("force_channel_1")
    fc2 = get_setting("force_channel_2")
    if not fc1 or not fc2:
        return True
    try:
        status1 = bot.get_chat_member(fc1, user_id).status
        status2 = bot.get_chat_member(fc2, user_id).status
        return status1 in ['member', 'administrator', 'creator'] and status2 in ['member', 'administrator', 'creator']
    except:
        return False

def send_force_join_message(message):
    fc1 = get_setting("force_channel_1")
    fc2 = get_setting("force_channel_2")
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton(f"عضویت در {fc1}", url=f"https://t.me/{fc1[1:]}"))
    keyboard.add(InlineKeyboardButton(f"عضویت در {fc2}", url=f"https://t.me/{fc2[1:]}"))
    keyboard.add(InlineKeyboardButton("✅ بررسی عضویت", callback_data="check_join"))
    bot.send_message(message.chat.id, 
                     f"⚠️ برای استفاده از ربات باید در کانال‌های زیر عضو شوید:\n🔹 {fc1}\n🔹 {fc2}",
                     reply_markup=keyboard)

def format_number(num):
    return f"{num:,.0f}".replace(",", "")

def format_balance(num):
    return f"{num:.2f}"

# ========== State Management ==========
user_states = {}

def set_state(user_id, state, data=None):
    user_states[user_id] = {'state': state, 'data': data or {}}

def get_state(user_id):
    return user_states.get(user_id, {'state': None, 'data': {}})

def clear_state(user_id):
    user_states.pop(user_id, None)

# ========== Keyboards ==========
def main_keyboard(is_admin=False):
    markup = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    row1 = [KeyboardButton("💰 حساب کاربری"), KeyboardButton("📋 تعرفه خدمات")]
    row2 = [KeyboardButton("🛒 ثبت سفارش"), KeyboardButton("📦 سفارشات من")]
    row3 = [KeyboardButton("💳 شارژ حساب"), KeyboardButton("🆘 پیگیری سفارش")]
    btns = row1 + row2 + row3
    if is_admin:
        btns.append(KeyboardButton("🔧 مدیریت"))
    markup.add(*btns)
    return markup

def admin_keyboard():
    markup = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btns = [
        "📊 آمار", "➕ افزودن موجودی", "➖ کسر موجودی",
        "✏️ تعرفه اخلاقی", "✏️ تعرفه غیراخلاقی", "✏️ کارمزد",
        "✏️ حداقل شارژ", "⏳ سفارشات در انتظار", "💰 درخواست‌های شارژ",
        "📋 پاسخ به پیگیری", "📋 مدیریت سفارشات", "⚙️ تنظیم کانال‌ها",
        "🔓 فعال‌سازی سفارشات", "🔒 غیرفعال‌سازی سفارشات", "🔙 بازگشت"
    ]
    markup.add(*[KeyboardButton(b) for b in btns])
    return markup

def member_type_keyboard():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("ممبر آپلودری اخلاقی", callback_data="member_ethical"),
               InlineKeyboardButton("ممبر آپلودری غیر اخلاقی", callback_data="member_unethical"))
    return markup

def speed_keyboard():
    markup = InlineKeyboardMarkup(row_width=2)
    speeds = [
        ("خیلی کُند", "very_slow"),
        ("کُند", "slow"),
        ("متوسط", "medium"),
        ("سریع", "fast")
    ]
    for label, value in speeds:
        markup.add(InlineKeyboardButton(label, callback_data=f"speed_{value}"))
    return markup

def order_management_keyboard(order_id):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("✅ تایید سفارش", callback_data=f"confirm_{order_id}"),
               InlineKeyboardButton("❌ لغو سفارش", callback_data=f"cancel_{order_id}"))
    return markup

def pending_order_actions_keyboard(order_id):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("✅ اتمام سفارش", callback_data=f"complete_{order_id}"),
               InlineKeyboardButton("❌ لغو سفارش", callback_data=f"cancel_{order_id}"),
               InlineKeyboardButton("⚠️ ناقص", callback_data=f"incomplete_{order_id}"))
    return markup

def order_management_full_keyboard(order_id):
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(InlineKeyboardButton("✅ تکمیل شده", callback_data=f"complete_{order_id}"),
               InlineKeyboardButton("❌ لغو شده", callback_data=f"cancel_{order_id}"),
               InlineKeyboardButton("⚠️ ناقص", callback_data=f"incomplete_{order_id}"))
    return markup

def payment_approve_keyboard(payment_id):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("✅ تایید واریز", callback_data=f"approve_pay_{payment_id}"),
               InlineKeyboardButton("❌ رد واریز", callback_data=f"reject_pay_{payment_id}"))
    return markup

def tariffs_keyboard():
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton("👥 ممبر آپلودری اخلاقی", callback_data="tariff_ethical"),
               InlineKeyboardButton("👥 ممبر آپلودری غیر اخلاقی", callback_data="tariff_unethical"))
    return markup

def report_actions_keyboard(report_id):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("✏️ پاسخ به این گزارش", callback_data=f"reply_report_{report_id}"))
    return markup

# ========== Decorator ==========
def check_joined(func):
    def wrapper(message):
        if message.from_user.id == OWNER_ID:
            return func(message)
        if not is_user_joined(message.from_user.id):
            send_force_join_message(message)
            return
        return func(message)
    return wrapper

# ========== User Handlers ==========
@bot.message_handler(commands=['start'])
def cmd_start(message):
    user_id = message.from_user.id
    username = message.from_user.username or ""
    register_user(user_id, username)
    clear_state(user_id)
    is_admin = (user_id == OWNER_ID)
    if not is_admin and not is_user_joined(user_id):
        send_force_join_message(message)
        return
    welcome = (
        "✨ **به ربات ثبت سفارش ممبر آپلودری فارس خوش آمدید** ✨\n\n"
        "از دکمه‌های زیر استفاده کنید.\n\n"
        "📢 **چنل اطلاع رسانی** : @UploaderiFars\n"
        "👨🏻‍💻 **پشتیبانی** : T.me/Jnayeat"
    )
    bot.send_message(user_id, welcome, parse_mode="Markdown", reply_markup=main_keyboard(is_admin))

@bot.callback_query_handler(func=lambda call: call.data == "check_join")
def check_join_callback(call):
    user_id = call.from_user.id
    if is_user_joined(user_id):
        bot.edit_message_text("✅ عضویت شما تأیید شد! اکنون می‌توانید از ربات استفاده کنید.", 
                              call.message.chat.id, call.message.message_id)
        bot.send_message(user_id, "🏠 **منوی اصلی**", parse_mode="Markdown", reply_markup=main_keyboard(is_admin=(user_id==OWNER_ID)))
    else:
        bot.answer_callback_query(call.id, "❌ هنوز عضو نشده‌اید! لطفاً عضو شوید و دوباره بررسی کنید.", show_alert=True)

@bot.message_handler(func=lambda m: m.text == "💰 حساب کاربری")
@check_joined
def show_balance(message):
    user = get_user(message.chat.id)
    if user:
        text = f"👤 **آیدی عددی:** `{user[0]}`\n💰 **موجودی:** `{format_balance(user[2])}` TRX"
        bot.send_message(message.chat.id, text, parse_mode="Markdown")
    else:
        bot.send_message(message.chat.id, "❌ کاربر یافت نشد. لطفاً /start بزنید.")

@bot.message_handler(func=lambda m: m.text == "📋 تعرفه خدمات")
@check_joined
def show_tariffs(message):
    text = "📊 **نوع ممبر را انتخاب کنید:** 👇"
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=tariffs_keyboard())

@bot.callback_query_handler(func=lambda call: call.data in ["tariff_ethical", "tariff_unethical"])
def show_tariff_detail(call):
    if call.data == "tariff_ethical":
        price = float(get_setting("ethical_price"))
        fee = float(get_setting("fee"))
        total_per_1000 = price + fee
        text = (f"👥 **ممبر آپلودری اخلاقی**\n"
                f"💰 هزینه هر ۱۰۰۰ ممبر: `{format_number(price)}` TRX\n"
                f"💳 کارمزد هر ۱۰۰۰ ممبر: `{format_number(fee)}` TRX\n"
                f"📊 مجموع هر ۱۰۰۰ ممبر: `{format_number(total_per_1000)}` TRX")
    else:
        price = float(get_setting("unethical_price"))
        fee = float(get_setting("fee"))
        total_per_1000 = price + fee
        text = (f"👥 **ممبر آپلودری غیر اخلاقی**\n"
                f"💰 هزینه هر ۱۰۰۰ ممبر: `{format_number(price)}` TRX\n"
                f"💳 کارمزد هر ۱۰۰۰ ممبر: `{format_number(fee)}` TRX\n"
                f"📊 مجموع هر ۱۰۰۰ ممبر: `{format_number(total_per_1000)}` TRX")
    bot.answer_callback_query(call.id)
    bot.send_message(call.from_user.id, text, parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "📦 سفارشات من")
@check_joined
def show_my_orders(message):
    orders = get_user_orders(message.chat.id, limit=10)
    if not orders:
        bot.send_message(message.chat.id, "📭 **شما هیچ سفارشی ندارید.**")
        return
    text_lines = []
    for o in orders:
        o_id, m_type, link, qty, cost, status, created = o
        type_name = "اخلاقی" if m_type == "ethical" else "غیراخلاقی"
        status_emoji = {"pending":"⏳", "confirmed":"✅", "completed":"✔️", "cancelled":"❌", "incomplete":"⚠️"}.get(status, "❓")
        status_text = {"pending":"در انتظار تایید", "confirmed":"در حال انجام",
                       "completed":"انجام شده", "cancelled":"لغو شده", "incomplete":"ناقص"}.get(status, status)
        text_lines.append(
            f"🆔 **#{o_id}**\n"
            f"📋 {type_name}\n"
            f"🔗 {link}\n"
            f"👥 `{format_number(qty)}`\n"
            f"💰 `{format_balance(cost)}` TRX\n"
            f"{status_emoji} {status_text}\n"
            f"📅 {created[:19]}\n"
            f"{'─'*20}"
        )
    final_text = "\n".join(text_lines)
    bot.send_message(message.chat.id, final_text, parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "💳 شارژ حساب")
@check_joined
def charge_balance(message):
    min_charge = float(get_setting("min_charge"))
    set_state(message.chat.id, "AWAITING_CHARGE_AMOUNT", {})
    bot.send_message(message.chat.id, f"💰 **مبلغ شارژ (حداقل `{format_number(min_charge)}` TRX) را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "AWAITING_CHARGE_AMOUNT")
@check_joined
def process_charge_amount(message):
    try:
        amount = float(message.text.strip())
        min_charge = float(get_setting("min_charge"))
        if amount < min_charge:
            bot.send_message(message.chat.id, f"❌ مبلغ کمتر از حداقل شارژ (`{format_number(min_charge)}` TRX) است. دوباره وارد کنید:")
            return
        if amount <= 0:
            raise ValueError
    except ValueError:
        bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر وارد کنید.")
        return
    state = get_state(message.chat.id)
    state['data']['amount'] = amount
    set_state(message.chat.id, "AWAITING_CHARGE_TXID", state['data'])
    wallet = TRX_WALLET
    bot.send_message(message.chat.id, f"🏦 **آدرس ولت TRX:**\n`{wallet}`\n\n🔗 **لطفاً هش (TXID) تراکنش خود را ارسال کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "AWAITING_CHARGE_TXID")
@check_joined
def process_txid(message):
    txid = message.text.strip()
    if len(txid) < 10 or not re.match(r'^[a-fA-F0-9]{10,}$', txid):
        bot.send_message(message.chat.id, "❌ **هش نامعتبر!** لطفاً فقط TXID صحیح را ارسال کنید.")
        return
    state = get_state(message.chat.id)
    amount = state['data'].get('amount')
    if not amount:
        clear_state(message.chat.id)
        bot.send_message(message.chat.id, "❌ خطا. لطفاً دوباره از /start استفاده کنید.")
        return
    user_id = message.chat.id
    payment_id = add_payment_request(user_id, amount, txid)
    user = get_user(user_id)
    username = user[1] or "بدون یوزرنیم"
    payment_channel = get_setting("payment_channel")
    if payment_channel:
        payment_text = (f"💰 **درخواست شارژ جدید #{payment_id}**\n"
                        f"👤 User ID: `{user_id}`\n"
                        f"👤 Username: @{username}\n"
                        f"💰 مبلغ: `{format_balance(amount)}` TRX\n"
                        f"🔗 TXID: `{txid}`")
        try:
            bot.send_message(payment_channel, payment_text, parse_mode="Markdown", reply_markup=payment_approve_keyboard(payment_id))
        except:
            pass
    clear_state(message.chat.id)
    bot.send_message(message.chat.id, "✅ درخواست شارژ شما ثبت شد. پس از تأیید مدیر، موجودی شما افزایش می‌یابد.")

@bot.message_handler(func=lambda m: m.text == "🆘 پیگیری سفارش")
@check_joined
def order_tracking(message):
    set_state(message.chat.id, "AWAITING_ORDER_ID", {})
    bot.send_message(message.chat.id, "🆔 **لطفاً کد سفارش خود را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "AWAITING_ORDER_ID")
@check_joined
def get_order_id_for_tracking(message):
    try:
        order_id = int(message.text.strip())
    except:
        bot.send_message(message.chat.id, "❌ کد سفارش نامعتبر. لطفاً یک عدد صحیح وارد کنید.")
        return
    order = get_order_by_id(order_id)
    if not order or order[1] != message.chat.id:
        bot.send_message(message.chat.id, "❌ سفارشی با این کد برای شما یافت نشد.")
        clear_state(message.chat.id)
        return
    state = get_state(message.chat.id)
    state['data']['order_id'] = order_id
    set_state(message.chat.id, "AWAITING_PROBLEM", state['data'])
    bot.send_message(message.chat.id, "📝 **مشکل خود را شرح دهید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "AWAITING_PROBLEM")
@check_joined
def get_problem(message):
    problem = message.text.strip()
    if len(problem) < 5:
        bot.send_message(message.chat.id, "❌ لطفاً مشکل را با جزییات بیشتری بنویسید.")
        return
    state = get_state(message.chat.id)
    order_id = state['data'].get('order_id')
    user_id = message.chat.id
    report_id = add_report(user_id, order_id, problem)
    user = get_user(user_id)
    username = user[1] or "بدون یوزرنیم"
    report_channel = get_setting("report_channel")
    if report_channel:
        order = get_order_by_id(order_id)
        report_text = (f"📢 **گزارش جدید #{report_id}**\n"
                       f"👤 کاربر: `{user_id}` (@{username})\n"
                       f"🆔 سفارش: #{order_id}\n"
                       f"📝 مشکل: {problem}\n"
                       f"📅 تاریخ: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        try:
            bot.send_message(report_channel, report_text, parse_mode="Markdown", reply_markup=report_actions_keyboard(report_id))
        except:
            pass
    clear_state(message.chat.id)
    bot.send_message(message.chat.id, "✅ گزارش شما به مدیریت ارسال شد. به زودی بررسی می‌شود.")

# ========== Order Registration ==========
@bot.message_handler(func=lambda m: m.text == "🛒 ثبت سفارش")
@check_joined
def start_order(message):
    if get_setting("orders_enabled") != "1":
        bot.send_message(message.chat.id, "⚠️ ثبت سفارش در حال حاضر غیرفعال است.")
        return
    set_state(message.chat.id, "AWAITING_MEMBER_TYPE", {})
    bot.send_message(message.chat.id, "📋 **نوع ممبر را انتخاب کنید:**", parse_mode="Markdown", reply_markup=member_type_keyboard())

@bot.callback_query_handler(func=lambda call: call.data.startswith("member_"))
def member_type_callback(call):
    user_id = call.from_user.id
    state = get_state(user_id)
    if state['state'] != "AWAITING_MEMBER_TYPE":
        bot.answer_callback_query(call.id, "⚠️ ابتدا ثبت سفارش جدید را شروع کنید.")
        return
    m_type = "ethical" if call.data == "member_ethical" else "unethical"
    display = "ممبر آپلودری اخلاقی" if m_type == "ethical" else "ممبر آپلودری غیر اخلاقی"
    state['data']['member_type'] = m_type
    state['data']['display_type'] = display
    set_state(user_id, "AWAITING_ORDER_LINK", state['data'])
    bot.edit_message_text("🔗 **لینک کانال یا گروه را ارسال کنید:**", user_id, call.message.message_id, parse_mode="Markdown")
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "AWAITING_ORDER_LINK")
@check_joined
def get_link(message):
    link = message.text.strip()
    if not (link.startswith("https://t.me/") or link.startswith("http://t.me/")):
        bot.send_message(message.chat.id, "❌ لینک نامعتبر است. لطفاً لینک معتبر تلگرامی ارسال کنید.")
        return
    state = get_state(message.chat.id)
    state['data']['link'] = link
    set_state(message.chat.id, "AWAITING_ORDER_SPEED", state['data'])
    bot.send_message(message.chat.id, "⚡️ **سرعت سفارش را انتخاب کنید:**", parse_mode="Markdown", reply_markup=speed_keyboard())

@bot.callback_query_handler(func=lambda call: call.data.startswith("speed_"))
def speed_callback(call):
    user_id = call.from_user.id
    state = get_state(user_id)
    if state['state'] != "AWAITING_ORDER_SPEED":
        bot.answer_callback_query(call.id, "⚠️ ابتدا ثبت سفارش جدید را شروع کنید.")
        return
    speed_map = {
        "speed_very_slow": "خیلی کُند",
        "speed_slow": "کُند",
        "speed_medium": "متوسط",
        "speed_fast": "سریع"
    }
    speed_value = call.data
    speed_text = speed_map.get(speed_value, "متوسط")
    state['data']['speed'] = speed_value.replace("speed_", "")
    state['data']['speed_text'] = speed_text
    set_state(user_id, "AWAITING_ORDER_QUANTITY", state['data'])
    bot.edit_message_text(
        "👥 **مقدار سفارش خود را به عدد و انگلیسی ارسال کنید.**\n"
        "- حداقل تعداد برای ثبت سفارش **1000** و حداکثر تعداد **100000** میباشد.\n\n"
        "لطفاً تعداد را وارد کنید:",
        user_id, call.message.message_id, parse_mode="Markdown"
    )
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "AWAITING_ORDER_QUANTITY")
@check_joined
def process_order(message):
    try:
        qty = int(message.text.strip())
        if qty <= 0:
            raise ValueError
        if qty < 1000:
            bot.send_message(message.chat.id, "❌ حداقل تعداد سفارش **1000** می‌باشد. لطفاً دوباره وارد کنید:")
            return
        if qty > 100000:
            bot.send_message(message.chat.id, "❌ حداکثر تعداد سفارش **100000** می‌باشد. لطفاً دوباره وارد کنید:")
            return
    except ValueError:
        bot.send_message(message.chat.id, "❌ لطفاً یک عدد صحیح معتبر وارد کنید.")
        return
    
    state = get_state(message.chat.id)
    m_type = state['data'].get('member_type')
    link = state['data'].get('link')
    speed = state['data'].get('speed', 'medium')
    speed_text = state['data'].get('speed_text', 'متوسط')
    display_type = state['data'].get('display_type', '')
    if not m_type or not link:
        clear_state(message.chat.id)
        bot.send_message(message.chat.id, "❌ خطا در ثبت سفارش. لطفاً دوباره از /start استفاده کنید.")
        return
    
    try:
        if m_type == "ethical":
            price_per_1000 = float(get_setting("ethical_price"))
        else:
            price_per_1000 = float(get_setting("unethical_price"))
        fee_per_1000 = float(get_setting("fee"))
        total_per_1000 = price_per_1000 + fee_per_1000
        cost = total_per_1000 * (qty / 1000.0)
        fee = fee_per_1000 * (qty / 1000.0)
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ خطا در محاسبه هزینه: {e}")
        clear_state(message.chat.id)
        return
    
    user = get_user(message.chat.id)
    if not user:
        clear_state(message.chat.id)
        bot.send_message(message.chat.id, "❌ کاربر یافت نشد. لطفاً /start کنید.")
        return
    
    balance = user[2]
    if balance < cost:
        clear_state(message.chat.id)
        bot.send_message(message.chat.id, 
                         f"❌ **موجودی کافی نیست.**\n💰 موجودی شما: `{format_balance(balance)}` TRX\n🛒 هزینه سفارش: `{format_balance(cost)}` TRX\n💳 از دکمه شارژ حساب استفاده کنید.",
                         parse_mode="Markdown")
        return
    
    new_balance = balance - cost
    set_balance(message.chat.id, new_balance)
    order_id = add_order(message.chat.id, m_type, link, qty, cost, fee, speed)
    
    username = user[1] or "بدون یوزرنیم"
    report_channel = get_setting("report_channel")
    if report_channel:
        admin_text = (f"📦 **سفارش جدید #{order_id}** (نیاز به تایید)\n"
                      f"👤 User ID: `{message.chat.id}`\n"
                      f"👤 Username: @{username}\n"
                      f"📋 نوع: {display_type}\n"
                      f"⚡️ سرعت: {speed_text}\n"
                      f"🔗 لینک: {link}\n"
                      f"👥 تعداد: `{format_number(qty)}`\n"
                      f"💰 هزینه کل: `{format_balance(cost)}` TRX\n"
                      f"💳 کارمزد: `{format_balance(fee)}` TRX")
        try:
            bot.send_message(report_channel, admin_text, parse_mode="Markdown", reply_markup=order_management_keyboard(order_id))
        except Exception as e:
            print(f"Failed to send to report channel: {e}")
    
    clear_state(message.chat.id)
    bot.send_message(message.chat.id, 
                     f"✅ **سفارش #{order_id} با موفقیت ثبت شد!**\n💰 موجودی جدید: `{format_balance(new_balance)}` TRX\n⏳ منتظر تایید مدیریت باشید.",
                     parse_mode="Markdown")

# ========== Admin Callbacks for Orders ==========
@bot.callback_query_handler(func=lambda call: call.data.startswith("confirm_"))
def confirm_order_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    order_id = int(call.data.split("_")[1])
    order = get_order_by_id(order_id)
    if not order:
        bot.answer_callback_query(call.id, "❌ سفارش یافت نشد.")
        return
    if order[8] != 'pending':
        bot.answer_callback_query(call.id, f"❌ وضعیت سفارش '{order[8]}' قابل تایید نیست.")
        return
    
    update_order_status(order_id, "confirmed")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    bot.send_message(call.message.chat.id, f"✅ سفارش #{order_id} تایید شد.")
    try:
        bot.send_message(order[1], f"✅ سفارش #{order_id} شما تایید شد و در حال انجام است.")
    except:
        pass
    
    order_channel = get_setting("order_channel")
    if order_channel:
        user = get_user(order[1])
        username = user[1] if user else "بدون یوزرنیم"
        member_type = "ممبر آپلودری اخلاقی" if order[2] == "ethical" else "ممبر آپلودری غیر اخلاقی"
        ad_number = order_id
        channel_link = order[3]
        quantity = order[4]
        total_cost = order[5]
        speed_text = {"very_slow": "خیلی کُند", "slow": "کُند", "medium": "متوسط", "fast": "سریع"}.get(order[7], "متوسط")
        post_text = (f"📢 **تبلیغ : Ad {ad_number}**\n"
                     f"⚡️ سرعت: {speed_text}\n"
                     f"💰 قیمت : `{format_balance(total_cost)}` TRX\n"
                     f"👥 مقدار : `{format_number(quantity)}`\n"
                     f"🔗 آیدی : {channel_link}\n"
                     f"@UploaderiFarsBot | @UploaderiFars")
        try:
            bot.send_message(order_channel, post_text, parse_mode="Markdown")
        except:
            pass
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_"))
def cancel_order_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    order_id = int(call.data.split("_")[1])
    order = get_order_by_id(order_id)
    if not order:
        bot.answer_callback_query(call.id, "❌ سفارش یافت نشد.")
        return
    if order[8] == 'completed':
        bot.answer_callback_query(call.id, "❌ سفارش قبلاً انجام شده و قابل لغو نیست.")
        return
    if order[8] == 'cancelled':
        bot.answer_callback_query(call.id, "❌ سفارش قبلاً لغو شده است.")
        return
    
    if order[8] != 'cancelled' and order[8] != 'incomplete':
        update_balance(order[1], order[5])
    update_order_status(order_id, "cancelled")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    bot.send_message(call.message.chat.id, f"❌ سفارش #{order_id} لغو شد. وجه به کاربر برگشت داده شد.")
    try:
        bot.send_message(order[1], f"❌ سفارش #{order_id} لغو شد. مبلغ `{format_balance(order[5])}` TRX به حساب شما برگشت داده شد.", parse_mode="Markdown")
    except:
        pass
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("complete_"))
def complete_order_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    order_id = int(call.data.split("_")[1])
    order = get_order_by_id(order_id)
    if not order:
        bot.answer_callback_query(call.id, "❌ سفارش یافت نشد.")
        return
    if order[8] == 'completed':
        bot.answer_callback_query(call.id, "❌ سفارش قبلاً انجام شده است.")
        return
    if order[8] == 'cancelled':
        bot.answer_callback_query(call.id, "❌ سفارش لغو شده و قابل اتمام نیست.")
        return
    update_order_status(order_id, "completed")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    bot.send_message(call.message.chat.id, f"✅ سفارش #{order_id} انجام شد.")
    member_type = "ممبر آپلودری اخلاقی" if order[2] == "ethical" else "ممبر آپلودری غیر اخلاقی"
    speed_text = {"very_slow": "خیلی کُند", "slow": "کُند", "medium": "متوسط", "fast": "سریع"}.get(order[7], "متوسط")
    completion_text = (f"✅ **سفارش #{order_id} با موفقیت به پایان رسید.**\n\n"
                       f"📋 **نوع سفارش:** {member_type}\n"
                       f"⚡️ **سرعت:** {speed_text}\n"
                       f"🔗 **لینک:** {order[3]}\n"
                       f"👥 **تعداد:** `{format_number(order[4])}`\n"
                       f"💰 **هزینه کل:** `{format_balance(order[5])}` TRX\n"
                       f"💳 **کارمزد:** `{format_balance(order[6])}` TRX\n\n"
                       f"از اعتماد شما سپاسگزاریم.")
    try:
        bot.send_message(order[1], completion_text, parse_mode="Markdown")
    except:
        pass
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("incomplete_"))
def incomplete_order_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    order_id = int(call.data.split("_")[1])
    order = get_order_by_id(order_id)
    if not order:
        bot.answer_callback_query(call.id, "❌ سفارش یافت نشد.")
        return
    if order[8] == 'completed':
        bot.answer_callback_query(call.id, "❌ سفارش قبلاً انجام شده است.")
        return
    if order[8] == 'cancelled':
        bot.answer_callback_query(call.id, "❌ سفارش لغو شده است.")
        return
    if order[8] == 'incomplete':
        bot.answer_callback_query(call.id, "❌ سفارش قبلاً ناقص اعلام شده است.")
        return
    update_order_status(order_id, "incomplete")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    bot.send_message(call.message.chat.id, f"⚠️ سفارش #{order_id} ناقص اعلام شد.")
    member_type = "ممبر آپلودری اخلاقی" if order[2] == "ethical" else "ممبر آپلودری غیر اخلاقی"
    incomplete_text = (f"⚠️ **سفارش #{order_id} ناقص اعلام شد.**\n\n"
                       f"📋 **نوع سفارش:** {member_type}\n"
                       f"🔗 **لینک:** {order[3]}\n"
                       f"👥 **تعداد:** `{format_number(order[4])}`\n"
                       f"💰 **هزینه کل:** `{format_balance(order[5])}` TRX\n\n"
                       f"لطفاً برای پیگیری با پشتیبانی تماس بگیرید.")
    try:
        bot.send_message(order[1], incomplete_text, parse_mode="Markdown")
    except:
        pass
    bot.answer_callback_query(call.id)

# ========== Admin Callbacks for Reports ==========
@bot.callback_query_handler(func=lambda call: call.data.startswith("reply_report_"))
def reply_report_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    report_id = int(call.data.split("_")[2])
    report = get_report_by_id(report_id)
    if not report:
        bot.answer_callback_query(call.id, "❌ گزارش یافت نشد.")
        return
    set_state(call.message.chat.id, "ADMIN_REPLY_TO_REPORT", {"report_id": report_id, "user_id": report[1]})
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    bot.send_message(call.message.chat.id, f"✏️ لطفاً پاسخ خود را برای کاربر (گزارش #{report_id}) ارسال کنید:")
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_REPLY_TO_REPORT" and m.from_user.id == OWNER_ID)
def send_reply_to_user(message):
    state = get_state(message.chat.id)
    report_id = state['data']['report_id']
    user_id = state['data']['user_id']
    reply_text = message.text.strip()
    if not reply_text:
        bot.send_message(message.chat.id, "❌ پاسخ نمی‌تواند خالی باشد.")
        return
    try:
        bot.send_message(user_id, f"📩 **پاسخ مدیریت به گزارش شما:**\n\n{reply_text}", parse_mode="Markdown")
        bot.send_message(message.chat.id, f"✅ پاسخ شما به کاربر ارسال شد.")
        update_report_status(report_id, "answered")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ خطا در ارسال پیام: {e}")
    clear_state(message.chat.id)

# ========== Admin Callbacks for Payments ==========
@bot.callback_query_handler(func=lambda call: call.data.startswith("approve_pay_"))
def approve_payment(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    payment_id = int(call.data.split("_")[2])
    payment = get_payment_by_id(payment_id)
    if not payment:
        bot.answer_callback_query(call.id, "❌ درخواست یافت نشد.")
        return
    if payment[4] != 'pending':
        bot.answer_callback_query(call.id, "❌ این درخواست قبلاً بررسی شده.")
        return
    update_payment_status(payment_id, "approved")
    update_balance(payment[1], payment[2])
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    bot.send_message(call.message.chat.id, f"✅ واریز #{payment_id} تایید شد. مبلغ `{format_balance(payment[2])}` TRX به کاربر افزوده شد.", parse_mode="Markdown")
    try:
        bot.send_message(payment[1], f"✅ درخواست شارژ شما به مبلغ `{format_balance(payment[2])}` TRX تایید شد و به حساب شما افزوده گردید.", parse_mode="Markdown")
    except:
        pass
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("reject_pay_"))
def reject_payment(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    payment_id = int(call.data.split("_")[2])
    payment = get_payment_by_id(payment_id)
    if not payment:
        bot.answer_callback_query(call.id, "❌ درخواست یافت نشد.")
        return
    if payment[4] != 'pending':
        bot.answer_callback_query(call.id, "❌ این درخواست قبلاً بررسی شده.")
        return
    update_payment_status(payment_id, "rejected")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    bot.send_message(call.message.chat.id, f"❌ واریز #{payment_id} رد شد.")
    try:
        bot.send_message(payment[1], f"❌ درخواست شارژ شما به مبلغ `{format_balance(payment[2])}` TRX رد شد. در صورت اشتباه دوباره اقدام کنید.", parse_mode="Markdown")
    except:
        pass
    bot.answer_callback_query(call.id)

# ========== Admin Panel Handlers ==========
@bot.message_handler(func=lambda m: m.text == "🔧 مدیریت" and m.from_user.id == OWNER_ID)
def admin_panel(message):
    bot.send_message(message.chat.id, "🔧 **پنل مدیریت**", parse_mode="Markdown", reply_markup=admin_keyboard())

@bot.message_handler(func=lambda m: m.text == "🔙 بازگشت" and m.from_user.id == OWNER_ID)
def back_to_main_admin(message):
    clear_state(message.chat.id)
    bot.send_message(message.chat.id, "🔙 بازگشت به منوی اصلی", parse_mode="Markdown", reply_markup=main_keyboard(is_admin=True))

@bot.message_handler(func=lambda m: m.text == "📊 آمار" and m.from_user.id == OWNER_ID)
def admin_stats(message):
    total = get_total_users()
    bot.send_message(message.chat.id, f"📊 **تعداد کل کاربران:** `{total}`", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "⏳ سفارشات در انتظار" and m.from_user.id == OWNER_ID)
def admin_pending_orders(message):
    orders = get_orders_by_status('pending')
    if not orders:
        bot.send_message(message.chat.id, "📭 **هیچ سفارش در انتظاری نیست.**")
        return
    for o in orders:
        o_id, uid, m_type, link, qty, cost, status, created = o
        type_name = "اخلاقی" if m_type == "ethical" else "غیراخلاقی"
        txt = (f"🆔 **#{o_id}**\n"
               f"👤 کاربر: `{uid}`\n"
               f"📋 نوع: {type_name}\n"
               f"🔗 لینک: {link}\n"
               f"👥 تعداد: `{format_number(qty)}`\n"
               f"💰 هزینه: `{format_balance(cost)}` TRX\n"
               f"📅 تاریخ: {created[:19]}")
        bot.send_message(message.chat.id, txt, parse_mode="Markdown", reply_markup=pending_order_actions_keyboard(o_id))

@bot.message_handler(func=lambda m: m.text == "📋 مدیریت سفارشات" and m.from_user.id == OWNER_ID)
def manage_all_orders(message):
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("📋 همه سفارشات", callback_data="list_all_orders"),
        InlineKeyboardButton("⏳ در انتظار", callback_data="list_pending_orders"),
        InlineKeyboardButton("✅ در حال انجام", callback_data="list_confirmed_orders"),
        InlineKeyboardButton("✔️ انجام شده", callback_data="list_completed_orders"),
        InlineKeyboardButton("❌ لغو شده", callback_data="list_cancelled_orders"),
        InlineKeyboardButton("⚠️ ناقص", callback_data="list_incomplete_orders")
    )
    bot.send_message(message.chat.id, "📋 **مدیریت سفارشات**\nوضعیت مورد نظر را انتخاب کنید:", parse_mode="Markdown", reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data.startswith("list_"))
def list_orders_by_status(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    status_map = {
        "all_orders": None,
        "pending_orders": "pending",
        "confirmed_orders": "confirmed",
        "completed_orders": "completed",
        "cancelled_orders": "cancelled",
        "incomplete_orders": "incomplete"
    }
    key = call.data[5:]  # remove "list_"
    status = status_map.get(key)
    if status is None:
        orders = get_all_orders(limit=30)
        title = "📋 **همه سفارشات (۳۰ تای آخر)**"
    else:
        orders = get_orders_by_status(status)
        status_name = {
            "pending": "در انتظار",
            "confirmed": "در حال انجام",
            "completed": "انجام شده",
            "cancelled": "لغو شده",
            "incomplete": "ناقص"
        }.get(status, status)
        title = f"📋 **سفارشات با وضعیت {status_name}**"
    
    if not orders:
        bot.edit_message_text(f"{title}\n📭 **هیچ سفارشی یافت نشد.**", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
        bot.answer_callback_query(call.id)
        return
    
    count = 0
    for o in orders:
        if count >= 10:
            break
        o_id, uid, m_type, link, qty, cost, order_status, created = o
        type_name = "اخلاقی" if m_type == "ethical" else "غیراخلاقی"
        status_emoji = {"pending":"⏳", "confirmed":"✅", "completed":"✔️", "cancelled":"❌", "incomplete":"⚠️"}.get(order_status, "❓")
        txt = (f"{status_emoji} **#{o_id}**\n"
               f"👤 کاربر: `{uid}`\n"
               f"📋 {type_name}\n"
               f"🔗 {link}\n"
               f"👥 `{format_number(qty)}`\n"
               f"💰 `{format_balance(cost)}` TRX\n"
               f"📅 {created[:19]}")
        bot.send_message(call.message.chat.id, txt, parse_mode="Markdown", reply_markup=order_management_full_keyboard(o_id))
        count += 1
    
    if len(orders) > 10:
        bot.send_message(call.message.chat.id, f"⚠️ تعداد سفارشات بیشتر از ۱۰ عدد است. فقط ۱۰ تای آخر نمایش داده شد.")
    
    bot.edit_message_text(title, call.message.chat.id, call.message.message_id, parse_mode="Markdown")
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: m.text == "💰 درخواست‌های شارژ" and m.from_user.id == OWNER_ID)
def admin_pending_payments(message):
    payments = get_pending_payments()
    if not payments:
        bot.send_message(message.chat.id, "📭 **هیچ درخواست شارژی در انتظار نیست.**")
        return
    for p in payments:
        p_id, uid, amount, txid, created = p
        txt = f"💰 **درخواست #{p_id}**\n👤 کاربر: `{uid}`\n💵 مبلغ: `{format_balance(amount)}` TRX\n🔗 TXID: `{txid}`\n📅 {created[:19]}"
        bot.send_message(message.chat.id, txt, parse_mode="Markdown", reply_markup=payment_approve_keyboard(p_id))

@bot.message_handler(func=lambda m: m.text == "📋 پاسخ به پیگیری" and m.from_user.id == OWNER_ID)
def admin_reports_list(message):
    reports = get_all_reports()
    if not reports:
        bot.send_message(message.chat.id, "📭 **هیچ گزارش پیگیری در انتظار پاسخی نیست.**")
        return
    for r in reports:
        rid, uid, oid, problem, status, created = r
        txt = (f"📋 **گزارش #{rid}**\n"
               f"👤 کاربر: `{uid}`\n"
               f"🆔 سفارش: #{oid}\n"
               f"📝 مشکل: {problem}\n"
               f"📅 تاریخ: {created[:19]}")
        bot.send_message(message.chat.id, txt, parse_mode="Markdown", reply_markup=report_actions_keyboard(rid))

@bot.message_handler(func=lambda m: m.text == "➕ افزودن موجودی" and m.from_user.id == OWNER_ID)
def add_balance_start(message):
    set_state(message.chat.id, "ADMIN_ADD_USER")
    bot.send_message(message.chat.id, "➕ **آیدی عددی کاربر را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_ADD_USER" and m.from_user.id == OWNER_ID)
def add_balance_get_user(message):
    try:
        uid = int(message.text.strip())
    except:
        bot.send_message(message.chat.id, "❌ آیدی نامعتبر.")
        return
    if not get_user(uid):
        bot.send_message(message.chat.id, "❌ کاربر وجود ندارد. ابتدا /start بزند.")
        clear_state(message.chat.id)
        return
    set_state(message.chat.id, "ADMIN_ADD_AMOUNT", {"target": uid})
    bot.send_message(message.chat.id, "💰 **مقدار TRX برای افزودن را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_ADD_AMOUNT" and m.from_user.id == OWNER_ID)
def add_balance_get_amount(message):
    try:
        amount = float(message.text.strip())
        if amount <= 0:
            raise ValueError
    except:
        bot.send_message(message.chat.id, "❌ عدد مثبت وارد کنید.")
        return
    state = get_state(message.chat.id)
    uid = state['data']['target']
    update_balance(uid, amount)
    new_user = get_user(uid)
    bot.send_message(message.chat.id, f"✅ `{format_balance(amount)}` TRX به کاربر `{uid}` افزوده شد.\n💰 موجودی جدید: `{format_balance(new_user[2])}` TRX", parse_mode="Markdown")
    clear_state(message.chat.id)

@bot.message_handler(func=lambda m: m.text == "➖ کسر موجودی" and m.from_user.id == OWNER_ID)
def deduct_balance_start(message):
    set_state(message.chat.id, "ADMIN_DEDUCT_USER")
    bot.send_message(message.chat.id, "➖ **آیدی عددی کاربر را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_DEDUCT_USER" and m.from_user.id == OWNER_ID)
def deduct_balance_get_user(message):
    try:
        uid = int(message.text.strip())
    except:
        bot.send_message(message.chat.id, "❌ آیدی نامعتبر.")
        return
    if not get_user(uid):
        bot.send_message(message.chat.id, "❌ کاربر وجود ندارد.")
        clear_state(message.chat.id)
        return
    set_state(message.chat.id, "ADMIN_DEDUCT_AMOUNT", {"target": uid})
    bot.send_message(message.chat.id, "💰 **مقدار TRX برای کسر را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_DEDUCT_AMOUNT" and m.from_user.id == OWNER_ID)
def deduct_balance_get_amount(message):
    try:
        amount = float(message.text.strip())
        if amount <= 0:
            raise ValueError
    except:
        bot.send_message(message.chat.id, "❌ عدد مثبت وارد کنید.")
        return
    state = get_state(message.chat.id)
    uid = state['data']['target']
    user = get_user(uid)
    if user[2] < amount:
        bot.send_message(message.chat.id, f"❌ موجودی کافی نیست. موجودی: `{format_balance(user[2])}` TRX", parse_mode="Markdown")
        clear_state(message.chat.id)
        return
    update_balance(uid, -amount)
    new_user = get_user(uid)
    bot.send_message(message.chat.id, f"✅ `{format_balance(amount)}` TRX از کاربر `{uid}` کسر شد.\n💰 موجودی جدید: `{format_balance(new_user[2])}` TRX", parse_mode="Markdown")
    clear_state(message.chat.id)

@bot.message_handler(func=lambda m: m.text == "✏️ تعرفه اخلاقی" and m.from_user.id == OWNER_ID)
def edit_ethical_start(message):
    set_state(message.chat.id, "ADMIN_EDIT_ETHICAL")
    bot.send_message(message.chat.id, "💰 **قیمت جدید هر ۱۰۰۰ ممبر اخلاقی (TRX) را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_EDIT_ETHICAL" and m.from_user.id == OWNER_ID)
def edit_ethical_set(message):
    try:
        new_price = float(message.text.strip())
        if new_price < 0:
            raise ValueError
    except:
        bot.send_message(message.chat.id, "❌ عدد معتبر وارد کنید.")
        return
    set_setting("ethical_price", new_price)
    bot.send_message(message.chat.id, f"✅ تعرفه ممبر اخلاقی به `{format_number(new_price)}` TRX (هر ۱۰۰۰ ممبر) تغییر کرد.", parse_mode="Markdown")
    clear_state(message.chat.id)

@bot.message_handler(func=lambda m: m.text == "✏️ تعرفه غیراخلاقی" and m.from_user.id == OWNER_ID)
def edit_unethical_start(message):
    set_state(message.chat.id, "ADMIN_EDIT_UNETHICAL")
    bot.send_message(message.chat.id, "💰 **قیمت جدید هر ۱۰۰۰ ممبر غیراخلاقی (TRX) را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_EDIT_UNETHICAL" and m.from_user.id == OWNER_ID)
def edit_unethical_set(message):
    try:
        new_price = float(message.text.strip())
        if new_price < 0:
            raise ValueError
    except:
        bot.send_message(message.chat.id, "❌ عدد معتبر وارد کنید.")
        return
    set_setting("unethical_price", new_price)
    bot.send_message(message.chat.id, f"✅ تعرفه ممبر غیراخلاقی به `{format_number(new_price)}` TRX (هر ۱۰۰۰ ممبر) تغییر کرد.", parse_mode="Markdown")
    clear_state(message.chat.id)

@bot.message_handler(func=lambda m: m.text == "✏️ کارمزد" and m.from_user.id == OWNER_ID)
def edit_fee_start(message):
    set_state(message.chat.id, "ADMIN_EDIT_FEE")
    bot.send_message(message.chat.id, "💰 **کارمزد جدید هر ۱۰۰۰ ممبر (TRX) را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_EDIT_FEE" and m.from_user.id == OWNER_ID)
def edit_fee_set(message):
    try:
        new_fee = float(message.text.strip())
        if new_fee < 0:
            raise ValueError
    except:
        bot.send_message(message.chat.id, "❌ عدد معتبر وارد کنید.")
        return
    set_setting("fee", new_fee)
    bot.send_message(message.chat.id, f"✅ کارمزد به `{format_number(new_fee)}` TRX (هر ۱۰۰۰ ممبر) تغییر کرد.", parse_mode="Markdown")
    clear_state(message.chat.id)

@bot.message_handler(func=lambda m: m.text == "✏️ حداقل شارژ" and m.from_user.id == OWNER_ID)
def edit_min_charge_start(message):
    set_state(message.chat.id, "ADMIN_EDIT_MIN_CHARGE")
    bot.send_message(message.chat.id, "💰 **حداقل مبلغ شارژ (TRX) را وارد کنید:**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_EDIT_MIN_CHARGE" and m.from_user.id == OWNER_ID)
def edit_min_charge_set(message):
    try:
        new_min = float(message.text.strip())
        if new_min <= 0:
            raise ValueError
    except:
        bot.send_message(message.chat.id, "❌ عدد مثبت معتبر وارد کنید.")
        return
    set_setting("min_charge", new_min)
    bot.send_message(message.chat.id, f"✅ حداقل شارژ به `{format_number(new_min)}` TRX تغییر کرد.", parse_mode="Markdown")
    clear_state(message.chat.id)

@bot.message_handler(func=lambda m: m.text == "⚙️ تنظیم کانال‌ها" and m.from_user.id == OWNER_ID)
def admin_channels_settings(message):
    keyboard = InlineKeyboardMarkup(row_width=1)
    keyboard.add(InlineKeyboardButton("🔧 کانال عضویت اول", callback_data="set_fc1"))
    keyboard.add(InlineKeyboardButton("🔧 کانال عضویت دوم", callback_data="set_fc2"))
    keyboard.add(InlineKeyboardButton("📢 کانال سفارشات", callback_data="set_order_ch"))
    keyboard.add(InlineKeyboardButton("💰 کانال واریزی‌ها", callback_data="set_payment_ch"))
    keyboard.add(InlineKeyboardButton("📞 کانال گزارشات", callback_data="set_report_ch"))
    keyboard.add(InlineKeyboardButton("🔙 بازگشت", callback_data="back_channels"))
    bot.send_message(message.chat.id, "⚙️ **تنظیم کانال‌های ربات**\nهر گزینه را انتخاب کنید و آیدی کانال را وارد کنید.", 
                     parse_mode="Markdown", reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data in ["set_fc1", "set_fc2", "set_order_ch", "set_payment_ch", "set_report_ch", "back_channels"])
def channels_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ فقط مدیر.", show_alert=True)
        return
    if call.data == "back_channels":
        bot.edit_message_text("🔧 بازگشت به پنل مدیریت", call.message.chat.id, call.message.message_id)
        bot.send_message(call.message.chat.id, "🔧 پنل مدیریت", parse_mode="Markdown", reply_markup=admin_keyboard())
        bot.answer_callback_query(call.id)
        return
    set_state(call.message.chat.id, "ADMIN_SET_CHANNEL", {"type": call.data})
    bot.edit_message_text(f"📝 **لطفاً آیدی کانال مورد نظر را ارسال کنید.**\nمثال: @my_channel", 
                          call.message.chat.id, call.message.message_id, parse_mode="Markdown")
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: get_state(m.chat.id)['state'] == "ADMIN_SET_CHANNEL" and m.from_user.id == OWNER_ID)
def set_channel_value(message):
    channel_id = message.text.strip()
    if not channel_id.startswith("@"):
        bot.send_message(message.chat.id, "❌ آیدی کانال باید با @ شروع شود. مثال: @my_channel")
        return
    state = get_state(message.chat.id)
    channel_type = state['data']['type']
    if channel_type == "set_fc1":
        set_setting("force_channel_1", channel_id)
        bot.send_message(message.chat.id, f"✅ کانال عضویت اول به {channel_id} تغییر کرد.")
    elif channel_type == "set_fc2":
        set_setting("force_channel_2", channel_id)
        bot.send_message(message.chat.id, f"✅ کانال عضویت دوم به {channel_id} تغییر کرد.")
    elif channel_type == "set_order_ch":
        set_setting("order_channel", channel_id)
        bot.send_message(message.chat.id, f"✅ کانال سفارشات به {channel_id} تغییر کرد.")
    elif channel_type == "set_payment_ch":
        set_setting("payment_channel", channel_id)
        bot.send_message(message.chat.id, f"✅ کانال واریزی‌ها به {channel_id} تغییر کرد.")
    elif channel_type == "set_report_ch":
        set_setting("report_channel", channel_id)
        bot.send_message(message.chat.id, f"✅ کانال گزارشات به {channel_id} تغییر کرد.")
    clear_state(message.chat.id)
    admin_channels_settings(message)

@bot.message_handler(func=lambda m: m.text == "🔓 فعال‌سازی سفارشات" and m.from_user.id == OWNER_ID)
def enable_orders(message):
    set_setting("orders_enabled", "1")
    bot.send_message(message.chat.id, "✅ سفارشات فعال شد.")

@bot.message_handler(func=lambda m: m.text == "🔒 غیرفعال‌سازی سفارشات" and m.from_user.id == OWNER_ID)
def disable_orders(message):
    set_setting("orders_enabled", "0")
    bot.send_message(message.chat.id, "❌ سفارشات غیرفعال شد.")

# ========== Fallback ==========
@bot.message_handler(func=lambda m: True)
def fallback(message):
    if get_state(message.chat.id)['state']:
        bot.send_message(message.chat.id, "⚠️ لطفاً درخواست قبلی را کامل کنید یا /start بزنید.")
    else:
        bot.send_message(message.chat.id, "❌ دستور نامعتبر. لطفاً از دکمه‌ها استفاده کنید.",
                         reply_markup=main_keyboard(is_admin=(message.from_user.id == OWNER_ID)))

# ========== Start ==========
if __name__ == "__main__":
    init_db()
    print("ربات با موفقیت استارت خورد...")
    bot.infinity_polling()