from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters
from db.db import get_or_create_user, get_user, update_setting
import logging
logger = logging.getLogger(__name__)
CHOOSING, SETTING_VALUE = range(2)

SETTING_LABELS ={
    "city": ("Улюблене місто", "Наприклад: Kyiv"),
    "currency": ("Валюта за замовч.", "Наприклад: USD, EUR, UAH"),
    "language": ("Мова відповіді", "uk або en"),
    "time_format": ("Формат часу", "24h або 12h")
}

async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    uname = update.effective_user.username or update.effective_user.first_name
    user = get_or_create_user(uid, uname)
    text = (
        f"👤 Твій профіль\n\n"
        f"Ім'я: {user['username']}\n"
        f"Мова: {user['language']}\n"
        f"Місто: {user['city'] or '—'}\n"
        f"Валюта: {user['currency']}\n"
        f"Формат часу: {user['time_format']}\n\n"
        f"Змінити налаштування: /settings"
    )
    await update.message.reply_text(text)
async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
 text = (
     "Налаштування\n\n"
     "Що змінити?\n\n"
     "/set_city       — улюблене місто\n"
     "/set_currency   — валюта за замовчуванням\n"
     "/set_language   — мова (uk / en)\n"
     "/set_timeformat — формат часу (24h / 12h)\n"
 )
 await update.message.reply_text(text)

def _make_set_handler(key:str):
    label, hint = SETTING_LABELS[key]
    async def handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
        uid = update.effective_user.id
        username = update.effective_user.username or update.effective_user.first_name
        get_or_create_user(uid, username)
        if context.args:
            value = "".join(context.args).strip()
            update_setting(uid, key, value)
            await update.message.reply_text(f"{label} збережено: {value}")
            return
        context.user_data["awaiting_key"] = key
        await update.message.reply_text(f"Введи{label.lower()}.\n{hint}:")
    return handler

# async def receive_setting_value(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     key = context.user_data.get("awaiting_key")
#     if not key:
#         return
#     uid = update.effective_user.id
#     value = update.message.text.strip()
#     label = SETTING_LABELS[key][0]
#     update_setting(uid, key, value)
#     context.user_data.pop("awaiting_key")
#     await update.message.reply_text(f"{label} збережено: {value}")