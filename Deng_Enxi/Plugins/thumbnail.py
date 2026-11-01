from pyrogram import Client, filters
from pyrogram.types import Message
from Deng_Enxi import app
from Deng_Enxi.Database.rename_db import rename_db
from config import Config

@app.on_message(filters.command(["set_thumb"], prefixes=Config.COMMAND_PREFIXES) & filters.private)
async def set_thumb(client: Client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.photo:
        return await message.reply_text("Please reply to a photo to set it as a thumbnail.")

    file_id = message.reply_to_message.photo.file_id
    user_id = message.from_user.id

    try:
        await rename_db.set_thumbnail(user_id, file_id)
        await message.reply_text("Thumbnail saved successfully!")
    except Exception as e:
        await message.reply_text(f"Failed to save thumbnail: {e}")

@app.on_message(filters.command(["del_thumb"], prefixes=Config.COMMAND_PREFIXES) & filters.private)
async def del_thumb(client: Client, message: Message):
    user_id = message.from_user.id

    try:
        await rename_db.set_thumbnail(user_id, None)
        await message.reply_text("Thumbnail deleted successfully!")
    except Exception as e:
        await message.reply_text(f"Failed to delete thumbnail: {e}")

__module__ = "Thumbnail"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖳𝗁𝗎𝗆𝖻𝗇𝖺𝗂𝗅
───────────────────────

 ✧ /set_thumb : 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖯𝗁𝗈𝗍𝗈 𝖳𝗈 𝖲𝖾𝗍 𝖨𝗍 𝖠𝗌 𝖠 𝖳𝗁𝗎𝗆𝖻𝗇𝖺𝗂𝗅.
 ✧ /del_thumb : 𝖣𝖾𝗅𝖾𝗍𝖾 𝖳𝗁𝖾 𝖲𝖺𝗏𝖾𝖽 𝖳𝗁𝗎𝗆𝖻𝗇𝖺𝗂𝗅.

❐ 𝖭𝗈𝗍𝖾 : 𝖲𝖾𝗍 𝖢𝗎𝗌𝗍𝗈𝗆 𝖳𝗁𝗎𝗆𝖻𝗇𝖺𝗂𝗅 𝖥𝗈𝗋 𝖸𝗈𝗎𝗋 𝖴𝗉𝗅𝗈𝖺𝖽𝗌 𝖠𝗇𝖽 𝖱𝖾𝗇𝖺𝗆𝖾𝖽 𝖥𝗂𝗅𝖾𝗌.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
