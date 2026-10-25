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
__help__ = """**Thumbnail Commands**

- `/set_thumb`: Reply to a photo to set it as a thumbnail.
- `/del_thumb`: Delete the saved thumbnail.
"""
