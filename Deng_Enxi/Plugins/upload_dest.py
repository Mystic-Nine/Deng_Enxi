from pyrogram import filters, Client
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from Deng_Enxi import app
from config import Config
from Deng_Enxi.Database.rename_db import rename_db
from Deng_Enxi.Database.metadata_db import metadata_db
rexbots = rename_db

@app.on_message(filters.command(["set_destination"], prefixes=Config.COMMAND_PREFIXES))
async def set_dest_cmd(client: Client, message: Message):
    user_id = message.from_user.id
    current_dest = await rexbots.get_upload_dest(user_id)

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Telegram", callback_data="dest_Telegram"),
         InlineKeyboardButton("Gofile", callback_data="dest_Gofile")]
    ])

    await message.reply_text(
        f"Choose your preferred upload destination.\n\nCurrent destination: **{current_dest}**",
        reply_markup=keyboard
    )

@app.on_callback_query(filters.regex(r"^dest_(.*)"))
async def set_dest_cb(client: Client, query: CallbackQuery):
    dest = query.matches[0].group(1)
    user_id = query.from_user.id

    await rexbots.set_upload_dest(user_id, dest)
    await query.message.edit_text(f"Upload destination has been set to **{dest}**.")
    await query.answer(f"Destination set to {dest}")

__module__ = "Destination"
__help__ = """**Upload Destination Command**

- `/set_destination`: Choose your preferred upload destination (Telegram or Gofile).
  Note: Files >4GB will automatically be uploaded to Gofile.
"""
