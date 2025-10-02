import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import logging
from typing import Dict, Any

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# Мини HTTP-сервер для Render (чтобы сервис "слушал" порт и проходил health check)
PORT = int(os.environ.get("PORT", "10000"))

class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # простой 200 OK на любые GET-запросы (например, /, /healthz)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

def _run_health_server():
    httpd = HTTPServer(("0.0.0.0", PORT), _HealthHandler)
    httpd.serve_forever()

# Запускаем HTTP-сервер в фоне до старта бота
threading.Thread(target=_run_health_server, daemon=True).start()


# === НАСТРОЙКИ ===
BOT_TOKEN = "8411737362:AAF3S0Ql9RyNBbKak3LLG9XsIi7o5WDamvc"   # в кавычках!
ADMIN_ID = 8434493635                            # твой Telegram ID (число)
LINK_COMMUNITY = "https://t.me/+P1npcr-cGwIzYTdi"                # сюда потом вставишь реальную ссылку
LINK_CHANNEL = "https://t.me/+SIY_yBmA-b1hN2Iy"                # сюда потом вставишь реальную ссылку
CONTACT_USERNAME = "GENERALTEAMLEAD3"               # сюда вставишь свой @юзер

# === ЛОГИ ===
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# === СОСТОЯНИЯ ДЛЯ АНКЕТЫ ===
ASK_LK, ASK_TURNOVER, ASK_METHODS, ASK_USERNAME = range(4)

MAIN_MENU = ReplyKeyboardMarkup(
    [
        [KeyboardButton("Подключиться на площадку")],
        [KeyboardButton("Зайти в комьюнити")],
        [KeyboardButton("Зайти в канал")],
        [KeyboardButton("Вступить в команду")],
    ],
    resize_keyboard=True,
)

WELCOME_TEXT = (
    "👋 Привет! Добро пожаловать в экосистему *Spider Team*.\n\n"
    "Мы соединяем трейдеров и тимлидов в одну систему, где есть структура, обучение и поддержка. "
    "Наша экосистема — это каналы, чаты, готовые аккаунты и понятные правила, чтобы ты мог сосредоточиться на работе и заработке.\n\n"
    "Выбери действие ниже:"
)

JOIN_TEAM_TEXT = (
    "🚀 *Spider Team — экосистема трейдеров и тимлидов*\n\n"
    "Что даём:\n"
    "• ✅ Готовые аккаунты и необходимые чаты/каналы\n"
    "• ✅ Обучение и сопровождение\n"
    "• ✅ Чёткие процессы и быстрая коммуникация\n\n"
    "От тебя — работа по регламенту; с нас — инфраструктура и поддержка. Процент — минимальный и прозрачно обсуждаем.\n\n"
    f"Если готов, напиши свой @username здесь, и мы свяжемся. Или пиши прямо: @{CONTACT_USERNAME}"
)

# === КОМАНДЫ ===
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU, parse_mode="Markdown")

async def handle_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()

    if text == "Зайти в комьюнити":
        await update.message.reply_text(f"🔗 Ссылка на чат: {LINK_COMMUNITY}")
        return ConversationHandler.END

    if text == "Зайти в канал":
        await update.message.reply_text(f"🔗 Ссылка на канал: {LINK_CHANNEL}")
        return ConversationHandler.END

    if text == "Вступить в команду":
        await update.message.reply_text(JOIN_TEAM_TEXT, parse_mode="Markdown")
        return ConversationHandler.END

    if text == "Подключиться на площадку":
        # Старт анкеты
        context.user_data.clear()
        await update.message.reply_text("Сколько у тебя ЛК (личных кабинетов) на руках?")
        return ASK_LK

    # Если что-то иное — просто показываем меню
    await update.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU, parse_mode="Markdown")
    return ConversationHandler.END

# === АНКЕТА ===
async def ask_lk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["lk"] = update.message.text.strip()
    await update.message.reply_text("Какой у тебя плюс-минус оборот в день?")
    return ASK_TURNOVER

async def ask_turnover(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["turnover"] = update.message.text.strip()
    await update.message.reply_text("Какие методы работы используешь?")
    return ASK_METHODS

async def ask_methods(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["methods"] = update.message.text.strip()
    await update.message.reply_text("Укажи свой Telegram юзер (@username):")
    return ASK_USERNAME

async def ask_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["username"] = update.message.text.strip()

    u = update.effective_user
    data: Dict[str, Any] = context.user_data

    # Сообщение админу
    admin_text = (
        "📩 Новая анкета!\n\n"
        f"👤 От: @{(u.username or 'нет_username')} (ID: {u.id})\n\n"
        f"📊 ЛК: {data.get('lk')}\n"
        f"💵 Оборот/день: {data.get('turnover')}\n"
        f"⚙️ Методы: {data.get('methods')}\n"
        f"🔗 Юзер: {data.get('username')}"
    )
    try:
        await context.bot.send_message(chat_id=ADMIN_ID, text=admin_text)
    except Exception as e:
        logger.exception("Не удалось отправить сообщение админу: %s", e)

    # Ответ пользователю
    await update.message.reply_text("✅ Спасибо! Мы скоро свяжемся с тобой.", reply_markup=MAIN_MENU)
    context.user_data.clear()
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Отменено.", reply_markup=MAIN_MENU)
    return ConversationHandler.END

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # ConversationHandler для анкеты
    conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Подключиться на площадку$"), handle_menu)],
        states={
            ASK_LK: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_lk)],
            ASK_TURNOVER: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_turnover)],
            ASK_METHODS: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_methods)],
            ASK_USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_username)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )

    # Общие хендлеры
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.Regex("^(Зайти в комьюнити|Зайти в канал|Вступить в команду)$"), handle_menu))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_menu))

    app.run_polling()

if __name__ == "__main__":
    main()

