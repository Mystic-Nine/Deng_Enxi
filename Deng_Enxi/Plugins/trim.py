from pyrogram import Client, filters
from pyrogram.types import Message
from Deng_Enxi import app
from config import Config
from Deng_Enxi.Functions.downloader import download_http_file
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram
import os
import time
import asyncio
import re

@app.on_message(filters.command(["trim"], prefixes=Config.COMMAND_PREFIXES) & filters.private)
async def trim_video(client: Client, message: Message):
    args = message.text.split()[1:] if message.text else []

    url = None
    media_msg = None

    # Check for URL in command args or reply
    time_args = []
    for arg in args:
        if re.match(r'^https?://[^\s]+$', arg):
            url = arg
        else:
            time_args.append(arg)

    if not url and message.reply_to_message:
        reply = message.reply_to_message
        if reply.video or reply.document or reply.animation:
            media_msg = reply
        elif reply.text:
            url_match = re.search(r'(https?://[^\s]+)', reply.text)
            if url_match:
                url = url_match.group(1)

    if not media_msg and not url:
        return await message.reply_text("Please reply to a video/link or provide a video link with /trim [start_time] [end_time].\nFormat: HH:MM:SS or seconds.")

    if len(time_args) != 2:
        return await message.reply_text("Usage: /trim [start_time] [end_time] or /trim [url] [start_time] [end_time]\nExample: /trim 00:00:10 00:00:20 or /trim 10 20")

    start_time_str = time_args[0]
    end_time_str = time_args[1]

    # Simple validation for time format (could be more robust)
    if not (re.match(r"^\d{2}:\d{2}:\d{2}$", start_time_str) or start_time_str.isdigit()):
         return await message.reply_text("Invalid start time format. Use HH:MM:SS or seconds.")
    if not (re.match(r"^\d{2}:\d{2}:\d{2}$", end_time_str) or end_time_str.isdigit()):
         return await message.reply_text("Invalid end time format. Use HH:MM:SS or seconds.")

    sts = await message.reply_text("Downloading video...")
    file_path = None
    output_path = None

    try:
        c_time = time.time()
        if media_msg:
            file_path = await media_msg.download(
                progress=progress_for_pyrogram,
                progress_args=("Downloading", sts, c_time, "Trim")
            )
        elif url:
            temp_dir = os.path.join("downloads", str(message.from_user.id))
            file_path = await download_http_file(
                url,
                dest_dir=temp_dir,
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
            return await sts.edit_text(f"Trimming failed. Check time format.")

        await sts.edit_text("Uploading trimmed video...")

        u_time = time.time()
        caption = f"Trimmed from {start_time_str} to {end_time_str}"

        from Deng_Enxi.Functions.splitter import split_file_if_needed
        parts = await split_file_if_needed(output_path)
        is_split = len(parts) > 1

        for part_idx, part_path in enumerate(parts, 1):
            p_caption = f"{caption}\n\n**Part {part_idx}/{len(parts)}**" if is_split else caption
            if is_split:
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
