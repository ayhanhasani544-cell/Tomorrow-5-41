import os
import logging
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from aiogram.dispatcher.filters import Text
from yt_dlp import YoutubeDL
from aiohttp import web

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot token
BOT_TOKEN = '8850260949:AAFi6v3p_W7jwDyDsABZZ_q9hKXSgANsbog'

# Webhook settings
WEBHOOK_HOST = os.getenv('WEBHOOK_HOST', '').strip()
WEBHOOK_PATH = f'/webhook/{BOT_TOKEN}'
WEBAPP_HOST = '0.0.0.0'
WEBAPP_PORT = int(os.getenv('PORT', 8080))

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)

# Common yt-dlp options
COMMON_OPTS = {
    'noplaylist': True,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch',
    'source_address': '0.0.0.0',
}

@dp.message_handler(commands=['start', 'help'])
async def send_welcome(message: types.Message):
    welcome_text = (
        "👋 سلام! ربات با موفقیت فعال شد.\n\n"
        "🔹 اسم آهنگ یا خواننده را بفرستید.\n"
        "🎬 برای ویدیو، اول پیام کلمه 'ویدیو' بنویسید."
    )
    await message.reply(welcome_text)

async def download_and_send(message: types.Message, query: str, is_video: bool = False):
    status_msg = await message.reply("🔍 در حال جستجو و دانلود...")
    try:
        search_query = f"ytsearch1: {query}"
        if not is_video:
            search_query += " audio"

        ydl_opts = COMMON_OPTS.copy()
        if is_video:
            ydl_opts.update({
                'format': 'best[ext=mp4]/best',
                'outtmpl': '%(id)s.mp4'
            })
        else:
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192'
                }],
                'outtmpl': '%(id)s.mp3'
            })

        # Run blocking yt-dlp in a separate thread to avoid blocking the event loop
        loop = asyncio.get_event_loop()
        def run_ytdl():
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(search_query, download=True)
                return info['entries'][0] if 'entries' in info else info

        video_info = await loop.run_in_executor(None, run_ytdl)

        file_ext = 'mp4' if is_video else 'mp3'
        file_path = f"{video_info['id']}.{file_ext}"
        title = video_info.get('title', 'Music')

        if os.path.exists(file_path):
            with open(file_path, 'rb') as f:
                if is_video:
                    await bot.send_video(message.chat.id, f, caption=f"🎬 {title}")
                else:
                    await bot.send_audio(message.chat.id, f, caption=f"🎵 {title}")
            os.remove(file_path)
            await status_msg.delete()
        else:
            await status_msg.edit_text("❌ خطا در دریافت فایل.")

    except Exception as e:
        logger.error(f"Error downloading '{query}': {e}")
        await status_msg.edit_text("❌ متاسفانه مشکلی پیش آمد.")

@dp.message_handler(content_types=['text'])
async def handle_text(message: types.Message):
    text = message.text.lower()
    is_video = text.startswith(('video', 'ویدیو'))
    query = text.replace('video', '').replace('ویدیو', '').strip() if is_video else text
    if query:
        await download_and_send(message, query, is_video)

# --- WEB SERVER FOR RENDER HEALTH CHECK ---
async def handle_root(request):
    return web.Response(text="Bot is running!")

async def start_background_server():
    app = web.Application()
    app.router.add_get('/', handle_root)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, WEBAPP_HOST, WEBAPP_PORT)
    await site.start()
    logger.info(f"Health check server started on port {WEBAPP_PORT}")

# --- MAIN EXECUTION ---
async def on_startup(dp):
    logger.info("Bot starting up...")
    asyncio.ensure_future(start_background_server())

    if WEBHOOK_HOST:
        webhook_url = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"
        await bot.set_webhook(webhook_url)
        logger.info(f"Webhook set to: {webhook_url}")
    else:
        logger.warning("WEBHOOK_HOST not set. Using Long Polling mode.")
        await bot.delete_webhook()

if __name__ == '__main__':
    if WEBHOOK_HOST:
        executor.start_webhook(
            dispatcher=dp,
            webhook_path=WEBHOOK_PATH,
            on_startup=on_startup,
            host=WEBAPP_HOST,
            port=WEBAPP_PORT,
        )
    else:
        executor.start_polling(dp, on_startup=on_startup, skip_updates=True)
