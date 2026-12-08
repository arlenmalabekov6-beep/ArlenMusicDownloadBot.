import os
import shutil
import tempfile
import threading

from flask import Flask
from dotenv import load_dotenv

import yt_dlp
import imageio_ffmpeg

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN РЅРµ РЅР°Р№РґРµРЅ")


# =========================
# WEB SERVER (РґР»СЏ Render Рё С‚.Рї.)
# =========================

app = Flask(__name__)


@app.route("/")
def home():
    return "Music Downloader Bot is running!"


def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)


# =========================
# START
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "РџСЂРёРІРµС‚! рџЋµ\n\n"
        "РћС‚РїСЂР°РІСЊ РјРЅРµ РїСѓР±Р»РёС‡РЅСѓСЋ СЃСЃС‹Р»РєСѓ РЅР° Instagram Reel, "
        "Рё СЏ РїСЂРёС€Р»СЋ РјСѓР·С‹РєСѓ РёР· РЅРµРіРѕ."
    )


# =========================
# DOWNLOAD
# =========================

def download_audio(url: str, temp_dir: str):
    """РЎРєР°С‡РёРІР°РµС‚ Р·РІСѓРє Рё РІРѕР·РІСЂР°С‰Р°РµС‚ (РїСѓС‚СЊ Рє mp3, РЅР°Р·РІР°РЅРёРµ)."""
    options = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(temp_dir, "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "retries": 3,
        "fragment_retries": 3,
        "socket_timeout": 30,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/140.0.0.0 Safari/537.36"
            ),
            "Referer": "https://www.instagram.com/",
        },
    }

    # Р•СЃР»Рё РµСЃС‚СЊ С„Р°Р№Р» cookies.txt СЂСЏРґРѕРј СЃ Р±РѕС‚РѕРј, РёСЃРїРѕР»СЊР·СѓРµРј РµРіРѕ
    if os.path.exists("cookies.txt"):
        options["cookiefile"] = "cookies.txt"

    with yt_dlp.YoutubeDL(options) as downloader:
        info = downloader.extract_info(url, download=True)

    mp3_files = [
        f for f in os.listdir(temp_dir) if f.lower().endswith(".mp3")
    ]

    if not mp3_files:
        raise Exception("MP3 С„Р°Р№Р» РЅРµ РЅР°Р№РґРµРЅ")

    title = info.get("title") or "Instagram Audio"
    return os.path.join(temp_dir, mp3_files[0]), title


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message is None or update.message.text is None:
        return

    url = update.message.text.strip()

    if "instagram.com" not in url:
        await update.message.reply_text("вќ— РћС‚РїСЂР°РІСЊ СЃСЃС‹Р»РєСѓ РЅР° Instagram Reel.")
        return

    await update.message.reply_text("вЏі РџРѕР»СѓС‡РёР» СЃСЃС‹Р»РєСѓ! РќР°С‡РёРЅР°СЋ РѕР±СЂР°Р±РѕС‚РєСѓ...")

    temp_dir = tempfile.mkdtemp()

    try:
        mp3_path, title = download_audio(url, temp_dir)

        if os.path.getsize(mp3_path) > 48 * 1024 * 1024:
            await update.message.reply_text(
                "вќЊ Р¤Р°Р№Р» СЃР»РёС€РєРѕРј Р±РѕР»СЊС€РѕР№ РґР»СЏ Telegram."
            )
            return

        with open(mp3_path, "rb") as audio:
            await update.message.reply_audio(
                audio=audio,
                title=title[:64],
                performer="Instagram",
                caption="рџЋµ Р“РѕС‚РѕРІРѕ!",
            )

    except yt_dlp.utils.DownloadError as error:
        print("YT-DLP ERROR:", str(error))

        if "429" in str(error):
            await update.message.reply_text(
                "вќЊ Instagram РІСЂРµРјРµРЅРЅРѕ РѕРіСЂР°РЅРёС‡РёР» Р·Р°РїСЂРѕСЃС‹.\n\n"
                "РџРѕРїСЂРѕР±СѓР№ РЅРµРјРЅРѕРіРѕ РїРѕР·Р¶Рµ."
            )
        else:
            await update.message.reply_text(
                "вќЊ РќРµ СѓРґР°Р»РѕСЃСЊ СЃРєР°С‡Р°С‚СЊ.\n"
                "РЎСЃС‹Р»РєР° РґРѕР»Р¶РЅР° Р±С‹С‚СЊ РїСѓР±Р»РёС‡РЅРѕР№."
            )

    except Exception as error:
        print("ERROR:", str(error))
        await update.message.reply_text("вќЊ РџСЂРѕРёР·РѕС€Р»Р° РѕС€РёР±РєР°. РџРѕРїСЂРѕР±СѓР№ РµС‰С‘ СЂР°Р·.")

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


# =========================
# MAIN
# =========================

def main():
    threading.Thread(target=run_flask, daemon=True).start()

    application = Application.builder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    print("Р‘РѕС‚ Р·Р°РїСѓС‰РµРЅ")
    application.run_polling()


if __name__ == "__main__":
    main()