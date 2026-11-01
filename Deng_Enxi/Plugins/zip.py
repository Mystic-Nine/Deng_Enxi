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

    await message.reply_text(
        f"Zip mode activated! Total items in queue: {len(zip_sessions[user_id])}.\n\n"
        "Send files to add them to your zip queue. Once finished, send /done to create archive."
    )

__module__ = "Zip"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖹𝗂𝗉
───────────────────────

 ✧ /zip : 𝖠𝖼𝗍𝗂𝗏𝖺𝗍𝖾 𝖹𝗂𝗉 𝖬𝗈𝖽𝖾 𝖮𝗋 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖥𝗂𝗅𝖾 𝖳𝗈 𝖠𝖽𝖽 𝖳𝗈 𝖹𝗂𝗉 𝖰𝗎𝖾𝗎𝖾.
 ✧ /done : 𝖯𝗋𝗈𝖼𝖾𝗌𝗌 𝖳𝗁𝖾 𝖰𝗎𝖾𝗎𝖾𝖽 𝖥𝗂𝗅𝖾𝗌 𝖥𝗈𝗋 𝖹𝗂𝗉𝗉𝗂𝗇𝗀.

❐ 𝖭𝗈𝗍𝖾 : 𝖢𝗈𝗆𝗉𝗋𝖾𝗌𝗌 𝖬𝗎𝗅𝗍𝗂𝗉𝗅𝖾 𝖥𝗂𝗅𝖾𝗌 𝖨𝗇𝗍𝗈 𝖠 𝖲𝗂𝗇𝗀𝗅𝖾 𝖹𝗂𝗉 𝖠𝗋𝖼𝗁𝗂𝗏𝖾.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
