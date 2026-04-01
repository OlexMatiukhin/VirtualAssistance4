import os
import logging
from typing import Any, Dict, Optional

import httpx
from dotenv import load_dotenv
from telegram import Update, BotCommand
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters
)
import re
import spacy
from db.db import init_db, get_or_create_user
from profile_handlers import (
    profile_command, settings_command,
    _make_set_handler
)
load_dotenv()
init_db()
Token = os.environ["TELEGRAM_BOT_TOKEN"]
API_BASE_URL = "http://localhost:8086"
WEATHER_PATH = "/api/info/weather"
CURRENCY_PATH = "/api/info/currency"
nlp = spacy.load("uk_core_news_sm")

WEATHER_KW = ["погода", "weather", "прогноз", "температура", "погоди"]
CURRENCY_KW = ["exchange", "currency", "валюта", "валют", "курс"]
CURRENCY_CODES = ["usd", "eur", "uah", "gbp", "pln", "chf", "jpy"]


def detect_intent(text: str) -> str:
    lower = text.lower()
    if any(w in lower for w in WEATHER_KW):
        return "weather"
    if any(w in lower for w in CURRENCY_KW):
        return "currency"
    return "general"

def extract_entities(text: str) -> dict:
    doc = nlp(text)
    result = {}
    for ent in doc.ents:
        if ent.label_ == "LOC" and "city" not in result:
            result["city"] = ent.text
        if ent.label_ == "GPE" and "city" not in result:
            result["city"] = ent.text

    for ent in doc.ents:
        if ent.label_ in ("MONEY", "ORG") and "currency" not in result:
            token = ent.text.upper()
            if token in [c.upper() for c in CURRENCY_CODES]:
                result["currency"] = token

    if "currency" not in result:
        for token in doc:
            if token.text.lower() in CURRENCY_CODES:
                result["currency"] = token.text.upper()
                break

    return result

if not Token:
    raise ValueError("Telegram environment variable not set")
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO)
logger = logging.getLogger(__name__)


async def format_weather(city: str, data: Dict[str, Any]) -> None:
    country = data.get("country")
    if country:
        city_label = f"{city}, {country}"
    else:
        city_label = city

    temp = data.get("temp")
    feels_like = data.get("feelsLike")
    humidity = data.get("humidity")
    speed = data.get("speed")
    description = data.get("description")
    lines = [f"🌤 Погода {city_label}"]
    if temp is None:
        return "Помилка при отриманні даних погоди."
    lines.append(f"Температура: {temp}°C")
    lines.append(f"Відчувається як: {feels_like}°C")
    lines.append(f"Вологість: {humidity}%")
    lines.append(f"Вітер: {speed} м/с")
    lines.append(f"Опис: {description}")
    if len(lines) == 1:
        lines.clear()
        lines.append("Помилка при отриманні даних погоди.")
        return lines
    return "\n".join(lines)

async def format_currency(data: Dict[str, Any], target: Optional[str] = None) -> str:

    base = (data.get("base_code") or "").upper()
    rates = data.get("conversion_rates") or {}
    logger.info("base: %s", base)
    logger.info("rates: %s", rates)
    if not base or not isinstance(rates, dict):
        return f"Помилка при отриманні даних"
    if target:
        t = target.upper()
        value = rates.get(t)
        if value is None:
            return f"Не занайдено cпіввідношення для валюти {t} на базі {base} "
        return  f"$ Курс валют \n {base} = {value} {t}"
    shown=[]
    lines = [f"$ Курси валют (на основі: {base})"]
    for code in rates:
        lines.append(f"{base}={rates[code]}{code}")
    return "\n".join(lines)

async def call_api(path: str, params: Dict[str, Any]):
    logger.info("Java requset: %s", path)
    url =f"{API_BASE_URL.rstrip('/')}{path}"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            logger.info(url)
            response = await client.get(url, params=params)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
            logger.exception("HTTPStatusError: %s", e)
            detail = e.response.text
            raise RuntimeError(f"Помилка API ({e.response.status_code}): {detail}")
    except httpx.RequestError as e:
        logger.exception("RequestError: %s", e)
        raise RuntimeError(f"RequestError: {e}")
    except ValueError as e:

        logger.exception("JSON parse error: %s", e)
        raise RuntimeError("Java API повернув помилкові або пошкоджені дані.")
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    uname = update.effective_user.username or update.effective_user.first_name
    get_or_create_user(uid, uname)
    text = (
        "Привіт!👋\n\n"
        "Я твій персональний асистент!\n\n"
        "Команди:\n"
        "/weather <місто>   — погода\n"
        "/currency <валюта> — курс валют\n"
        "/profile           — твій профіль\n"
        "/settings          — налаштування\n\n"
        "Або пиши просто текстом: «Погода Київ»"
    )
    await update.message.reply_text(text)
