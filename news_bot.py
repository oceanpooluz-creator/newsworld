"""
Dunyo yangiliklarini yuboradigan Telegram bot.

Ishlatish:
    1. pip install -r requirements.txt
    2. .env faylida yoki muhit o'zgaruvchisida BOT_TOKEN ni kiriting
    3. python news_bot.py

Buyruqlar:
    /start   - botni ishga tushirish, salomlashish
    /news    - hozir eng so'nggi dunyo yangiliklarini olish
    /subscribe   - har soatda avtomatik yangiliklar yuborishni yoqish
    /unsubscribe - avtomatik yuborishni o'chirish
"""

import html
import logging
import os
import re
import feedparser
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# SOZLAMALAR
# ---------------------------------------------------------------------------

BOT_TOKEN = os.environ.get("BOT_TOKEN", "SIZNING_BOT_TOKENINGIZ_BU_YERGA")

# O'zbek tilidagi ishonchli yangilik manbalari (dunyo bo'limi ham bor)
RSS_FEEDS = {
    "Kun.uz": "https://kun.uz/news/rss",
    "Gazeta.uz": "https://www.gazeta.uz/uz/rss/",
    "UzA": "https://uza.uz/uz/rss",
}

SUMMARY_MAX_CHARS = 280  # har bir yangilik matnining maksimal uzunligi


def _clean_text(raw: str) -> str:
    """HTML teglarini va ortiqcha bo'shliqlarni olib tashlab, oddiy matn qaytaradi."""
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)  # HTML teglarini olib tashlash
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > SUMMARY_MAX_CHARS:
        text = text[:SUMMARY_MAX_CHARS].rsplit(" ", 1)[0] + "..."
    return text

NEWS_PER_SOURCE = 3  # har bir manbadan nechta yangilik olish
SUBSCRIBE_INTERVAL_SECONDS = 3600  # 1 soat

# Obuna bo'lgan chat_id lar shu yerda saqlanadi (xotirada; qayta ishga
# tushganda yo'qoladi — doimiy saqlash uchun fayl yoki bazaga yozish kerak)
subscribed_chats: set[int] = set()


# ---------------------------------------------------------------------------
# YORDAMCHI FUNKSIYALAR
# ---------------------------------------------------------------------------

def fetch_world_news() -> str:
    """Barcha RSS manbalardan yangiliklarni yig'ib, bitta matn qilib qaytaradi."""
    lines = []
    for source_name, url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            entries = feed.entries[:NEWS_PER_SOURCE]
            if not entries:
                continue
            lines.append(f"\n📰 {source_name}")
            for entry in entries:
                title = _clean_text(entry.get("title", "Sarlavha yo'q"))
                summary = _clean_text(
                    entry.get("summary", "") or entry.get("description", "")
                )
                if summary:
                    lines.append(f"• {title}\n  {summary}")
                else:
                    lines.append(f"• {title}")
        except Exception as e:
            logger.warning(f"{source_name} dan yangilik olishda xatolik: {e}")

    if not lines:
        return "Hozircha yangiliklarni olib bo'lmadi. Birozdan so'ng qayta urinib ko'ring."

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# BUYRUQ ISHLOVCHILARI (HANDLERS)
# ---------------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Salom! 👋 Men dunyo yangiliklarini topib beruvchi botman.\n\n"
        "/news - hozirgi eng so'nggi yangiliklar\n"
        "/subscribe - har soatda avtomatik yangilik olish\n"
        "/unsubscribe - avtomatik yuborishni to'xtatish"
    )


async def news(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("Yangiliklar izlanmoqda... ⏳")
    text = fetch_world_news()
    await update.message.reply_text(text, disable_web_page_preview=True)


async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    subscribed_chats.add(chat_id)
    await update.message.reply_text(
        f"✅ Obuna bo'ldingiz! Endi har {SUBSCRIBE_INTERVAL_SECONDS // 60} daqiqada "
        "yangiliklar avtomatik yuboriladi."
    )


async def unsubscribe(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    subscribed_chats.discard(chat_id)
    await update.message.reply_text("❌ Obuna bekor qilindi.")


async def send_scheduled_news(context: ContextTypes.DEFAULT_TYPE) -> None:
    """JobQueue tomonidan davriy chaqiriladigan funksiya."""
    if not subscribed_chats:
        return
    text = fetch_world_news()
    for chat_id in list(subscribed_chats):
        try:
            await context.bot.send_message(
                chat_id=chat_id,
                text=text,
                disable_web_page_preview=True,
            )
        except Exception as e:
            logger.warning(f"{chat_id} ga yuborishda xatolik: {e}")


# ---------------------------------------------------------------------------
# ASOSIY FUNKSIYA
# ---------------------------------------------------------------------------

def main() -> None:
    if BOT_TOKEN == "SIZNING_BOT_TOKENINGIZ_BU_YERGA":
        raise SystemExit(
            "Iltimos, BOT_TOKEN ni muhit o'zgaruvchisi sifatida kiriting yoki "
            "news_bot.py faylida BOT_TOKEN qiymatini o'zgartiring."
        )

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("news", news))
    application.add_handler(CommandHandler("subscribe", subscribe))
    application.add_handler(CommandHandler("unsubscribe", unsubscribe))

    # Har soatda avtomatik yangilik yuborish uchun job
    job_queue = application.job_queue
    job_queue.run_repeating(send_scheduled_news, interval=SUBSCRIBE_INTERVAL_SECONDS, first=10)

    logger.info("Bot ishga tushdi...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
