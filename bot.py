import sqlite3
import logging
import random
import re
import time
from datetime import datetime
from DrissionPage import ChromiumPage
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# --- 1. الإعدادات والمعلومات الأساسية ---
TOKEN = "8530898957:AAFS46dn6UHNzx17JHgMTbbUI_dzPjr-Byc"
ADMIN_GROUP_ID = -1003642914876 
CHANNEL_ID = "@lord6542" 
SY_CASH_NUM = "22148750"
SHAM_CASH_ID = "26049085f7a45d32896e7c704a32514f"
USD_RATE = 12000 
ORIGIN_VAL = "2650281-elias_1211@agent.nsp"
AGENT_URL = "https://agents.ichancy.com/dashboard"

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# --- 2. كود المتصفح (الخارق) ---
def run_creation_process(customer_name, password):
    try:
        page = ChromiumPage(9222)
        page.get(AGENT_URL)
        time.sleep(3)

        # الضغط على اللاعبين
        players_menu = page.ele('text:اللاعبين') or page.ele('.menu-item-text@@text()=اللاعبين')
        if players_menu:
            players_menu.click()
            time.sleep(1.5)
            sub_players = page.ele('text=اللاعبين', index=2)
            if sub_players:
                sub_players.click()
        
        time.sleep(2)

        # الضغط على زر (+) إضافة
        add_btn = page.ele('.icon bc-icon-plus-crm') or page.ele('text=إضافة')
        if add_btn:
            add_btn.parent().click()
        else:
            page.run_js("document.querySelector('.icon.bc-icon-plus-crm').parentElement.click();")
        
        time.sleep(2)

        # تجهيز البيانات
        clean_mid_name = re.sub(r'[^a-zA-Z]', '', customer_name)
        if not clean_mid_name: clean_mid_name = "Player"
        developed_user = f"{customer_name}_leader_{random.randint(10, 99)}"
        custom_email = f"{customer_name}@gmail.com"

        # اختيار الأصل (ضغط الفراغ + النقر بالأسفل بـ 1 سم)
        origin_input = page.ele('@placeholder=* الأصل')
        if origin_input:
            origin_input.click()
            time.sleep(3) 
            dropdown_item = page.ele(f't:span@text()={ORIGIN_VAL}') or page.ele('.ellipsis-text')
            if dropdown_item:
                dropdown_item.click()
            else:
                origin_input.click.at(offset_x=None, offset_y=40)
        
        time.sleep(1)

        # إكمال بقية الحقول
        mid_name_field = page.ele('@placeholder=الاسم الأوسط')
        if mid_name_field:
            mid_name_field.click()
            mid_name_field.input(clean_mid_name)

        page.ele('@placeholder=* user-name').input(developed_user)
        page.ele('@placeholder=* البريد الالكتروني').input(custom_email)
        page.ele('@placeholder=* كلمه المرور').input(password)

        time.sleep(1.5)

        # الضغط على تسجيل
        submit_btn = page.ele('text=تسجيل')
        if submit_btn:
            page.run_js("arguments[0].click();", submit_btn)
            time.sleep(5)
            return developed_user, custom_email
        
        return None, None
    except Exception as e:
        logging.error(f"Browser Error: {e}")
        return None, None

