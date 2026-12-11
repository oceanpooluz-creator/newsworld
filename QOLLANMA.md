# Telegram Yangiliklar Boti — O'rnatish qo'llanmasi

## 1-qadam: Bot tokenini olish
1. Telegram'da **@BotFather** ga yozing.
2. `/newbot` buyrug'ini yuboring va ko'rsatmalarga amal qiling (bot nomi va username so'raydi).
3. BotFather sizga shunga o'xshash token beradi:
   `123456789:AAExampleTokenHereXXXXXXXXXXXXXXXXXXX`
4. Bu tokenni saqlab qo'ying — hech kimga bermang.

## 2-qadam: Kompyuteringizga o'rnatish
```bash
# Fayllarni bitta papkaga joylashtiring, so'ng:
pip install -r requirements.txt
```

## 3-qadam: Tokenni kiritish
Terminalda (Linux/Mac):
```bash
export BOT_TOKEN="sizning_tokeningiz"
python news_bot.py
```

Windows (PowerShell):
```powershell
$env:BOT_TOKEN="sizning_tokeningiz"
python news_bot.py
```

Yoki oddiygina `news_bot.py` faylini ochib, shu qatorni toping:
```python
BOT_TOKEN = os.environ.get("BOT_TOKEN", "SIZNING_BOT_TOKENINGIZ_BU_YERGA")
```
va `"SIZNING_BOT_TOKENINGIZ_BU_YERGA"` o'rniga o'z tokeningizni yozing.

## 4-qadam: Botni sinab ko'rish
1. Botni ishga tushirgach, Telegram'da o'sha botni toping (username orqali).
2. `/start` yuboring.
3. `/news` — darhol dunyo yangiliklarini ko'rasiz.
4. `/subscribe` — har soatda avtomatik yangilik olasiz.

## Botni doimiy ishlab turishi uchun (24/7)
Kompyuteringizni o'chirsangiz, bot ham to'xtaydi. Doimiy ishlashi uchun uni
serverga joylashtirish kerak. Eng oson bepul variantlar:
- **Railway.app** yoki **Render.com** — GitHub repo orqali bir necha click bilan deploy qilish mumkin
- **PythonAnywhere** — bepul tarifida ham ishlaydi
- O'zingizning VPS serveringiz (masalan DigitalOcean, shunda `systemd` yoki
  `screen`/`tmux` yordamida botni orqa fonda ishga tushirasiz)

## Yangilik manbalarini o'zgartirish
`news_bot.py` faylidagi `RSS_FEEDS` lug'atiga istalgan RSS manba qo'shishingiz
mumkin, masalan o'zbek tilidagi manbalar:
```python
RSS_FEEDS = {
    "BBC World": "http://feeds.bbci.co.uk/news/world/rss.xml",
    "Kun.uz": "https://kun.uz/news/rss",
    "Daryo.uz": "https://daryo.uz/rss",
}
```
