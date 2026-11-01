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
                f"File added to merge queue. Total items in queue: {len(user_sessions[user_id])}. Send /done to start merging."
            )
            return

    await message.reply_text(
        f"Merge mode activated! Total items in queue: {len(user_sessions[user_id])}.\n\n"
        "Send files to add them to your queue. Once finished, send /done to start merging."
    )

__module__ = "Marge"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖬𝖺𝗋𝗀𝖾
───────────────────────

 ✧ /marge : 𝖠𝖼𝗍𝗂𝗏𝖺𝗍𝖾 𝖬𝖾𝗋𝗀𝖾 𝖬𝗈𝖽𝖾 𝖮𝗋 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖥𝗂𝗅𝖾 𝖳𝗈 𝖠𝖽𝖽 𝖳𝗈 𝖬𝖾𝗋𝗀𝖾 𝖰𝗎𝖾𝗎𝖾.
 ✧ /done : 𝖯𝗋𝗈𝖼𝖾𝗌𝗌 𝖳𝗁𝖾 𝖰𝗎𝖾𝗎𝖾𝖽 𝖥𝗂𝗅𝖾𝗌 𝖥𝗈𝗋 𝖬𝖾𝗋𝗀𝗂𝗇𝗀.

❐ 𝖭𝗈𝗍𝖾 : 𝖬𝖾𝗋𝗀𝖾 𝖬𝗎𝗅𝗍𝗂𝗉𝗅𝖾 𝖵𝗂𝖽𝖾𝗈 𝖥𝗂𝗅𝖾𝗌 𝖨𝗇𝗍𝗈 𝖠 𝖲𝗂𝗇𝗀𝗅𝖾 𝖵𝗂𝖽𝖾𝗈 𝖲𝖾𝗊𝗎𝖾𝗇𝖼𝖾.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
