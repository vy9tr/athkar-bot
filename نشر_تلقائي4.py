import telebot
from telebot import types
import json
import os
import threading
import time
import schedule
from datetime import datetime

# --- 1. الإعدادات الأساسية ---
TOKEN = "8250570040:AAE1d6YDjhrHzm2qyfSoKZoA6LiAjitgXmk"
# تعديل تقني للاستضافة فقط: إضافة threaded=True
bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=20)

DEV_ID = 6948152633  
DEV_USER = "@l4qqqq" 
MY_CHANNEL = "@nnuiv"  
CHANNELS_TO_SUB = ["@nnuiv"] 
DB_FILE = "bot_data.json"

# مخزن البيانات (Cache)
cache = {"users": {}, "daily": {}, "sub_done": {}}

# --- 2. إدارة البيانات (حفظ وتحميل) ---
def load_data():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    cache.update(data)
        except: pass

def save_data():
    try:
        with open(DB_FILE, "w") as f:
            json.dump(cache, f)
    except: pass

load_data()

# --- 3. التحقق من الاشتراك والقوائم ---
def is_user_subbed(uid):
    for channel in CHANNELS_TO_SUB:
        try:
            status = bot.get_chat_member(channel, uid).status
            if status in ['left', 'kicked']: return False
        except: return False 
    return True

def get_main_kb(uid):
    uid_str = str(uid)
    u_data = cache["users"].get(uid_str, {"points": 0})
    points = u_data.get("points", 0) if isinstance(u_data, dict) else u_data
    
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton(f"‹ تجميع النقاط : 🏹 ›", callback_data="collect"),
        types.InlineKeyboardButton(f"‹ عدد نقاطك : {points} 💳 ›", callback_data="p_info"),
        types.InlineKeyboardButton(f"‹ حسابك : 👤 ›", callback_data="acc"),
        types.InlineKeyboardButton(f"‹ الاحصائيات : 📈 ›", callback_data="stats"),
        types.InlineKeyboardButton(f"‹ للإشتراك : 💰 ›", callback_data="buy_prem"),
        types.InlineKeyboardButton(f"‹ تفعيل النشر التلقائي ⚙️ ›", callback_data="activate_auto")
    )
    return kb

# --- 4. معالجة الأوامر الرئيسية ---
@bot.message_handler(commands=['start'])
def start_cmd(message):
    uid = str(message.from_user.id)
    
    # نظام رابط الإحالة
    if len(message.text.split()) > 1:
        ref_id = message.text.split()[1]
        if uid not in cache["users"] and ref_id != uid:
            if ref_id in cache["users"]:
                cache["users"][ref_id]["points"] = cache["users"][ref_id].get("points", 0) + 100
                try: bot.send_message(ref_id, "✅ دخل شخص من رابطك وحصلت على 100 نقطة!")
                except: pass

    if uid not in cache["users"]:
        cache["users"][uid] = {"points": 0, "name": message.from_user.first_name}
        save_data()
    
    points = cache["users"][uid].get("points", 0)
    welcome = (
        f"السلام عليكم ورحمة الله وبركاته انرت في\n"
        f"بوت النـشر التلقائـي لنـشر الأذكار، الأدعيـة\n"
        f"والرسائل تلقائي في قناتك .\n\n"
        f"‹ عدد نقاطك : {points} 💳 ›"
    )
    bot.send_message(message.chat.id, welcome, reply_markup=get_main_kb(uid))

