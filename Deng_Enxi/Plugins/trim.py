from pyrogram import Client, filters
from pyrogram.types import Message
from Deng_Enxi import app
from config import Config
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram
from Deng_Enxi.Functions.task_queue import task_queue
import os
import time
import asyncio
import re

@app.on_message(filters.command(["trim"], prefixes=Config.COMMAND_PREFIXES) & filters.private)
async def trim_video(client: Client, message: Message):
    args = message.text.split()[1:] if message.text else []

    media_msg = None

    if message.reply_to_message:
        reply = message.reply_to_message
        if reply.video or reply.document or reply.animation:
            media_msg = reply

    if not media_msg:
        return await message.reply_text("Please reply to a video message with /trim [start_time] [end_time].\nFormat: HH:MM:SS or seconds.")

    if len(args) != 2:
        return await message.reply_text("Usage: Reply to a video with /trim [start_time] [end_time]\nExample: /trim 00:00:10 00:00:20 or /trim 10 20")

    start_time_str = args[0]
    end_time_str = args[1]

    if not (re.match(r"^\d{2}:\d{2}:\d{2}$", start_time_str) or start_time_str.isdigit()):
         return await message.reply_text("Invalid start time format. Use HH:MM:SS or seconds.")
    if not (re.match(r"^\d{2}:\d{2}:\d{2}$", end_time_str) or end_time_str.isdigit()):
         return await message.reply_text("Invalid end time format. Use HH:MM:SS or seconds.")

    sts = await message.reply_text("Downloading video...")
    file_path = None
    output_path = None

    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task("Trim Video", user_id, user_name, sts):
        try:
            c_time = time.time()
            file_path = await media_msg.download(
                progress=progress_for_pyrogram,
                progress_args=("Downloading", sts, c_time, "Trim")
            )

            if not file_path or not os.path.exists(file_path):
                return await sts.edit_text("Failed to download video.")

            output_path = f"trimmed_{int(time.time())}.mp4"

            await sts.edit_text(f"Trimming video from {start_time_str} to {end_time_str}...")

            cmd = ['ffmpeg', '-y', '-i', file_path, '-ss', start_time_str, '-to', end_time_str, '-c', 'copy', output_path]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                return await sts.edit_text("Trimming failed. Check time format.")

            await sts.edit_text("Uploading trimmed video...")

            u_time = time.time()
            caption = f"Trimmed from {start_time_str} to {end_time_str}"
            file_size = os.path.getsize(output_path)

            from Deng_Enxi.Functions.gdrive import is_gdrive_configured, upload_to_gdrive
            if file_size >= 2 * 1024 * 1024 * 1024 and await is_gdrive_configured(user_id):
                gdrive_url = await upload_to_gdrive(output_path, user_id, sts, u_time)
                await message.reply_text(f"📁 **Trimmed Video Uploaded to Google Drive:**\n{gdrive_url}")
                await sts.delete()
                return

            from Deng_Enxi.Functions.splitter import split_file_if_needed
            parts = await split_file_if_needed(output_path)
            is_split = len(parts) > 1

            from Deng_Enxi.Database.rename_db import rename_db
            rexbots = rename_db
            user_settings = await rexbots.get_user_settings(user_id)
            send_as_setting = user_settings.get("send_as", "Document").lower() if user_settings else "document"

            for part_idx, part_path in enumerate(parts, 1):
                p_caption = f"{caption}\n\n**Part {part_idx}/{len(parts)}**" if is_split else caption
                if send_as_setting == "document":
                    await message.reply_document(
                        document=part_path,
                        caption=p_caption,
                        progress=progress_for_pyrogram,
                        progress_args=("Uploading", sts, u_time, "Trim")
                    )
                else:
                    await message.reply_video(
                        video=part_path,
                        caption=p_caption,
                        progress=progress_for_pyrogram,
                        progress_args=("Uploading", sts, u_time, "Trim")
                    )

                if is_split and part_path != output_path and os.path.exists(part_path):
                    try:
                        os.remove(part_path)
                    except Exception:
                        pass
            await sts.delete()

        except Exception as e:
            await sts.edit_text(f"Error: {e}")
        finally:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
            if output_path and os.path.exists(output_path):
                os.remove(output_path)

__module__ = "Trim"
__help__ = """**Trim Command**

- `/trim [start_time] [end_time]`: Reply to a video to trim it. Format time as HH:MM:SS or seconds (e.g., /trim 00:00:10 00:00:20 or /trim 10 20).
"""
