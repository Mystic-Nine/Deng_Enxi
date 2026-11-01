import os
import cv2
import time
from pyrogram import filters, Client
from pyrogram.types import Message, InputMediaPhoto
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram
from Deng_Enxi.Functions.task_queue import task_queue

@app.on_message(filters.command(["ss", "screenshot"], prefixes=config.COMMAND_PREFIXES))
async def screenshot_cmd(client: Client, message: Message):
    media_msg = None

    if message.reply_to_message:
        replied_message = message.reply_to_message
        if replied_message.video or replied_message.document or replied_message.animation:
            media_msg = replied_message

    if not media_msg:
        return await message.reply_text("Reply to a video/document with `/ss` or `/screenshot` to generate 10 screenshots.")

    msg = await message.reply_text("Downloading video...")

    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task("Screenshot", user_id, user_name, msg):
        file_path = None
        screenshots = []

        try:
            c_time = time.time()
            file_path = await client.download_media(
                media_msg,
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

            num_screenshots = 10
            step = max(1, total_frames // (num_screenshots + 1))
            frame_indices = [step * (i + 1) for i in range(num_screenshots)]

            for idx, frame_no in enumerate(frame_indices):
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
                ret, frame = cap.read()
                if not ret:
                    ret, frame = cap.read()

                if ret:
                    ss_path = f"ss_{message.from_user.id}_{idx + 1}.jpg"
                    cv2.imwrite(ss_path, frame)
                    screenshots.append(ss_path)

            cap.release()

            if not screenshots:
                return await msg.edit_text("Failed to extract frames from the video.")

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
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖲𝖼𝗋𝖾𝖾𝗇𝗌𝗁𝗈𝗍
───────────────────────

 ✧ /ss : 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖣𝗈𝖼𝗎𝗆𝖾𝗇𝗍 𝖳𝗈 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝖾 10 𝖲𝖼𝗋𝖾𝖾𝗇𝗌𝗁𝗈𝗍𝗌.
 ✧ /screenshot : 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖣𝗈𝖼𝗎𝗆𝖾𝗇𝗍 𝖳𝗈 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝖾 10 𝖲𝖼𝗋𝖾𝖾𝗇𝗌𝗁𝗈𝗍𝗌.

❐ 𝖭𝗈𝗍𝖾 : 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝖾𝗌 𝖧𝗂𝗀𝗁 𝖰𝗎𝖺𝗅𝗂𝗍𝗒 𝖲𝖼𝗋𝖾𝖾𝗇𝗌𝗁𝗈𝗍𝗌 𝖥𝗋𝗈𝗆 𝖸𝗈𝗎𝗋 𝖬𝖾𝖽𝗂𝖺.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
