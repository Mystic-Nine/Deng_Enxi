import time
from pyrogram import filters, Client
from pyrogram.types import Message
from config import config
from Deng_Enxi import app, start_time
from Deng_Enxi.Database.user_db import get_user_count

@app.on_message(filters.command("status", prefixes=config.COMMAND_PREFIXES) & filters.user(config.OWNER_ID))
async def status_command(client: Client, message: Message):
    x = await message.reply_text("Fetching status... This may take a few seconds.")

    # Calculate Uptime
    current_time = time.time()
    uptime_seconds = int(current_time - start_time)
    uptime_str = time.strftime("%Hh %Mm %Ss", time.gmtime(uptime_seconds))

    # Calculate Ping
    start_ping = time.time()
    await x.edit_text("Calculating ping...")
    end_ping = time.time()
    ping = round((end_ping - start_ping) * 1000, 2)

    # Get User Count
    await x.edit_text("Fetching user count...")
    user_count = await get_user_count()

    status_text = (
        f"**📊 Bot Status 📊**\n\n"
        f"👥 **User Count:** `{user_count}`\n"
        f"⏱ **Uptime:** `{uptime_str}`\n"
        f"🏓 **Ping:** `{ping} ms`\n"
    )

    await x.edit_text(status_text)
