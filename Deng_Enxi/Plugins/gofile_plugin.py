from pyrogram import Client, filters
from pyrogram.types import Message
from Deng_Enxi import app
from Deng_Enxi.Functions.gofile import upload_to_gofile
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram
from Deng_Enxi.Functions.task_queue import task_queue
import os
import time

@app.on_message(filters.command("gofiile") & filters.private)
async def gofiile_cmd(client: Client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.media:
        return await message.reply_text("Please reply to a media file to upload to Gofile.")

    sts = await message.reply_text("Downloading file...")
    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task("Gofile Upload", user_id, user_name, sts):
        file_path = None
        try:
            c_time = time.time()
            file_path = await message.reply_to_message.download(
                progress=progress_for_pyrogram,
                progress_args=("Downloading", sts, c_time, "Gofile Upload")
            )
            await sts.edit_text("Uploading to Gofile...")
            start_time = time.time()
            download_url = await upload_to_gofile(file_path, sts, start_time)
            await sts.edit_text(f"**File Uploaded Successfully!**\n\n**Gofile Link:** {download_url}", disable_web_page_preview=True)
        except Exception as e:
            await sts.edit_text(f"Error: {e}")
        finally:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)

__module__ = "Gofiile"
__help__ = """**Gofiile Command**

- `/gofiile`: Reply to a file to upload it to Gofiile.
"""
