import os
import re
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config

user_sessions = {}

@app.on_message(filters.command(["marge"], prefixes=config.COMMAND_PREFIXES))
async def marge_cmd(client: Client, message: Message):
    user_id = message.from_user.id

    if user_id not in user_sessions:
        user_sessions[user_id] = []

    reply = message.reply_to_message
    if reply:
        media = reply.document or reply.video or reply.audio or reply.photo
        if media:
            user_sessions[user_id].append({"type": "media", "message": reply})
            await message.reply_text(
                f"File added to merge queue. Total items in queue: {len(user_sessions[user_id])}. Send /done to start downloading and merging."
            )
            return

        if reply.text:
            url_match = re.search(r'(https?://[^\s]+)', reply.text)
            if url_match:
                user_sessions[user_id].append({"type": "link", "url": url_match.group(1)})
                await message.reply_text(
                    f"Link added to merge queue. Total items in queue: {len(user_sessions[user_id])}. Send /done to start downloading and merging."
                )
                return

    await message.reply_text(
        f"Merge mode activated! Total items in queue: {len(user_sessions[user_id])}.\n\n"
        "Send files or HTTP links to add them to your queue. Once finished, send /done to start downloading and merging."
    )

__module__ = "Marge"
__help__ = """**Marge Commands**

- `/marge`: Activate merge mode or reply to a file/link to add it to the merge queue.
- `/done`: Process the queued files and links for merging.
"""