# --- 5. معالجة كافة الأزرار (Callback) ---
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    uid = str(call.from_user.id)
    if uid not in cache["users"]: cache["users"][uid] = {"points": 0}

    # خانة الإشتراك مطور
    if call.data == "buy_prem":
        bot.send_message(
            call.message.chat.id, 
            "💰 لشراء النقاط أو الاشتراك المدفوع:\nتواصل مع المطور مباشرة عبر المعرف: @l4qqqq"
        )
        bot.answer_callback_query(call.id)

    # قائمة تجميع النقاط
    elif call.data == "collect":
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(
            types.InlineKeyboardButton("🎁 هدية يومية (25 نقطة)", callback_data="get_daily"),
            types.InlineKeyboardButton("🔗 رابط الدعوة (100 نقطة)", callback_data="get_link"),
            types.InlineKeyboardButton("📢 الاشتراك في القنوات (50 نقطة)", callback_data="sub_channels"),
            types.InlineKeyboardButton("‹ رجوع ›", callback_data="back_home")
        )
        bot.edit_message_text("🏹 طرق تجميع النقاط المتوفرة:", call.message.chat.id, call.message.message_id, reply_markup=kb)

    # خانة تفعيل النشر التلقائي
    elif call.data == "activate_auto":
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(
            types.InlineKeyboardButton("خطة يوم واحد ⏳ (500 ن)", callback_data="buy_1d"),
            types.InlineKeyboardButton("خطة أسبوع كامل ✨ (2000 ن)", callback_data="buy_1w"),
            types.InlineKeyboardButton("خطة شهر كامل 💎 (5000 ن)", callback_data="buy_1m"),
            types.InlineKeyboardButton("‹ رجوع ›", callback_data="back_home")
        )
        msg_text = (
            "⚙️ **قسم تفعيل النشر التلقائي**\n\n"
            "يمكنك إضافة بوت الى قناتك ليعمل النشر التلقائي، اشترك في احد المخطط التالي:"
        )
        bot.edit_message_text(msg_text, call.message.chat.id, call.message.message_id, reply_markup=kb, parse_mode="Markdown")

    elif call.data.startswith("buy_"):
        plan_type = call.data.split("_")[1]
        plans = {
            "1d": {"name": "يوم واحد", "cost": 500},
            "1w": {"name": "أسبوع", "cost": 2000},
            "1m": {"name": "شهر", "cost": 5000}
        }
        
        cost = plans[plan_type]["cost"]
        plan_name = plans[plan_type]["name"]
        current_points = cache["users"][uid].get("points", 0)

        if current_points >= cost:
            cache["users"][uid]["points"] -= cost
            save_data()
            
            bot.answer_callback_query(call.id, f"✅ تم تفعيل طلبك لـ {plan_name}", show_alert=True)
            bot.send_message(call.message.chat.id, f"✅ تم شراء خطة ({plan_name}) بنجاح!\n\nتم خصم {cost} نقطة. يرجى إرسال معرف قناتك (مثال: @nnuiv) إلى المطور {DEV_USER} لإتمام الربط.")
            
            dev_msg = (
                f"🔔 **طلب تفعيل جديد**\n\n"
                f"👤 المستخدم: {call.from_user.first_name}\n"
                f"🆔 الآيدي: `{uid}`\n"
                f"🎫 الخطة: {plan_name}\n"
                f"💰 التكلفة: {cost} نقطة"
            )
            bot.send_message(DEV_ID, dev_msg, parse_mode="Markdown")
            bot.edit_message_text("القائمة الرئيسية 🚀", call.message.chat.id, call.message.message_id, reply_markup=get_main_kb(uid))
        else:
            bot.answer_callback_query(call.id, f"❌ نقاطك غير كافية! تحتاج {cost} نقطة.", show_alert=True)
            bot.send_message(call.message.chat.id, f"⚠️ عذراً، رصيدك الحالي ({current_points}) لا يكفي لشراء خطة {plan_name}. تحتاج إلى {cost} نقطة.")

    # الهدية اليومية
    elif call.data == "get_daily":
        today = datetime.now().strftime("%Y-%m-%d")
        if cache.setdefault("daily", {}).get(uid) == today:
            bot.answer_callback_query(call.id, "❌ استلمت هديتك اليوم بالفعل!", show_alert=True)
        else:
            cache["daily"][uid] = today
            cache["users"][uid]["points"] = cache["users"][uid].get("points", 0) + 25
            save_data()
            bot.answer_callback_query(call.id, "✅ حصلت على 25 نقطة!", show_alert=True)
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=get_main_kb(uid))

    elif call.data == "get_link":
        bot_user = bot.get_me().username
        link = f"https://t.me/{bot_user}?start={uid}"
        bot.send_message(call.message.chat.id, f"🔗 رابط الدعوة الخاص بك:\n`{link}`")

    elif call.data == "sub_channels":
        if uid in cache.get("sub_done", {}):
            bot.edit_message_text("✅ أنت مشترك بجميع القنوات بالفعل .", call.message.chat.id, call.message.message_id, reply_markup=get_main_kb(uid))
        else:
            kb = types.InlineKeyboardMarkup(row_width=1)
            for ch in CHANNELS_TO_SUB:
                kb.add(types.InlineKeyboardButton(f"انضم هنا: {ch}", url=f"https://t.me/{ch.replace('@','')}"))
            kb.add(types.InlineKeyboardButton("تحقق من الانضمام ✅", callback_data="verify_sub"))
            bot.edit_message_text("اشترك في القناة ثم اضغط تحقق:", call.message.chat.id, call.message.message_id, reply_markup=kb)

    elif call.data == "verify_sub":
        if is_user_subbed(uid):
            if uid not in cache.get("sub_done", {}):
                cache["users"][uid]["points"] = cache["users"][uid].get("points", 0) + 50
                cache.setdefault("sub_done", {})[uid] = True
                save_data()
            bot.edit_message_text("✅ تم التحقق بنجاح!", call.message.chat.id, call.message.message_id, reply_markup=get_main_kb(uid))
        else:
            bot.answer_callback_query(call.id, "❌ لم تشترك بعد!", show_alert=True)

    elif call.data == "p_info":
        p = cache["users"][uid].get("points", 0)
        bot.answer_callback_query(call.id, f"💳 رصيدك: {p} نقطة", show_alert=True)

    elif call.data == "acc":
        p = cache["users"][uid].get("points", 0)
        bot.send_message(call.message.chat.id, f"👤 حسابك:\n— الاسم: {call.from_user.first_name}\n— الآيدي: `{uid}`\n— النقاط: {p}", parse_mode="Markdown")

    elif call.data == "stats":
        total = len(cache["users"])
        bot.send_message(call.message.chat.id, f"📈 الإحصائيات:\n— المشتركين: {total}\n— الحالة: مستقر ✅")

    elif call.data == "back_home":
        bot.edit_message_text("القائمة الرئيسية 🚀", call.message.chat.id, call.message.message_id, reply_markup=get_main_kb(uid))

    bot.answer_callback_query(call.id)

# --- 6. نظام النشر المجدول ---
def broadcast():
    try: bot.send_message(MY_CHANNEL, "> **تذكير:-**\n\nصلِّ على محمد ﷺ.", parse_mode="Markdown")
    except: pass

def run_scheduler():
    schedule.every(2).hours.do(broadcast)
    while True:
        schedule.run_pending()
        time.sleep(10)

# --- 7. التشغيل الآمن ---
if __name__ == "__main__":
    t = threading.Thread(target=run_scheduler)
    t.daemon = True
    t.start()
    
    print("✅ البوت يعمل الآن..")
    # تعديل تقني لضمان استقرار البوت على السيرفر (infinity_polling)
    bot.infinity_polling(timeout=10, long_polling_timeout=5)
