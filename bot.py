# -*- coding: utf-8 -*-
import logging
import threading
import time
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, MessageHandler, Filters, CallbackContext

logging.basicConfig(level=logging.INFO)

# 🛠️ تنظیمات (خواندن از Environment Variables در Railway)
TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID")

# 📂 دیتای پست‌ها
posts = {}
post_id_counter = 1

# 🚀 شروع
def start(update: Update, context: CallbackContext):
    update.message.reply_text("سلام 👋\nبه ربات مدیریت پست خوش اومدی!\n\nپست متنی یا تصویری رو بفرست تا ذخیره بشه 📝")

# ➕ افزودن پست
def add_post(update: Update, context: CallbackContext):
    global post_id_counter
    text = update.message.caption if update.message.caption else update.message.text
    photo = update.message.photo[-1].file_id if update.message.photo else None

    pid = post_id_counter
    posts[pid] = {
        "text": text,
        "photo": photo,
        "interval": 900,   # ⏱️ پیش‌فرض 15 دقیقه
        "active": True,
        "last_msg_id": None
    }
    post_id_counter += 1

    # دکمه‌ها
    keyboard = [
        [InlineKeyboardButton("✅ فعال", callback_data=f"on_{pid}"),
         InlineKeyboardButton("⏸ توقف", callback_data=f"off_{pid}")],
        [InlineKeyboardButton("❌ حذف", callback_data=f"del_{pid}")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    update.message.reply_text(f"✅ پست با آی‌دی {pid} ذخیره شد و فعال است 🚀", reply_markup=reply_markup)

    # اجرای زمان‌بندی
    t = threading.Thread(target=scheduler, args=(pid, context))
    t.start()

# ⏱️ زمان‌بندی ارسال پست
def scheduler(pid, context: CallbackContext):
    while True:
        if pid not in posts or not posts[pid]["active"]:
            break
        try:
            # حذف پیام قبلی
            if posts[pid]["last_msg_id"]:
                context.bot.delete_message(CHANNEL_ID, posts[pid]["last_msg_id"])
            # ارسال جدید
            if posts[pid]["photo"]:
                msg = context.bot.send_photo(CHANNEL_ID, posts[pid]["photo"], caption=posts[pid]["text"])
            else:
                msg = context.bot.send_message(CHANNEL_ID, posts[pid]["text"])
            posts[pid]["last_msg_id"] = msg.message_id
        except Exception as e:
            print("⚠️ خطا:", e)
        time.sleep(posts[pid]["interval"])

# 🎛️ دکمه‌های مدیریتی
def button(update: Update, context: CallbackContext):
    query = update.callback_query
    query.answer()
    action, pid = query.data.split("_")
    pid = int(pid)

    if pid not in posts:
        query.edit_message_text("⚠️ پست پیدا نشد.")
        return

    if action == "on":
        posts[pid]["active"] = True
        query.edit_message_text(f"✅ پست {pid} فعال شد.")
        t = threading.Thread(target=scheduler, args=(pid, context))
        t.start()
    elif action == "off":
        posts[pid]["active"] = False
        query.edit_message_text(f"⏸ پست {pid} متوقف شد.")
    elif action == "del":
        posts.pop(pid, None)
        query.edit_message_text(f"❌ پست {pid} حذف شد.")

# 📋 لیست پست‌ها
def list_posts(update: Update, context: CallbackContext):
    if not posts:
        update.message.reply_text("📭 هیچ پستی ذخیره نشده.")
        return
    msg = "🗂️ لیست پست‌ها:\n\n"
    for pid, data in posts.items():
        status = "✅ فعال" if data["active"] else "⏸ متوقف"
        msg += f"{pid} → {data['text'][:30]}... ({status}, ⏱️ {data['interval']}s)\n"
    update.message.reply_text(msg)

# تغییر بازه زمانی
def set_interval(update: Update, context: CallbackContext):
    try:
        pid = int(context.args[0])
        interval = int(context.args[1])
    except:
        update.message.reply_text("⚠️ دستور صحیح: /interval [id] [زمان به ثانیه]")
        return

    if pid not in posts:
        update.message.reply_text("⚠️ پست پیدا نشد.")
        return

    posts[pid]["interval"] = interval
    update.message.reply_text(f"⏱️ بازه زمانی پست {pid} روی {interval} ثانیه تنظیم شد.")

# راهنما
def help_cmd(update: Update, context: CallbackContext):
    update.message.reply_text("""📖 راهنما:
/list → لیست پست‌ها 🗂️
/interval [id] [sec] → تغییر زمان‌بندی ⏱️
/help → راهنما ℹ️
پست جدید → متن یا عکس رو مستقیم بفرست 📩""")

# ▶️ اجرای اصلی
def main():
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("list", list_posts))
    dp.add_handler(CommandHandler("interval", set_interval))
    dp.add_handler(CommandHandler("help", help_cmd))
    dp.add_handler(CallbackQueryHandler(button))
    dp.add_handler(MessageHandler(Filters.text | Filters.photo, add_post))

    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
