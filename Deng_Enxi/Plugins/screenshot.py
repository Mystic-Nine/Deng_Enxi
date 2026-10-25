import os
import re
import cv2
import time
from pyrogram import filters, Client
from pyrogram.types import Message, InputMediaPhoto
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.downloader import download_http_file
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram

@app.on_message(filters.command(["ss", "screenshot"], prefixes=config.COMMAND_PREFIXES))
async def screenshot_cmd(client: Client, message: Message):
    url = None
    media_msg = None

    # 1. Check command args for link
    args = message.text.split()[1:] if message.text else []
    if args:
        url_match = re.search(r'(https?://[^\s]+)', args[0])
        if url_match:
            url = url_match.group(1)

    # 2. Check reply message
    if not url and message.reply_to_message:
        replied_message = message.reply_to_message
        if replied_message.video or replied_message.document or replied_message.animation:
            media_msg = replied_message
        elif replied_message.text:
            url_match = re.search(r'(https?://[^\s]+)', replied_message.text)
            if url_match:
                url = url_match.group(1)

    if not url and not media_msg:
        return await message.reply_text("Reply to a video/document or send/reply to an HTTP link with `/ss` or `/screenshot` to generate 10 screenshots.")

    msg = await message.reply_text("Downloading video...")

    file_path = None
    screenshots = []

    try:
        c_time = time.time()
        if media_msg:
            file_path = await client.download_media(
                media_msg,
                progress=progress_for_pyrogram,
                progress_args=("Downloading", msg, c_time, "Screenshot")
            )
        elif url:
            temp_dir = os.path.join("downloads", str(message.from_user.id))
            file_path = await download_http_file(
                url,
                dest_dir=temp_dir,
                progress=progress_for_pyrogram,
                progress_args=("Downloading", msg, c_time, "Screenshot")
            )

        if not file_path or not os.path.exists(file_path):
            return await msg.edit_text("Failed to download the video.")

        await msg.edit_text("⏳ 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝗂𝗇𝗀 𝖲𝖼𝗋𝖾𝖾𝗇𝗌𝗁𝗈𝗍... 𝖯𝗅𝖾𝖺𝗌𝖾 𝖶𝖺𝗂𝗍.")

        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            return await msg.edit_text("Failed to process the video file.")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames <= 0:
            total_frames = 100  # Fallback duration estimate

        # Calculate frame indices for 10 evenly spaced screenshots
        num_screenshots = 10
        step = max(1, total_frames // (num_screenshots + 1))
        frame_indices = [step * (i + 1) for i in range(num_screenshots)]

        for idx, frame_no in enumerate(frame_indices):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
            ret, frame = cap.read()
            if not ret:
                # Try reading sequentially if set failed
                ret, frame = cap.read()

            if ret:
                ss_path = f"ss_{message.from_user.id}_{idx + 1}.jpg"
                cv2.imwrite(ss_path, frame)
                screenshots.append(ss_path)

        cap.release()

        if not screenshots:
            return await msg.edit_text("Failed to extract frames from the video.")

        # Send as media group album if multiple photos
        media_group = [InputMediaPhoto(media=ss) for ss in screenshots]
        await message.reply_media_group(media=media_group)
        await msg.delete()

    except Exception as e:
        await msg.edit_text(f"Error: {e}")

    finally:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        for ss in screenshots:
            if ss and os.path.exists(ss):
                try:
                    os.remove(ss)
                except Exception:
                    pass

__module__ = "Screenshot"
__help__ = """**Screenshot Commands**

- `/ss` or `/screenshot`: Reply to a video/document or send/reply to an HTTP link to generate 10 screenshots.
"""
