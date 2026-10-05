import os
import threading
import tempfile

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
    raise RuntimeError("BOT_TOKEN не найден")


# =========================
# WEB SERVER
# =========================

app = Flask(__name__)


@app.route("/")
def home():
    return "Music Downloader Bot is running!"


# =========================
# START
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "Привет! 🎵\n\n"
        "Отправь мне публичную ссылку на Instagram Reel."
    )


# =========================
# DOWNLOAD
# =========================

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.message is None:
        return

    if update.message.text is None:
        return

    url = update.message.text.strip()

    if "instagram.com" not in url:

        await update.message.reply_text(
            "❗ Отправь ссылку на Instagram Reel."
        )

        return

    await update.message.reply_text(
        "⏳ Получил ссылку!\n"
        "Начинаю обработку..."
    )

    temp_dir = tempfile.mkdtemp()

    try:

        output_template = os.path.join(
            temp_dir,
            "%(id)s.%(ext)s"
        )

        ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()

        options = {
            "format": "bestaudio/best",
            "outtmpl": output_template,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "ffmpeg_location": ffmpeg_path,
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
                    "AppleWebKit/537.36 "
                    "(KHTML, like Gecko) "
                    "Chrome/140.0.0.0 Safari/537.36"
                ),
                "Referer": "https://www.instagram.com/",
            },
        }

        with yt_dlp.YoutubeDL(options) as downloader:

            info = downloader.extract_info(
                url,
                download=True
            )

        mp3_files = []

        for filename in os.listdir(temp_dir):

            if filename.lower().endswith(".mp3"):

                mp3_files.append(filename)

        if len(mp3_files) == 0:

            raise Exception("MP3 файл не найден")

        mp3_path = os.path.join(
            temp_dir,
            mp3_files[0]
        )

        file_size = os.path.getsize(mp3_path)

        if file_size > 48 * 1024 * 1024:

            await update.message.reply_text(
                "❌ Файл слишком большой для Telegram."
            )

            return

        title = info.get(
            "title",
            "Instagram Audio"
        )

        with open(mp3_path, "rb") as audio:

            await update.message.reply_audio(
                audio=audio,
                title=title[:64],
                performer="Instagram",
                caption="🎵 Готово!"
            )

    except yt_dlp.utils.DownloadError as error:

        print(
            "YT-DLP ERROR:",
            str(error)
        )

        error_text = str(error)

        if "429" in error_text:

            await update.message.reply_text(
                "❌ Instagram временно ограничил запросы.\n\n"
                "Попробуй немного позже."
            )

        else:

            await update.message.reply_text(
                "❌ Не удалось скачать аудио.\n\n"
                "Попробуй другую публичную ссылку."
            )

    except Exception as error:

        print(
            "ERROR:",
            repr(error)
        )

        await update.message.reply_text(
            "❌ Произошла ошибка при обработке ссылки."
        )


# =========================
# BOT
# =========================

def run_bot():

    bot = (
        Application.builder()
        .token(TOKEN)
        .build()
    )

    bot.add_handler(
        CommandHandler(
            "start",
            start
        )
    )

    bot.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message
        )
    )

    print("Telegram bot started!")

    bot.run_polling(
        stop_signals=None
    )


# =========================
# MAIN
# =========================

if __name__ == "__main__":

    thread = threading.Thread(
        target=run_bot,
        daemon=True
    )

    thread.start()

    port = int(
        os.environ.get(
            "PORT",
            "10000"
        )
    )

    print(
        "Web server starting on port",
        port
    )

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False,
        use_reloader=False
    )