async def weather_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.info("Weather command: performs")
    if not context.args:
        await update.message.reply_text("Використання /weather <місто>: weather Kyiv")
        return
    city = " ".join(context.args).strip()
    try:
        data = await call_api(WEATHER_PATH, {"city": city})
        formated_data = await format_weather(city, data)
        await update.message.reply_text(str(formated_data))
    except Exception as e:
        logger.exception("Exception: %s", e)
        await  update.message.reply_text("Помилка при отриманні інформації про прогноз погоди.")
async def currency_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.info("Currency command performs")
    target = None
    if not context.args:
        await update.message.reply_text("Команда містить помилки.")
        await update.message.reply_text("Використання: /currency <валюта>. Приклад команди: /currency USD")
        await update.message.reply_text("Додатковий варіант викоритання: /currency <валюта> <цільова валюта>. Приклад команди: /currency USD UAH")
        return
    if len(context.args) >= 1:
        base_code = context.args[0].upper()
    if len(context.args) >= 2:
        target = context.args[1].upper()

    try:
        data = await call_api(CURRENCY_PATH, {"base": base_code})
        logger.info("Data: %s", data)
        fomatted_currency = await format_currency(data, target=target)
        await update.message.reply_text(str(fomatted_currency))
    except Exception as e:
        logger.exception("Exception: %s", e)
        await  update.message.reply_text("Помилка при отриманні інформації про курс валют.")

# def extract_city_from_text(text: str) -> str | None:
#     pattern = r"^.*?(?:погода|weather|температура|прогноз(?:\s+погоди)?)\s+(?:в\s+)?([A-Za-zА-Яа-яІіЇїЄєҐґ'`\-\s]+?)\s*[!?.,]?$"
#     matched_value = re.search(pattern, text.strip(), flags=re.IGNORECASE)
#     if matched_value:
#         city = matched_value.group(1).strip()
#         return city
#     return None
# def extract_currency_base (text: str) -> str | None:
#     pattern = f"\b[a-b]\b{3}"
#     matched_value = re.search(pattern, text.strip(), flags=re.IGNORECASE)
#     if matched_value:
#         currency = matched_value.group(1).strip()
#         return currency
#     return None
async def free_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_message or not update.effective_message.text:
        return
    uid = update.effective_user.id
    uname = update.effective_user.username or update.effective_user.first_name
    user = get_or_create_user(uid, uname)
    text = update.effective_message.text
    intent = detect_intent(text)
    entities = extract_entities(text)

    if intent == "weather":
        city = entities.get("city") or user.get("city")
        if not city:
            await update.effective_message.reply_text(
                "Зрозумів, що питаєш про погоду.\n"
                "Напиши місто або збережи його: /set_city Kyiv"
            )
            return
        try:
            data = await call_api(WEATHER_PATH, {"city": city})
            await update.message.reply_text(await format_weather(city, data))
        except Exception as e:
            logger.exception("Weather error: %s", e)
            await update.message.reply_text("Помилка при отриманні даних погоди.")
        return

    if intent == "currency":
        base = entities.get("currency") or user.get("currency") or "USD"
        try:
            data = await call_api(CURRENCY_PATH, {"base": base})
            await update.message.reply_text(await format_currency(data))
        except Exception as e:
            logger.exception("Currency error: %s", e)
            await update.message.reply_text("Помилка при отриманні курсу валют.")
        return

    await update.message.reply_text(
        "Я розумію запити про погоду та валюту.\n"
        "Спробуй: Погода Київ або Курс USD"
    )

           


def telegram_run():
    app = (
        ApplicationBuilder()
        .token(Token)
        .build()
    )
    app.add_handler(CommandHandler("start", start_command ))
    app.add_handler(CommandHandler("weather", weather_command ))
    app.add_handler(CommandHandler("currency", currency_command))
    app.add_handler(CommandHandler("profile", profile_command))
    app.add_handler(CommandHandler("settings", settings_command))
    app.add_handler(CommandHandler("set_city", _make_set_handler("city")))
    app.add_handler(CommandHandler("set_currency", _make_set_handler("currency")))
    app.add_handler(CommandHandler("set_language", _make_set_handler("language")))
    app.add_handler(CommandHandler("set_timeformat", _make_set_handler("time_format")))
    # app.add_handler(MessageHandler(
    #     filters.TEXT & ~filters.COMMAND, receive_setting_value
    # ))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, free_text_handler
    ))
    logger.info("Bot started")
    app.run_polling()
