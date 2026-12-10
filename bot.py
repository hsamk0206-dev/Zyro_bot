import time
import requests
import sqlite3
import random

# --- تنظیمات اولیه ---
TOKEN = "1573572129:OeDVCD63uD-HgH0621wwzQJc2VSW7PXZ-rQ"  # توکن ربات خود را اینجا بگذارید
BASE_URL = f"https://tapi.bale.ai/bot{TOKEN}/"
last_update_id = 0

# --- جداول لول و پاداش ---
GUILD_LEVEL_REQ = {
    1: 1000, 2: 2000, 3: 3000, 4: 8000, 5: 10000,
    6: 15000, 7: 18000, 8: 20000, 9: 25000, 10: 30000
}

USER_REWARDS = {
    1: 50, 2: 50, 3: 50, 4: 50, 5: 100,
    6: 100, 7: 200, 8: 300, 9: 400, 10: 500,
    11: 500, 12: 600, 13: 700, 14: 800, 15: 900,
    16: 1000, 17: 1000, 18: 1000, 19: 1000, 20: 1000
}

# --- تنظیمات دیتابیس ---
def init_db():
    conn = sqlite3.connect('zyro_v8.db') 
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER,
            chat_id INTEGER,
            uid TEXT,
            name TEXT,
            points INTEGER DEFAULT 0,
            coins INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            count INTEGER DEFAULT 0,
            last_time INTEGER DEFAULT 0,
            donated INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, chat_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS treasury (
            chat_id INTEGER PRIMARY KEY,
            total INTEGER DEFAULT 0,
            guild_level INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    return conn

db_conn = init_db()

# --- توابع دیتابیس ---
def get_user(user_id, chat_id):
    cursor = db_conn.cursor()
    cursor.execute('SELECT * FROM users WHERE user_id = ? AND chat_id = ?', (user_id, chat_id))
    return cursor.fetchone()

def create_user(user_id, chat_id, name):
    cursor = db_conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users WHERE chat_id = ?', (chat_id,))
    count = cursor.fetchone()[0]
    new_uid = f"{count + 1:04d}"
    cursor.execute('INSERT INTO users (user_id, chat_id, uid, name) VALUES (?, ?, ?, ?)', (user_id, chat_id, new_uid, name))
    db_conn.commit()
    return get_user(user_id, chat_id)

def update_user_stats(user_id, chat_id, points, coins, level, count, last_time, donated):
    cursor = db_conn.cursor()
    cursor.execute('''
        UPDATE users SET points=?, coins=?, level=?, count=?, last_time=?, donated=? 
        WHERE user_id=? AND chat_id=?
    ''', (points, coins, level, count, last_time, donated, user_id, chat_id))
    db_conn.commit()

def get_treasury_data(chat_id):
    cursor = db_conn.cursor()
    cursor.execute('SELECT total, guild_level FROM treasury WHERE chat_id = ?', (chat_id,))
    res = cursor.fetchone()
    if res: return res[0], res[1]
    else:
        cursor.execute('INSERT INTO treasury (chat_id, total, guild_level) VALUES (?, 0, 0)', (chat_id,))
        db_conn.commit()
        return 0, 0

def update_treasury(chat_id, amount):
    cursor = db_conn.cursor()
    cursor.execute('INSERT INTO treasury (chat_id, total) VALUES (?, ?) ON CONFLICT(chat_id) DO UPDATE SET total = total + ?', (chat_id, amount, amount))
    db_conn.commit()

def update_guild_level(chat_id, new_level, new_total):
    cursor = db_conn.cursor()
    cursor.execute('UPDATE treasury SET guild_level = ?, total = ? WHERE chat_id = ?', (new_level, new_total, chat_id))
    db_conn.commit()

def get_coin_price():
    time_block = int(time.time()) // 600 
    random.seed(time_block)
    return random.randint(200, 1000)

# --- توابع ربات ---
def send_message(chat_id, text, reply_markup=None, reply_to=None):
    data = {"chat_id": chat_id, "text": text}
    if reply_markup: data["reply_markup"] = reply_markup
    if reply_to: data["reply_to_message_id"] = reply_to
    try:
        requests.post(BASE_URL + "sendMessage", json=data, timeout=10)
    except Exception as e:
        print("خطا در ارسال پیام:", e)

def get_main_keyboard():
    return {
        "keyboard": [[{"text": "💰 پروفایل من"}], [{"text": "📖 راهنما"}], [{"text": "🏆 لیدربورد"}, {"text": "🏦 خزانه گروه"}]],
        "resize_keyboard": True
    }

def handle_message(message):
    chat_type = message.get("chat", {}).get("type")
    if chat_type not in ["group", "supergroup"]: return

    chat_id = message.get("chat", {}).get("id")
    user_id = message.get("from", {}).get("id")
    name = message.get("from", {}).get("first_name", "کاربر")
    text = message.get("text", "").strip()
    msg_id = message.get("message_id")

    if not chat_id or not user_id or not text: return

    user_data = get_user(user_id, chat_id)
    if not user_data:
        user_data = create_user(user_id, chat_id, name)

    uid = user_data[2]
    points = user_data[4]
    coins = user_data[5]
    level = user_data[6]
    count = user_data[7]
    last_time = user_data[8]
    donated = user_data[9]

    # --- دستور /start ---
    if text == "/start":
        welcome_text = (
            f"سلام {name} عزیز! 👋\n"
            "به ربات **ZYRO** خوش آمدید.\n"
            "📖 برای یادگیری قوانین، کلمه **راهنما** را بفرستید.\n\n"
            f"🆔 نام کاربری عددی شما: `{uid}`"
        )
        send_message(chat_id, welcome_text, get_main_keyboard(), msg_id)

    # --- راهنما (دقیقا طبق درخواست شما) ---
    elif text == "/help" or text == "راهنما" or text == "📖 راهنما":
        help_text = (
            "📖 **راهنمای ZYRO**\n\n"
            "1️⃣ **جمع‌آوری زایرو:** کلمه «زایرو» را بفرستید تا ۵۰ پوینت بگیرید. (هر ۵ دقیقه یک‌بار).\n"
            "2️⃣ **لول گرفتن:** هر ۱۰ بار گفتن زایرو، ۱ لول اضافه می‌شود (حداکثر ۲۰).\n"
            "3️⃣ **اهدا به خزانه:** با دستور `/donate [عدد]` (مثلاً `/donate 50`).\n"
            "4️⃣ **دستورات دیگر:**\n"
            "👤 `/profile` : مشاهده موجودی و لول\n"
            "🏆 `/leaderboard` : جدول اهداکننده‌ها\n"
            "🏦 `/treasury` : مشاهده خزانه گروه\n"
            "5️⃣ **خرید و فروش سکه:** برای خرید زایرو سکه دستور `/seke` و برای فروش `/Fseke` را بزنید.\n"
            "6️⃣ **انتقال زایرو پوینت:** `/tp [نام عددی کاربر] [تعداد]` (مثلاً `/tp 0002 100`)"
        )
        send_message(chat_id, help_text, get_main_keyboard(), msg_id)

    # --- زایرو ---
    elif text == "زایرو":
        current_time = int(time.time())
        if current_time - last_time < 300:
            remaining = 300 - (current_time - last_time)
            mins, secs = remaining // 60, remaining % 60
            send_message(chat_id, f"⏳ {name} عزیز، باید {mins} دقیقه و {secs} ثانیه دیگر صبر کنید.", get_main_keyboard(), msg_id)
        else:
            reward = USER_REWARDS.get(level, 1000)
            new_points = points + reward
            new_count = count + 1
            new_level = min((new_count // 10) + 1, 20)
            
            update_user_stats(user_id, chat_id, new_points, coins, new_level, new_count, current_time, donated)
            
            msg = f"💎 {name} عزیز، {reward} زایرو پوینت دریافت کردید!\n💰 موجودی: {new_points}"
            if new_level > level:
                msg += f"\n\n🎉 **تبریک!** لول شما به {new_level} ارتقا یافت."
                
            send_message(chat_id, msg, get_main_keyboard(), msg_id)

    # --- اهدا به خزانه ---
    elif text.startswith("/donate"):
        try:
            amount = int(text.split()[1])
            if amount <= 0 or points < amount:
                send_message(chat_id, "❌ تعداد نامعتبر یا موجودی ناکافی!", get_main_keyboard(), msg_id)
                return
            
            new_points = points - amount
            new_donated = donated + amount
            update_user_stats(user_id, chat_id, new_points, coins, level, count, last_time, new_donated)
            update_treasury(chat_id, amount)
            
            current_total, current_guild_level = get_treasury_data(chat_id)
            next_level = current_guild_level + 1
            req_amount = GUILD_LEVEL_REQ.get(next_level)
            
            guild_msg = f"🤝 {name} عزیز، {amount} زایرو پوینت به خزانه اهدا کرد!\n💰 موجودی جدید: {new_points}"
            
            if req_amount and current_total >= req_amount:
                new_total = current_total - req_amount
                update_guild_level(chat_id, next_level, new_total)
                guild_msg += f"\n\n🎊 **تبریک به همه اعضا!** گروه به **لول {next_level}** ارتقا یافت!\n(هزینه: {req_amount} پوینت. موجودی خزانه: {new_total})"
                
            send_message(chat_id, guild_msg, get_main_keyboard(), msg_id)
        except:
            send_message(chat_id, "فرمت صحیح: `/donate 50`", get_main_keyboard(), msg_id)

    # --- انتقال به کاربر ---
    elif text.startswith("/tp"):
        try:
            parts = text.split()
            target_uid = parts[1]
            amount = int(parts[2])
            
            if target_uid == uid or amount <= 0 or points < amount:
                send_message(chat_id, "❌ مقدار نامعتبر یا نمی‌توانید به خودتان بفرستید!", get_main_keyboard(), msg_id)
                return
                
            cursor = db_conn.cursor()
            cursor.execute('SELECT user_id, points FROM users WHERE chat_id = ? AND uid = ?', (chat_id, target_uid))
            target_user = cursor.fetchone()
            
            if not target_user:
                send_message(chat_id, "❌ کاربری با این UID یافت نشد!", get_main_keyboard(), msg_id)
                return
                
            target_user_id, target_points = target_user
            update_user_stats(user_id, chat_id, points - amount, coins, level, count, last_time, donated)
            cursor.execute('UPDATE users SET points = points + ? WHERE user_id = ? AND chat_id = ?', (amount, target_user_id, chat_id))
            db_conn.commit()
            
            send_message(chat_id, f"✅ {amount} پوینت به کاربر {target_uid} منتقل شد!\n💰 موجودی جدید شما: {points - amount}", get_main_keyboard(), msg_id)
        except:
            send_message(chat_id, "فرمت صحیح: `/tp 0002 100`", get_main_keyboard(), msg_id)

    # --- پروفایل ---
    elif text == "/profile" or text == "💰 پروفایل من":
        total_treasury, guild_level = get_treasury_data(chat_id)
        current_reward = USER_REWARDS.get(level, 1000)
        next_guild_req = GUILD_LEVEL_REQ.get(guild_level + 1)
        
        if next_guild_req:
            guild_progress = f"{total_treasury} / {next_guild_req} پوینت"
        else:
            guild_progress = "حداکثر لول (۱۰)"

        msg = (
            f"👤 **پروفایل شما** (UID: `{uid}`)\n"
            f"➖➖➖➖➖➖➖➖➖➖\n"
            f"⭐ **لول شما:** {level}\n"
            f"🎁 **پاداش هر زایرو:** {current_reward} پوینت\n"
            f"🔁 **تعداد دفعات زایرو:** {count}\n"
            f"➖➖➖➖➖➖➖➖➖➖\n"
            f"💰 **موجودی پوینت:** {points}\n"
            f"🪙 **موجودی سکه:** {coins}\n"
            f"🤝 **کل اهدای شما:** {donated} پوینت\n"
            f"➖➖➖➖➖➖➖➖➖➖\n"
            f"🏰 **لول گروه:** {guild_level}\n"
            f"🏦 **خزانه گروه:** {total_treasury} پوینت\n"
            f"🎯 **نیاز برای لول بعدی:** {guild_progress}"
        )
        send_message(chat_id, msg, get_main_keyboard(), msg_id)

    # --- خزانه ---
    elif text == "/treasury" or text == "🏦 خزانه گروه":
        total, guild_level = get_treasury_data(chat_id)
        next_req = GUILD_LEVEL_REQ.get(guild_level + 1)
        
        msg = f"🏦 **خزانه گروه** (لول {guild_level})\n\n"
        msg += f"💰 موجودی فعلی: {total} پوینت\n"
        
        if next_req:
            needed = next_req - total
            if needed > 0:
                msg += f"🎯 نیاز برای لول {guild_level + 1}: {needed} پوینت دیگر\n"
                msg += f"(مجموع نیاز: {next_req} پوینت)"
            else:
                msg += f"🎯 شما آماده ارتقا به لول {guild_level + 1} هستید! (کافیست یک اهدا انجام دهید)"
        else:
            msg += "🎯 گروه شما به حداکثر لول (۱۰) رسیده است!"
            
        send_message(chat_id, msg, get_main_keyboard(), msg_id)

    # --- لیدربورد ---
    elif text == "/leaderboard" or text == "🏆 لیدربورد":
        cursor = db_conn.cursor()
        
        cursor.execute('SELECT name, donated FROM users WHERE chat_id = ? AND donated > 0 ORDER BY donated DESC LIMIT 5', (chat_id,))
        top_donors = cursor.fetchall()
        
        cursor.execute('SELECT name, points FROM users WHERE chat_id = ? AND points > 0 ORDER BY points DESC LIMIT 5', (chat_id,))
        top_rich = cursor.fetchall()

        msg = "📊 **لیدربورد گروه** 📊\n\n"
        
        msg += "👑 **برترین اهداکنندگان:**\n"
        if not top_donors:
            msg += "هنوز کسی اهدا نکرده است.\n"
        else:
            for i, (u_name, u_donated) in enumerate(top_donors, 1):
                msg += f"{i}. {u_name}: {u_donated} پوینت\n"
                
        msg += "\n💰 **ثروتمندترین افراد:**\n"
        if not top_rich:
            msg += "هنوز کسی پوینت جمع نکرده است.\n"
        else:
            for i, (u_name, u_points) in enumerate(top_rich, 1):
                msg += f"{i}. {u_name}: {u_points} پوینت\n"

        send_message(chat_id, msg, get_main_keyboard(), msg_id)

    # --- خرید سکه ---
    elif text == "/seke":
        price = get_coin_price()
        if points < price:
            send_message(chat_id, f"❌ موجودی کافی نیست! قیمت سکه: {price} پوینت", get_main_keyboard(), msg_id)
            return
        update_user_stats(user_id, chat_id, points - price, coins + 1, level, count, last_time, donated)
        send_message(chat_id, f"🪙 ۱ سکه خریدید!\n💸 هزینه: {price}\n💰 موجودی: {points - price}", get_main_keyboard(), msg_id)

    # --- فروش سکه ---
    elif text == "/Fseke":
        if coins < 1:
            send_message(chat_id, "❌ سکه‌ای برای فروش ندارید!", get_main_keyboard(), msg_id)
            return
        price = get_coin_price()
        update_user_stats(user_id, chat_id, points + price, coins - 1, level, count, last_time, donated)
        send_message(chat_id, f"🪙 ۱ سکه فروختید!\n💰 دریافت: {price}\n💰 موجودی: {points + price}", get_main_keyboard(), msg_id)

def poll_updates():
    global last_update_id
    print("ربات ZYRO روشن شد. (نسخه نهایی ۸)")
    
    while True:
        try:
            url = BASE_URL + f"getUpdates?offset={last_update_id + 1}&timeout=30"
            response = requests.get(url, timeout=35)
            data = response.json()
            
            if data.get("ok") and data.get("result"):
                for update in data["result"]:
                    last_update_id = update["update_id"]
                    if "message" in update:
                        handle_message(update["message"])
        except Exception as e:
            print("خطای شبکه:", e)
            time.sleep(5)self.end_headers()
        if __name__ == "__main__":
    import os
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import threading

    # ساخت یک سرور وب ساده تا Render فکر کند ربات زنده است
    class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ZYRO Bot is running!")

    def run_server():
        # Render پورت را از متغیر محیطی PORT می‌خواند
        port = int(os.environ.get("PORT", 10000))
        server = HTTPServer(('0.0.0.0', port), SimpleHTTPRequestHandler)
        server.serve_forever()

    # اجرای سرور در پس‌زمینه (در یک نخ جداگانه)
    threading.Thread(target=run_server, daemon=True).start()

    # اجرای ربات اصلی
    if TOKEN == "1573572129:OeDVCD63uD-HgH0621wwzQJc2VSW7PXZ-rQ":
        print("❌ لطفاً توکن ربات را وارد کنید!")
    else:
        poll_updates()
