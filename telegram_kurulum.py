"""
TELEGRAM KURULUM YARDIMCISI — bir kez çalıştırılır.

Bota Telegram'dan herhangi bir mesaj attıktan sonra bunu çalıştır:
    .venv/bin/python telegram_kurulum.py
Sana ait "chat id" numarasını bulur, .env dosyasına yazar ve bir deneme mesajı yollar.
"""
import os
import sys

import requests

from radar import KOK, env_dosyasini_yukle

env_dosyasini_yukle()
token = os.environ.get("TELEGRAM_BOT_TOKEN")
if not token:
    sys.exit("Önce .env dosyasına TELEGRAM_BOT_TOKEN satırını doldur.")

r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=30).json()
if not r.get("ok"):
    sys.exit(f"Telegram token'ı kabul etmedi: {r.get('description')}")
sohbetler = {u["message"]["chat"]["id"]: u["message"]["chat"].get("first_name", "")
             for u in r["result"] if "message" in u}
if not sohbetler:
    sys.exit("Bot henüz mesaj almamış. Telegram'da botuna 'merhaba' yaz ve tekrar çalıştır.")

chat_id = list(sohbetler)[-1]
print(f"Chat id bulundu: {chat_id} ({sohbetler[chat_id]})")

env = KOK / ".env"
satirlar = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
satirlar = [s for s in satirlar if not s.startswith("TELEGRAM_CHAT_ID=")] + [f"TELEGRAM_CHAT_ID={chat_id}"]
env.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
print(".env dosyasına yazıldı.")

requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=30,
              data={"chat_id": chat_id, "text": "📡 Ankara Radar bağlandı! Çarşamba akşamları buradayım."})
print("Deneme mesajı gönderildi — Telegram'a bak.")
