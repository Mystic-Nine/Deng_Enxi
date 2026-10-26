from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from pyrogram.enums import ChatAction, ChatMemberStatus
from pyrogram.errors import UserNotParticipant
from datetime import datetime, timedelta
from Deng_Enxi.Database.rename_db import rename_db
rexbots = rename_db
import logging
from functools import wraps
from config import Config
from Deng_Enxi import app
import asyncio

logger = logging.getLogger(__name__)
ADMIN_URL = getattr(Config, "SUPPORT_CHAT_LINK", "https://t.me/Rare_Bots_Support")
chat_data_cache = {}

def check_ban(func):
    @wraps(func)
    async def wrapper(client, message, *args, **kwargs):
        user_id = message.from_user.id
        user = await rexbots.col.find_one({"_id": user_id})
        if user and user.get("ban_status", {}).get("is_banned", False):
            keyboard = InlineKeyboardMarkup(
                [[InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ ʜᴇʀᴇ...!!", url=ADMIN_URL)]]
            )
            return await message.reply_text(
                "Wᴛғ ʏᴏᴜ ᴀʀᴇ ʙᴀɴɴᴇᴅ ғʀᴏᴍ ᴜsɪɴɢ ᴍᴇ ʙʏ ᴏᴜʀ ᴀᴅᴍɪɴ/ᴏᴡɴᴇʀ . Iғ ʏᴏᴜ ᴛʜɪɴᴋs ɪᴛ's ᴍɪsᴛᴀᴋᴇ ᴄʟɪᴄᴋ ᴏɴ **ᴄᴏɴᴛᴀᴄᴛ ʜᴇʀᴇ...!!**",
                reply_markup=keyboard
            )
        return await func(client, message, *args, **kwargs)
    return wrapper
import re

def parse_telegram_range_link(text):
    text = text.strip()
    match_c = re.search(r'(?:https?://)?t\.me/c/(\d+)/(\d+)(?:-(\d+))?', text)
    if match_c:
        channel_id = int(f"-100{match_c.group(1)}")
        start_id = int(match_c.group(2))
        end_id = int(match_c.group(3)) if match_c.group(3) else start_id
        if start_id > end_id:
            start_id, end_id = end_id, start_id
        return channel_id, start_id, end_id

    match_public = re.search(r'(?:https?://)?t\.me/([^/\s]+)/(\d+)(?:-(\d+))?', text)
    if match_public:
        channel_username = match_public.group(1)
        start_id = int(match_public.group(2))
        end_id = int(match_public.group(3)) if match_public.group(3) else start_id
        if start_id > end_id:
            start_id, end_id = end_id, start_id
        return channel_username, start_id, end_id

    return None, None, None

@app.on_message(filters.private & filters.command(["format", "setformat"]))
async def format_command(client, message):
    user_id = message.from_user.id
    command_parts = message.text.split(maxsplit=1)
    if len(command_parts) < 2 or not command_parts[1].strip():
        current_template = await rexbots.get_format_template(user_id)
        current_str = f"`{current_template}`" if current_template else "Not Set"
        await message.reply_text(
            f"**Auto Rename Format Settings**\n\n"
            f"**Current Format:** {current_str}\n\n"
            "To set a new format, send: `/format <template>`\n"
            "**Example format:** `/format MyMovie S01E[episode] [quality]`"
        )
        return

    format_template = command_parts[1].strip()
    await rexbots.set_format_template(user_id, format_template)

    await message.reply_text(
        f"**🌟 Fantastic! Your auto-rename format template has been saved.**\n\n"
        f"**Your saved template:** `{format_template}`\n\n"
        "📩 Simply send the file(s) or use `/autorename t.me/test/20-30` to rename files!✨"
    )

@app.on_message(filters.private & filters.command("autorename"))
async def auto_rename_command(client, message):
    user_id = message.from_user.id
    command_parts = message.text.split(maxsplit=1)

    if len(command_parts) < 2 or not command_parts[1].strip():
        current_template = await rexbots.get_format_template(user_id)
        current_str = f"`{current_template}`" if current_template else "Not Set"
        await message.reply_text(
            f"**Auto Rename Command Usage:**\n\n"
            f"• **Current Format:** {current_str}\n"
            "• **Set Format:** `/format <template>`\n"
            "• **Batch Autorename Range:** `/autorename t.me/channel/20-30`\n"
        )
        return

    arg_text = command_parts[1].strip()
    channel_chat, start_id, end_id = parse_telegram_range_link(arg_text)

    if channel_chat is not None:
        format_template = await rexbots.get_format_template(user_id)
        if not format_template:
            await message.reply_text(
                "❌ **No Auto Rename Format Set!**\n\n"
                "Please set a format first using `/format <template>` before running batch autorename."
            )
            return

        status_msg = await message.reply_text(
            f"🔎 Fetching messages from `{arg_text}` (IDs {start_id} to {end_id})..."
        )

        try:
            msg_ids = list(range(start_id, end_id + 1))
            fetched_messages = []
            chunk_size = 200
            for i in range(0, len(msg_ids), chunk_size):
                chunk = msg_ids[i:i + chunk_size]
                msgs = await client.get_messages(channel_chat, chunk)
                if isinstance(msgs, list):
                    fetched_messages.extend(msgs)
                elif msgs:
                    fetched_messages.append(msgs)

            media_messages = [
                m for m in fetched_messages
                if m and (m.document or m.video or m.audio)
            ]

            if not media_messages:
                await status_msg.edit(
                    f"❌ No valid media messages (documents/videos/audios) found in range {start_id}-{end_id}."
                )
                return

            total_count = len(media_messages)
            await status_msg.edit(
                f"🚀 Found **{total_count}** media file(s). Starting auto-renaming..."
            )

            from Deng_Enxi.Plugins.file_rename import process_single_file_rename

            for idx, media_msg in enumerate(media_messages, 1):
                cur_msg = await message.reply_text(
                    f"Processing file {idx}/{total_count}..."
                )
                try:
                    await process_single_file_rename(
                        client=client,
                        user_id=user_id,
                        message=media_msg,
                        target_chat_id=message.chat.id,
                        current_count=idx,
                        total_count=total_count,
                        mode="Autorename",
                        status_msg=cur_msg
                    )
                except Exception as e:
                    logger.error(f"Error processing message {media_msg.id}: {e}")

            await status_msg.edit(f"✅ **Batch Autorename completed for {total_count} file(s)!**")

        except Exception as e:
            logger.error(f"Error in batch autorename: {e}")
            await status_msg.edit(f"❌ **Error in batch autorename:** {e}")
    else:
        format_template = arg_text
        await rexbots.set_format_template(user_id, format_template)
        await message.reply_text(
            f"**🌟 Fantastic! Your auto-rename format template has been saved.**\n\n"
            f"**Your saved template:** `{format_template}`\n\n"
            "📩 Simply send the file(s) or use `/autorename t.me/test/20-30` to rename files!✨"
        )

@app.on_message(filters.private & filters.command(["set_media", "setmedia"]))
async def set_media_command(client, message):
    # Define inline keyboard buttons for media type selection
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📄 Document", callback_data="setmedia_document")],
        [InlineKeyboardButton("🎥 Video", callback_data="setmedia_video")],
        [InlineKeyboardButton("🎵 Audio", callback_data="setmedia_audio")]
    ])

    # Send a message with the inline buttons
    await message.reply_text(
        "**Please select the media type you want to set:**",
        reply_markup=keyboard
    )
@app.on_callback_query(filters.regex("^setmedia_"))
async def handle_media_selection(client, callback_query):
    user_id = callback_query.from_user.id
    media_type = callback_query.data.split("_", 1)[1]  # Extract media type from callback data

    # Save the preferred media type in the database
    await rexbots.set_media_preference(user_id, media_type)





    # Acknowledge the callback and send confirmation
    await callback_query.answer(f"Media preference set to: {media_type} ✅")
    await callback_query.message.edit_text(f"**Media preference set to:** {media_type} ✅")

__module__ = "Auto Rename"
__help__ = """**Auto Rename Commands**

- `/autorename`: Auto rename your files.
- `/metadata`: Commands to turn on off metadata.
"""
