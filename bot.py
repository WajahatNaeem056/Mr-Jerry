import os, re, logging
from telegram.ext import (ApplicationBuilder, CommandHandler,
                          MessageHandler, filters)

logging.basicConfig(level=logging.INFO)
ADMINS = [int(x) for x in os.environ.get("ADMIN_ID", "0").split(",") if x.strip()]

async def start(update, context):
    await update.message.reply_text("Salam! Apna message likho, jawab jald milega.")

async def myid(update, context):
    await update.message.reply_text(f"Aapka ID: {update.effective_user.id}")

async def from_user(update, context):
    m = update.message
    u = m.from_user
    for admin in ADMINS:
        try:
            head = await context.bot.send_message(
                admin, f"👤 {u.full_name} (@{u.username or '-'})\nid:{u.id}")
            copy = await m.copy(admin, reply_to_message_id=head.message_id)
            context.bot_data[(admin, copy.message_id)] = u.id
        except Exception as e:
            logging.warning("admin %s ko nahi bhej paya: %s", admin, e)

async def from_admin(update, context):
    m = update.message
    r = m.reply_to_message
    if not r:
        await m.reply_text("Jawab dene ke liye user ke message par Reply karo.")
        return
    uid = context.bot_data.get((m.chat_id, r.message_id))
    if not uid:
        for msg in (r, r.reply_to_message):
            t = (msg.text or "") if msg else ""
            f = re.search(r"id:(\d+)", t)
            if f:
                uid = int(f.group(1))
                break
    if not uid:
        await m.reply_text("User nahi mila. Header (id:...) wale message par reply karo.")
        return
    await m.copy(uid)

app = ApplicationBuilder().token(os.environ["BOT_TOKEN"]).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("id", myid))
app.add_handler(MessageHandler(
    filters.ChatType.PRIVATE & ~filters.COMMAND & ~filters.User(ADMINS), from_user))
app.add_handler(MessageHandler(
    filters.ChatType.PRIVATE & ~filters.COMMAND & filters.User(ADMINS), from_admin))
app.run_polling()
