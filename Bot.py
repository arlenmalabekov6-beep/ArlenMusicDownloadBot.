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
    raise RuntimeError("BOT_TOKEN \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d")


# =========================
# WEB SERVER (\u0434\u043b\u044f Render \u0438 \u0442.\u043f.)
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
        "\u041f\u0440\u0438\u0432\u0435\u0442! \U0001f3b5\n\n"
        "\u041e\u0442\u043f\u0440\u0430\u0432\u044c \u043c\u043d\u0435 \u043f\u0443\u0431\u043b\u0438\u0447\u043d\u0443\u044e \u0441\u0441\u044b\u043b\u043a\u0443 \u043d\u0430 Instagram Reel, "
        "\u0438 \u044f \u043f\u0440\u0438\u0448\u043b\u044e \u043c\u0443\u0437\u044b\u043a\u0443 \u0438\u0437 \u043d\u0435\u0433\u043e."
    )


# =========================
# DOWNLOAD
# =========================

def download_audio(url: str, temp_dir: str):
    """\u0421\u043a\u0430\u0447\u0438\u0432\u0430\u0435\u0442 \u0437\u0432\u0443\u043a \u0438 \u0432\u043e\u0437\u0432\u0440\u0430\u0449\u0430\u0435\u0442 (\u043f\u0443\u0442\u044c \u043a mp3, \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u0435)."""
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

    # \u0415\u0441\u043b\u0438 \u0435\u0441\u0442\u044c \u0444\u0430\u0439\u043b cookies.txt \u0440\u044f\u0434\u043e\u043c \u0441 \u0431\u043e\u0442\u043e\u043c, \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u0443\u0435\u043c \u0435\u0433\u043e
    if os.path.exists("cookies.txt"):
        options["cookiefile"] = "cookies.txt"

    with yt_dlp.YoutubeDL(options) as downloader:
        info = downloader.extract_info(url, download=True)

    mp3_files = [
        f for f in os.listdir(temp_dir) if f.lower().endswith(".mp3")
    ]

    if not mp3_files:
        raise Exception("MP3 \u0444\u0430\u0439\u043b \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d")

    title = info.get("title") or "Instagram Audio"
    return os.path.join(temp_dir, mp3_files[0]), title


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message is None or update.message.text is None:
        return

    url = update.message.text.strip()

    if "instagram.com" not in url:
        await update.message.reply_text("\u2757 \u041e\u0442\u043f\u0440\u0430\u0432\u044c \u0441\u0441\u044b\u043b\u043a\u0443 \u043d\u0430 Instagram Reel.")
        return

    await update.message.reply_text("\u23f3 \u041f\u043e\u043b\u0443\u0447\u0438\u043b \u0441\u0441\u044b\u043b\u043a\u0443! \u041d\u0430\u0447\u0438\u043d\u0430\u044e \u043e\u0431\u0440\u0430\u0431\u043e\u0442\u043a\u0443...")

    temp_dir = tempfile.mkdtemp()

    try:
        mp3_path, title = download_audio(url, temp_dir)

        if os.path.getsize(mp3_path) > 48 * 1024 * 1024:
            await update.message.reply_text(
                "\u274c \u0424\u0430\u0439\u043b \u0441\u043b\u0438\u0448\u043a\u043e\u043c \u0431\u043e\u043b\u044c\u0448\u043e\u0439 \u0434\u043b\u044f Telegram."
            )
            return

        with open(mp3_path, "rb") as audio:
            await update.message.reply_audio(
                audio=audio,
                title=title[:64],
                performer="Instagram",
                caption="\U0001f3b5 \u0413\u043e\u0442\u043e\u0432\u043e!",
            )

    except yt_dlp.utils.DownloadError as error:
        print("YT-DLP ERROR:", str(error))

        if "429" in str(error):
            await update.message.reply_text(
                "\u274c Instagram \u0432\u0440\u0435\u043c\u0435\u043d\u043d\u043e \u043e\u0433\u0440\u0430\u043d\u0438\u0447\u0438\u043b \u0437\u0430\u043f\u0440\u043e\u0441\u044b.\n\n"
                "\u041f\u043e\u043f\u0440\u043e\u0431\u0443\u0439 \u043d\u0435\u043c\u043d\u043e\u0433\u043e \u043f\u043e\u0437\u0436\u0435."
            )
        else:
            await update.message.reply_text(
                "\u274c \u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0441\u043a\u0430\u0447\u0430\u0442\u044c.\n"
                "\u0421\u0441\u044b\u043b\u043a\u0430 \u0434\u043e\u043b\u0436\u043d\u0430 \u0431\u044b\u0442\u044c \u043f\u0443\u0431\u043b\u0438\u0447\u043d\u043e\u0439."
            )

    except Exception as error:
        print("ERROR:", str(error))
        await update.message.reply_text("\u274c \u041f\u0440\u043e\u0438\u0437\u043e\u0448\u043b\u0430 \u043e\u0448\u0438\u0431\u043a\u0430. \u041f\u043e\u043f\u0440\u043e\u0431\u0443\u0439 \u0435\u0449\u0451 \u0440\u0430\u0437.")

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

    print("\u0411\u043e\u0442 \u0437\u0430\u043f\u0443\u0449\u0435\u043d")
    application.run_polling()


if __name__ == "__main__":
    main()