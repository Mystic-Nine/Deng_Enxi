import os
import logging
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from Deng_Enxi import app
from Deng_Enxi.Database.rename_db import rename_db
rexbots = rename_db

logger = logging.getLogger(__name__)

# Dictionary to track state for users configuring dev options
dev_states = {}

__module__ = "Dev Settings"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖣𝖾𝗏 𝖲𝖾𝗍𝗍𝗂𝗇𝗀𝗌
───────────────────────

 ✧ /dev : 𝖬𝖺𝗇𝖺𝗀𝖾 𝖳𝗈𝗄𝖾𝗇 𝖯𝗂𝖼𝗄𝗅𝖾 𝖠𝗇𝖽 𝖦𝗈𝗈𝗀𝗅𝖾 𝖣𝗋𝗂𝗏𝖾 𝖨𝖣 𝖢𝗈𝗇𝖿𝗂𝗀𝗎𝗋𝖺𝗍𝗂𝗈𝗇.

❐ 𝖭𝗈𝗍𝖾 : 𝖣𝖾𝗏𝖾𝗅𝗈𝗉𝖾𝗋 𝖢𝗈𝗆𝗆𝖺𝗇𝖽𝗌 𝖥𝗈𝗋 𝖬𝖺𝗇𝖺𝗀𝗂𝗇𝗀 𝖡𝗈𝗍 𝖲𝗍𝗈𝗋𝖺𝗀𝖾 𝖠𝗇𝖽 𝖳𝗈𝗄𝖾𝗇𝗌.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""

@app.on_message(filters.private & filters.command("dev"))
async def dev_command(client: Client, message: Message):
    user_id = message.from_user.id

    token_status = "Configured ✅" if (os.path.exists("token.pickle") or await rexbots.get_token_pickle()) else "Not Set ❌"
    gdrive_id = await rexbots.get_gdrive_id(user_id)
    gdrive_status = f"`{gdrive_id}`" if gdrive_id else "Not Set ❌"

    text = (
        "**🛠 Dev Configuration Panel**\n\n"
        f"• **Token Pickle:** {token_status}\n"
        f"• **Google Drive ID:** {gdrive_status}\n\n"
        "Click a button below to configure your settings:"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔑 Token Pickle", callback_data="dev_add_token_pickle"),
            InlineKeyboardButton("📁 Gdrive ID", callback_data="dev_add_gdrive_id")
        ],
        [
            InlineKeyboardButton("❌ Close", callback_data="delete")
        ]
    ])

    await message.reply_text(text, reply_markup=keyboard)


@app.on_callback_query(filters.regex("^dev_add_token_pickle$"))
async def dev_token_pickle_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    dev_states[user_id] = "waiting_token_pickle"

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Cancel", callback_data="dev_cancel")]
    ])

    await callback_query.message.edit_text(
        "📥 **Please send your `token.pickle` file now as a document.**",
        reply_markup=keyboard
    )
    await callback_query.answer()


@app.on_callback_query(filters.regex("^dev_add_gdrive_id$"))
async def dev_gdrive_id_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    dev_states[user_id] = "waiting_gdrive_id"

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Cancel", callback_data="dev_cancel")]
    ])

    await callback_query.message.edit_text(
        "📥 **Please send your Google Drive Folder ID now.**\n\nExample: `1a2b3c4d5e6f7g8h9i0j`",
        reply_markup=keyboard
    )
    await callback_query.answer()


@app.on_callback_query(filters.regex("^dev_cancel$"))
async def dev_cancel_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    dev_states.pop(user_id, None)
    await callback_query.message.edit_text("❌ Configuration action cancelled.")
    await callback_query.answer("Cancelled")


@app.on_message(filters.private & filters.document, group=1)
async def handle_dev_document(client: Client, message: Message):
    user_id = message.from_user.id
    if dev_states.get(user_id) == "waiting_token_pickle":
        dev_states.pop(user_id, None)
        status_msg = await message.reply_text("⏳ Downloading `token.pickle`...")
        try:
            download_path = await client.download_media(message, file_name="token.pickle")
            with open(download_path, "rb") as f:
                token_bytes = f.read()
            await rexbots.set_token_pickle(token_bytes)
            await status_msg.edit("✅ **`token.pickle` file uploaded and saved successfully!**")
        except Exception as e:
            logger.error(f"Error saving token.pickle: {e}")
            await status_msg.edit(f"❌ **Failed to save token.pickle:** {e}")


@app.on_message(filters.private & filters.text & ~filters.regex(r"^[/\.!&#%$]"), group=1)
async def handle_dev_text(client: Client, message: Message):
    user_id = message.from_user.id
    if dev_states.get(user_id) == "waiting_gdrive_id":
        dev_states.pop(user_id, None)
        gdrive_id = message.text.strip()
        await rexbots.set_gdrive_id(user_id, gdrive_id)
        await message.reply_text(
            f"✅ **Google Drive ID updated successfully!**\n\n"
            f"**Saved Gdrive ID:** `{gdrive_id}`"
        )
