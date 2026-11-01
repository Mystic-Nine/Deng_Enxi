from pyrogram import filters, Client
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from Deng_Enxi import app
from config import Config
from Deng_Enxi.Database.rename_db import rename_db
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
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖣𝖾𝗌𝗍𝗂𝗇𝖺𝗍𝗂𝗈𝗇
───────────────────────

 ✧ /set_destination : 𝖢𝗁𝗈𝗈𝗌𝖾 𝖸𝗈𝗎𝗋 𝖯𝗋𝖾𝖿𝖾𝗋𝗋𝖾𝖽 𝖴𝗉𝗅𝗈𝖺𝖽 𝖣𝖾𝗌𝗍𝗂𝗇𝖺𝗍𝗂𝗈𝗇 𝖳𝖾𝗅𝖾𝗀𝗋𝖺𝗆 𝖮𝗋 𝖦𝗈𝖿𝗂𝗅𝖾.

❐ 𝖭𝗈𝗍𝖾 : 𝖥𝗂𝗅𝖾𝗌 𝖫𝖺𝗋𝗀𝖾𝗋 𝖳𝗁𝖺𝗇 4𝖦𝖡 𝖶𝗂𝗅𝗅 𝖠𝗎𝗍𝗈𝗆𝖺𝗍𝗂𝖼𝖺𝗅𝗅𝗒 𝖡𝖾 𝖴𝗉𝗅𝗈𝖺𝖽𝖾𝖽 𝖳𝗈 𝖦𝗈𝖿𝗂𝗅𝖾.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
