import os, re, logging
from telegram.ext import (ApplicationBuilder, CommandHandler,
                          MessageHandler, filters)

logging.basicConfig(level=logging.INFO)
ADMINS = [int(x) for x in os.environ.get("ADMIN_ID", "0").split(",") if x.strip()]
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "WajahatNaeem056").lower()

async def start(update, context):
    await update.message.reply_text("Salam! Apna message likho, jawab jald milega.")

async def myid(update, context):
    await update.message.reply_text(f"Aapka ID: {update.effective_user.id}")

async def chatid(update, context):
    await update.message.reply_text(f"Chat ID: {update.effective_chat.id}")

async def to(update, context):
    parts = update.message.text.split()
    if len(parts) < 2 or parts[1] == "off":
        context.bot_data.pop("to", None)
        await update.message.reply_text("Target band")
        return
    context.bot_data["to"] = int(parts[1])
    await update.message.reply_text("Ab aapke messages us chat mein bot ke naam se jayenge")

async def send(update, context):
    parts = update.message.text.split(maxsplit=2)
    if len(parts) < 3:
        await update.message.reply_text("Aise likho: /send ID message")
        return
    try:
        await context.bot.send_message(int(parts[1]), parts[2])
        await update.message.reply_text("Bhej diya")
    except Exception as e:
        await update.message.reply_text(f"Nahi gaya: {e}")

async def notify(context, m, head_text, target):
    for admin in ADMINS:
        try:
            head = await context.bot.send_message(admin, head_text)
            copy = await m.copy(admin, reply_to_message_id=head.message_id)
            context.bot_data[(admin, copy.message_id)] = target
        except Exception as e:
            logging.warning("admin %s ko nahi bhej paya: %s", admin, e)

async def from_user(update, context):
    m = update.message
    u = m.from_user
    head = f"👤 {u.full_name} (@{u.username or '-'})\nid:{u.id}"
    await notify(context, m, head, {"chat": u.id, "msg": None})

def is_for_admin(m):
    r = m.reply_to_message
    if r and r.from_user and r.from_user.id in ADMINS:
        return True
    text = m.text or m.caption or ""
    for e in list(m.entities or []) + list(m.caption_entities or []):
        if e.type == "text_mention" and e.user and e.user.id in ADMINS:
            return True
        if e.type == "mention" and text[e.offset:e.offset + e.length].lower() == "@" + ADMIN_USERNAME:
            return True
    return False

async def from_group(update, context):
    m = update.message
    if not is_for_admin(m):
        return
    u = m.from_user
    g = update.effective_chat
    head = (f"👥 {g.title}\n👤 {u.full_name} (@{u.username or '-'})\n"
            f"chat:{g.id} msg:{m.message_id}")
    await notify(context, m, head, {"chat": g.id, "msg": m.message_id})

def find_target(context, m):
    r = m.reply_to_message
    if not r:
        return None
    t = context.bot_data.get((m.chat_id, r.message_id))
    if t:
        return t
    for msg in (r, r.reply_to_message):
        txt = (msg.text or "") if msg else ""
        g = re.search(r"chat:(-?\d+) msg:(\d+)", txt)
        if g:
            return {"chat": int(g.group(1)), "msg": int(g.group(2))}
        f = re.search(r"id:(\d+)", txt)
        if f:
            return {"chat": int(f.group(1)), "msg": None}
    return None

async def from_admin(update, context):
    m = update.message
    if not m.reply_to_message and context.bot_data.get("to"):
        try:
            await m.copy(context.bot_data["to"])
        except Exception as e:
            await m.reply_text(f"Nahi gaya: {e}")
        return
    t = find_target(context, m)
    if not t:
        await m.reply_text("Jawab dene ke liye message par Reply karo, ya pehle /to ID chalao.")
        return
    try:
        await m.copy(t["chat"], reply_to_message_id=t["msg"])
    except Exception as e:
        await m.reply_text(f"Nahi gaya: {e}")

app = ApplicationBuilder().token(os.environ["BOT_TOKEN"]).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("id", myid))
app.add_handler(CommandHandler("chatid", chatid))
app.add_handler(CommandHandler("to", to, filters=filters.User(ADMINS)))
app.add_handler(CommandHandler("send", send, filters=filters.User(ADMINS)))
app.add_handler(MessageHandler(
    filters.ChatType.PRIVATE & ~filters.COMMAND & ~filters.User(ADMINS), from_user))
app.add_handler(MessageHandler(
    filters.ChatType.PRIVATE & ~filters.COMMAND & filters.User(ADMINS), from_admin))
app.add_handler(MessageHandler(
    filters.ChatType.GROUPS & ~filters.COMMAND & ~filters.User(ADMINS), from_group))
app.run_polling()
