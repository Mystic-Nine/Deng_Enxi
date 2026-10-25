import os
import re
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config

zip_sessions = {}

@app.on_message(filters.command(["zip"], prefixes=config.COMMAND_PREFIXES))
async def zip_cmd(client: Client, message: Message):
    user_id = message.from_user.id

    if user_id not in zip_sessions:
        zip_sessions[user_id] = []

    reply = message.reply_to_message
    if reply:
        media = reply.document or reply.video or reply.audio or reply.photo
        if media:
            zip_sessions[user_id].append({"type": "media", "message": reply})
            await message.reply_text(
                f"File added to zip queue. Total items in queue: {len(zip_sessions[user_id])}. Send /done to create zip archive."
            )
            return

        if reply.text:
            url_match = re.search(r'(https?://[^\s]+)', reply.text)
            if url_match:
                zip_sessions[user_id].append({"type": "link", "url": url_match.group(1)})
                await message.reply_text(
                    f"Link added to zip queue. Total items in queue: {len(zip_sessions[user_id])}. Send /done to create zip archive."
                )
                return

    await message.reply_text(
        f"Zip mode activated! Total items in queue: {len(zip_sessions[user_id])}.\n\n"
        "Send files or HTTP links to add them to your zip queue. Once finished, send /done to create archive."
    )

__module__ = "Zip"
__help__ = """**Zip Commands**

- `/zip`: Activate zip mode or reply to a file/link to add it to the zip queue.
- `/done`: Process the queued files and links for zipping.
"""