# --- 3. تهيئة وإدارة قاعدة البيانات ---
def init_db():
    conn = sqlite3.connect('ichancy_leader.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                      (user_id INTEGER PRIMARY KEY, 
                       game_user TEXT, game_pass TEXT,
                       bot_balance REAL DEFAULT 0.0)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS history 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                       user_id INTEGER, type TEXT, amount REAL, date TEXT)''')
    conn.commit(); conn.close()

def add_history(user_id, op_type, amount):
    conn = sqlite3.connect('ichancy_leader.db'); cursor = conn.cursor()
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute("INSERT INTO history (user_id, type, amount, date) VALUES (?, ?, ?, ?)", (user_id, op_type, amount, date_str))
    conn.commit(); conn.close()

def update_balance(user_id, amount, op_type=None):
    conn = sqlite3.connect('ichancy_leader.db'); cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    cursor.execute("UPDATE users SET bot_balance = bot_balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit(); conn.close()
    if op_type: add_history(user_id, op_type, amount)

def save_account_immediate(user_id, username, password):
    conn = sqlite3.connect('ichancy_leader.db'); cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    cursor.execute("UPDATE users SET game_user = ?, game_pass = ? WHERE user_id = ?", (username, password, user_id))
    conn.commit(); conn.close()

def get_user_data(user_id):
    conn = sqlite3.connect('ichancy_leader.db'); cursor = conn.cursor()
    cursor.execute("SELECT bot_balance, game_user, game_pass FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone(); conn.close()
    return row if row else (0.0, None, None)

# --- 4. نظام الاشتراك والواجهات ---
async def is_subscribed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return member.status in ['member', 'administrator', 'creator']
    except: return False

def sub_markup():
    return InlineKeyboardMarkup([[InlineKeyboardButton("📢 اشترك في القناة لتفعيل البوت", url=f"https://t.me/lord6542")], [InlineKeyboardButton("✅ تم الاشتراك", callback_data='check_sub')]])

def main_menu_kb(user_id):
    balance, _, _ = get_user_data(user_id)
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"💰 رصيدك: {balance:,.0f} ل.س", callback_data='none')],
        [InlineKeyboardButton("⚡️ قسم ايشانسي ⚡️", callback_data='ichancy_menu')],
        [InlineKeyboardButton("📥 شحن رصيد البوت", callback_data='dep_bot_menu'), InlineKeyboardButton("📤 سحب رصيد البوت", callback_data='w_bot_menu')],
        [InlineKeyboardButton("🔄 سجل العمليات", callback_data='history_view')],
        [InlineKeyboardButton("✉️ الدعم الفني", url="https://t.me/leader6542")],
        [InlineKeyboardButton("🆕 🃏 الجاكيبوت ✨", callback_data='jackpot')]
    ])

def ichancy_menu_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🆕 انشاء حساب جديد", callback_data='step1_acc')],
        [InlineKeyboardButton("🗂 حساباتي", callback_data='my_accounts')],
        [InlineKeyboardButton("💸 شحن حساب اللعبة", callback_data='charge_game_start')],
        [InlineKeyboardButton("📥 سحب رصيد من اللعبة", callback_data='withdraw_game_start')],
        [InlineKeyboardButton("❌ حذف الحساب", callback_data='confirm_delete_ask')],
        [InlineKeyboardButton("🔙 عودة", callback_data='back_main')]
    ])

# --- 5. معالجة العمليات والمدخلات ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    init_db()
    await context.bot.set_my_commands([BotCommand("start", "الرئيسية"), BotCommand("balance", "رصيدي"), BotCommand("cancel", "إلغاء")])
    if await is_subscribed(update, context):
        await update.message.reply_text("<b>⚡️ Leader Bot Manger</b>", reply_markup=main_menu_kb(update.effective_user.id), parse_mode='HTML')
    else: await update.message.reply_text("⚠️ يرجى الانضمام للقناة أولاً:", reply_markup=sub_markup())

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; uid, data = query.from_user.id, query.data
    await query.answer()

    if data == 'check_sub':
        if await is_subscribed(update, context): await query.edit_message_text("✅ تم التحقق!", reply_markup=main_menu_kb(uid))
        return
    if not await is_subscribed(update, context): return

    if data == 'back_main': await query.edit_message_text("<b>⚡️ Leader Bot Manger</b>", reply_markup=main_menu_kb(uid), parse_mode='HTML')
    elif data == 'ichancy_menu': await query.edit_message_text("⚡️ **خدمات ايشانسي المتوفرة:**", reply_markup=ichancy_menu_kb(), parse_mode='HTML')
    elif data == 'step1_acc':
        _, gu, _ = get_user_data(uid)
        if gu: return await query.edit_message_text("❌ لديك حساب بالفعل!", reply_markup=ichancy_menu_kb())
        context.user_data['mode'] = 'get_game_name'
        await query.edit_message_text("🆕 يرجى كتابة اسم المستخدم المطلوب للحساب:")
    elif data == 'my_accounts':
        _, gu, gp = get_user_data(uid)
        msg = f"🗂 **بيانات حسابك المسجل:**\n\n👤 الحساب: <code>{gu}</code>\n🔐 كلمة المرور: <code>{gp}</code>" if gu else "🗂 لم تقم بإنشاء حساب بعد."
        await query.edit_message_text(msg, reply_markup=ichancy_menu_kb(), parse_mode='HTML')
    elif data == 'confirm_delete_ask': await query.edit_message_text("⚠️ هل أنت متأكد من حذف الحساب نهائياً؟", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ نعم، احذف", callback_data='do_delete')], [InlineKeyboardButton("❌ تراجع", callback_data='ichancy_menu')]]))
    elif data == 'do_delete':
        conn = sqlite3.connect('ichancy_leader.db'); cursor = conn.cursor()
        cursor.execute("UPDATE users SET game_user=NULL, game_pass=NULL WHERE user_id=?", (uid,))
        conn.commit(); conn.close(); await query.edit_message_text("✅ تم حذف الحساب بنجاح.", reply_markup=ichancy_menu_kb())
    
    elif data == 'history_view':
        conn = sqlite3.connect('ichancy_leader.db'); cursor = conn.cursor()
        cursor.execute("SELECT type, amount, date FROM history WHERE user_id=? ORDER BY id DESC LIMIT 10", (uid,))
        rows = cursor.fetchall(); conn.close()
        msg = "🔄 سجل العمليات:\n\n" + "\n".join([f"📅 {r[2]} | {r[0]}: {r[1]:,.0f}" for r in rows]) if rows else "لا توجد سجلات."
        await query.edit_message_text(msg, reply_markup=main_menu_kb(uid))

    elif data == 'dep_bot_menu':
        await query.edit_message_text("📥 **شحن رصيد البوت**", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🟢 سيرياتيل كاش", callback_data='d_sy')], [InlineKeyboardButton("🔵 شام كاش", callback_data='d_sh')], [InlineKeyboardButton("🔙 عودة", callback_data='back_main')]]))
    elif data == 'd_sy':
        context.user_data.update({'p_type': 'syriatel', 'mode': 'get_tid'})
        await query.edit_message_text(f"🚀 **شحن سيرياتيل كاش**\nالرقم: <code>{SY_CASH_NUM}</code>\n\nأرسل الآن رقم العملية:")
    elif data == 'd_sh':
        await query.edit_message_text(f"💎 **شحن شام كاش**\nالمعرف: <code>{SHAM_CASH_ID}</code>", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🇸🇾 ليرة", callback_data='sh_syp')], [InlineKeyboardButton("🇺🇸 دولار", callback_data='sh_usd')]]))
    elif data.startswith('sh_'):
        context.user_data.update({'p_type': data, 'mode': 'get_tid'})
        await query.edit_message_text("✅ أرسل الآن رقم العملية:")
    elif data == 'w_bot_menu': await query.edit_message_text("📤 **سحب رصيد**", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🟢 سيرياتيل كاش", callback_data='w_sy')], [InlineKeyboardButton("🔵 شام كاش", callback_data='w_sh')]]))
    elif data.startswith('w_s'):
        context.user_data.update({'w_type': 'Syriatel' if 'sy' in data else 'ShamCash', 'mode': 'get_w_acc'})
        await query.edit_message_text("🏦 أرسل رقم حسابك:")

    elif data == 'charge_game_start':
        bal, gu, _ = get_user_data(uid)
        if not gu: return
        context.user_data.update({'mode': 'game_charge', 'pre_balance': bal})
        await query.edit_message_text(f"💸 شحن اللعبة\n💰 رصيدك: {bal:,.0f}\nأرسل المبلغ:")
    elif data == 'withdraw_game_start':
        _, gu, _ = get_user_data(uid)
        if not gu: return
        context.user_data['mode'] = 'game_withdraw'
        await query.edit_message_text(f"📥 سحب من اللعبة\nأرسل المبلغ:")

    elif data.startswith(('ok_', 'no_')):
        parts = data.split('_'); action, t_uid, amt, dtype = parts[0], int(parts[1]), float(parts[2]), parts[3]
        if action == 'no':
            if dtype == 'gch': update_balance(t_uid, amt)
            await context.bot.send_message(t_uid, "❌ نعتذر، تم رفض طلبك."); await query.edit_message_text("❌ تم الرفض."); return
        final = amt
        if dtype in ['sy', 'syp']: final = amt * 100
        elif dtype == 'usd': final = amt * USD_RATE
        if dtype == 'gch':
            pre = float(parts[4]); nb, _, _ = get_user_data(t_uid)
            await context.bot.send_message(t_uid, f"✅ تم شحن اللعبة!\n💰 المخصوم: {amt:,.0f}"); add_history(t_uid, "شحن لعبة", -amt)
        elif dtype in ['sy', 'syp', 'usd', 'gwi']:
            update_balance(t_uid, final, "شحن رصيد")
            await context.bot.send_message(t_uid, f"🎉 تم قبول الطلب! مضاف: {final:,.0f}")
        elif dtype == 'wbot':
            update_balance(t_uid, -amt, "سحب رصيد")
            await context.bot.send_message(t_uid, f"✅ تم السحب بنجاح للمبلغ: {amt:,.0f}")
        await query.edit_message_text(f"✅ تم التنفيذ بنجاح.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_subscribed(update, context): return
    uid, text, mode = update.effective_user.id, update.message.text, context.user_data.get('mode')

    if mode == 'get_game_name':
        context.user_data['temp_name'] = text; context.user_data['mode'] = 'get_game_pass'
        await update.message.reply_text(f"تمام، الاسم: {text}. الآن أرسل كلمة المرور:")
    elif mode == 'get_game_pass':
        name = context.user_data.get('temp_name'); password = text
        await update.message.reply_text("⏳ الرجاء الانتظار حتى يتم إنشاء الحساب...")
        user, email = run_creation_process(name, password)
        if user:
            save_account_immediate(uid, email, password)
            await context.bot.send_message(ADMIN_GROUP_ID, f"🆕 إنشاء آلي\nID: {uid}\n🕹 الحساب: {email}")
            await update.message.reply_text(f"الايميل: {email}\nكلمة المرور: {password}\n\nتم الانشاء بنجاح ✅")
        else: await update.message.reply_text("❌ فشل الإنشاء، يرجى المحاولة لاحقاً.")
        context.user_data['mode'] = None

    elif mode == 'get_tid':
        context.user_data.update({'tid': text, 'mode': 'get_amt'}); await update.message.reply_text("✅ أرسل المبلغ المحول:")
    elif mode == 'get_amt':
        tid, ptype = context.user_data['tid'], context.user_data['p_type']
        stype = 'sy' if ptype=='syriatel' else ('usd' if ptype=='sh_usd' else 'syp')
        await context.bot.send_message(ADMIN_GROUP_ID, f"📥 طلب شحن بوت\nID: {uid}\nرقم: {tid}\nمبلغ: {text}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ موافقة", callback_data=f"ok_{uid}_{text}_{stype}"), InlineKeyboardButton("❌ رفض", callback_data=f"no_{uid}_{text}_{stype}")]]))
        await update.message.reply_text("⏳ تم الإرسال للإدارة."); context.user_data['mode'] = None
    elif mode == 'get_w_acc':
        context.user_data.update({'w_acc': text, 'mode': 'get_w_amt'}); await update.message.reply_text("✅ أرسل المبلغ المراد سحبه:")
    elif mode == 'get_w_amt':
        amt = float(text); bal, _, _ = get_user_data(uid)
        if amt > bal: return await update.message.reply_text("❌ رصيدك لا يكفي!")
        await context.bot.send_message(ADMIN_GROUP_ID, f"📤 طلب سحب بوت\nID: {uid}\nحساب: {context.user_data['w_acc']}\nمبلغ: {amt:,.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ موافقة", callback_data=f"ok_{uid}_{amt}_wbot"), InlineKeyboardButton("❌ رفض", callback_data=f"no_{uid}_{amt}_wbot")]]))
        await update.message.reply_text("⏳ طلبك قيد المعالجة."); context.user_data['mode'] = None
    elif mode == 'game_charge':
        amt = float(text); bal, gu, _ = get_user_data(uid)
        if amt > bal: return await update.message.reply_text("❌ رصيدك لا يكفي!")
        pre = context.user_data.get('pre_balance', bal); update_balance(uid, -amt)
        await context.bot.send_message(ADMIN_GROUP_ID, f"🎮 شحن لعبة\nID: {uid}\nمبلغ: {amt:,.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ موافقة", callback_data=f"ok_{uid}_{amt}_gch_{pre}"), InlineKeyboardButton("❌ رفض", callback_data=f"no_{uid}_{amt}_gch_{pre}")]]))
        await update.message.reply_text(f"✅ تم الخصم وبانتظار التأكيد."); context.user_data['mode'] = None
    elif mode == 'game_withdraw':
        amt = float(text); _, gu, _ = get_user_data(uid)
        await context.bot.send_message(ADMIN_GROUP_ID, f"📥 سحب لعبة\nID: {uid}\nمبلغ: {amt:,.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ موافقة", callback_data=f"ok_{uid}_{amt}_gwi"), InlineKeyboardButton("❌ رفض", callback_data=f"no_{uid}_{amt}_gwi")]]))
        await update.message.reply_text("⏳ تم الإرسال بنجاح."); context.user_data['mode'] = None

if __name__ == '__main__':
    init_db(); app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()