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


def _escape_html(text: str) -> str:
    """Telegram HTML parse_mode uchun maxsus belgilarni ekranlaydi."""
    return html.escape(text, quote=False)


def _extract_image(entry) -> str | None:
    """RSS elementidan rasm havolasini topishga harakat qiladi."""
    media = entry.get("media_content") or entry.get("media_thumbnail")
    if media and isinstance(media, list):
        url = media[0].get("url")
        if url:
            return url

    for enc in entry.get("links", []):
        if enc.get("rel") == "enclosure" and str(enc.get("type", "")).startswith("image"):
            if enc.get("href"):
                return enc["href"]

    for enc in entry.get("enclosures", []):
        if str(enc.get("type", "")).startswith("image") and enc.get("href"):
            return enc["href"]

    return None

NEWS_PER_SOURCE = 3  # har bir manbadan nechta yangilik olish
SUBSCRIBE_INTERVAL_SECONDS = 3600  # 1 soat

# Obuna bo'lgan chat_id lar shu yerda saqlanadi (xotirada; qayta ishga
# tushganda yo'qoladi — doimiy saqlash uchun fayl yoki bazaga yozish kerak)
subscribed_chats: set[int] = set()


# ---------------------------------------------------------------------------
# YORDAMCHI FUNKSIYALAR
# ---------------------------------------------------------------------------

def fetch_world_news_items() -> list[dict]:
    """Barcha RSS manbalardan yangiliklarni ro'yxat (dict) ko'rinishida qaytaradi."""
    items = []
    for source_name, url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            entries = feed.entries[:NEWS_PER_SOURCE]
            for entry in entries:
                title = _clean_text(entry.get("title", "Sarlavha yo'q"))
                summary = _clean_text(
                    entry.get("summary", "") or entry.get("description", "")
                )
                image = _extract_image(entry)
                items.append(
                    {
                        "source": source_name,
                        "title": title,
                        "summary": summary,
                        "image": image,
                    }
                )
        except Exception as e:
            logger.warning(f"{source_name} dan yangilik olishda xatolik: {e}")

    return items


async def send_news_items(bot, chat_id: int, items: list[dict]) -> None:
    """Har bir yangilikni alohida xabar qilib, imkon bo'lsa rasm bilan yuboradi."""
    for item in items:
        title = _escape_html(item["title"])
        summary = _escape_html(item["summary"]) if item["summary"] else ""
        source = _escape_html(item["source"])

        caption = f"📰 <b>{source}</b>\n\n<b>{title}</b>"
        if summary:
            caption += f"\n\n{summary}"

        image = item.get("image")
        if image:
            try:
                await bot.send_photo(
                    chat_id=chat_id,
                    photo=image,
                    caption=caption[:1024],  # Telegram caption cheklovi
                    parse_mode="HTML",
                )
                continue
            except Exception as e:
                logger.warning(f"Rasm yuborishda xatolik, matn sifatida yuborilmoqda: {e}")

        await bot.send_message(
            chat_id=chat_id,
            text=caption,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )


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
    items = fetch_world_news_items()
    if not items:
        await update.message.reply_text(
            "Hozircha yangiliklarni olib bo'lmadi. Birozdan so'ng qayta urinib ko'ring."
        )
        return
    await send_news_items(context.bot, update.effective_chat.id, items)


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
    items = fetch_world_news_items()
    if not items:
        return
    for chat_id in list(subscribed_chats):
        try:
            await send_news_items(context.bot, chat_id, items)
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
