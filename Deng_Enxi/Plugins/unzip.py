import os
import time
import zipfile
import shutil
import logging
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram
from Deng_Enxi.Functions.splitter import split_file_if_needed
from Deng_Enxi.Functions.task_queue import task_queue

logger = logging.getLogger(__name__)

@app.on_message(filters.command(["unzip"], prefixes=config.COMMAND_PREFIXES))
async def unzip_cmd(client: Client, message: Message):
    user_id = message.from_user.id
    reply = message.reply_to_message

    target_zip = None

    if reply and reply.document:
        target_zip = reply

    if not target_zip:
        return await message.reply_text(
            "Please reply to a `.zip` file with `/unzip` to extract and upload all contents."
        )

    msg = await message.reply_text("Downloading zip archive...")
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task("Unzip Archive", user_id, user_name, msg):
        work_dir = os.path.join("downloads", f"unzip_{user_id}_{message.id}")
        extract_dir = os.path.join(work_dir, "extracted")
        os.makedirs(extract_dir, exist_ok=True)

        zip_file_path = None

        try:
            start_time = time.time()

            zip_file_path = await target_zip.download(
                file_name=os.path.join(work_dir, "archive.zip"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Zip", msg, start_time)
            )

            if not zip_file_path or not os.path.exists(zip_file_path):
                return await msg.edit_text("Failed to download zip archive.")

            await msg.edit_text("Extracting archive...")

            try:
                with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
            except zipfile.BadZipFile:
                return await msg.edit_text("Invalid or corrupted zip archive.")

            extracted_files = []
            for root, _, files in os.walk(extract_dir):
                for file in files:
                    extracted_files.append(os.path.join(root, file))

            if not extracted_files:
                return await msg.edit_text("The zip archive is empty.")

            total_extracted = len(extracted_files)
            await msg.edit_text(f"Extracted {total_extracted} file(s). Uploading...")

            from Deng_Enxi.Functions.gdrive import is_gdrive_configured, upload_to_gdrive
            from Deng_Enxi.Database.rename_db import rename_db
            rexbots = rename_db
            user_settings = await rexbots.get_user_settings(user_id)
            send_as_setting = user_settings.get("send_as", "Document").lower() if user_settings else "document"

            for idx, file_path in enumerate(extracted_files, 1):
                file_size = os.path.getsize(file_path)
                u_start = time.time()
                if file_size >= 2 * 1024 * 1024 * 1024 and await is_gdrive_configured(user_id):
                    gdrive_url = await upload_to_gdrive(file_path, user_id, msg, u_start)
                    await message.reply_text(f"📁 **Extracted File Uploaded to Google Drive:** `{os.path.basename(file_path)}`\n{gdrive_url}")
                    continue

                parts = await split_file_if_needed(file_path)
                is_split = len(parts) > 1

                for part_idx, part_path in enumerate(parts, 1):
                    part_size = os.path.getsize(part_path)
                    part_name = os.path.basename(part_path)

                    u_start = time.time()
                    if is_split:
                        caption = f"**File:** `{os.path.basename(file_path)}`\n**Part:** {part_idx}/{len(parts)}\n**Size:** `{part_size}` bytes"
                    else:
                        caption = f"**File:** `{part_name}`"

                    is_video_file = part_name.lower().endswith((".mp4", ".mkv", ".avi", ".webm"))
                    if send_as_setting == "video" and is_video_file:
                        await message.reply_video(
                            video=part_path,
                            caption=caption,
                            progress=progress_for_pyrogram,
                            progress_args=("Uploading Extracted File", msg, u_start)
                        )
                    else:
                        await message.reply_document(
                            document=part_path,
                            caption=caption,
                            progress=progress_for_pyrogram,
                            progress_args=("Uploading Extracted File", msg, u_start)
                        )

                    if is_split and part_path != file_path and os.path.exists(part_path):
                        try:
                            os.remove(part_path)
                        except Exception:
                            pass

            await msg.edit_text("✅ Archive unzipped and all files uploaded successfully!")

        except Exception as e:
            logger.error(f"Error in unzip_cmd: {e}")
            try:
                await msg.edit_text(f"Error during unzip processing: {e}")
            except Exception:
                await message.reply_text(f"Error during unzip processing: {e}")
        finally:
            if os.path.exists(work_dir):
                try:
                    shutil.rmtree(work_dir)
                except Exception:
                    pass

__module__ = "Unzip"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖴𝗇𝗓𝗂𝗉
───────────────────────

 ✧ /unzip : 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖹𝗂𝗉 𝖥𝗂𝗅𝖾 𝖳𝗈 𝖤𝗑𝗍𝗋𝖺𝖼𝗍 𝖠𝗇𝖽 𝖴𝗉𝗅𝗈𝖺𝖽 𝖠𝗅𝗅 𝖢𝗈𝗇𝗍𝖾𝗇𝗍𝗌.

❐ 𝖭𝗈𝗍𝖾 : 𝖠𝗎𝗍𝗈𝗆𝖺𝗍𝗂𝖼𝖺𝗅𝗅𝗒 𝖤𝗑𝗍𝗋𝖺𝖼𝗍𝗌 𝖠𝗋𝖼𝗁𝗂𝗏𝖾𝗌 𝖠𝗇𝖽 𝖴𝗉𝗅𝗈𝖺𝖽𝗌 𝖢𝗈𝗇𝗍𝖺𝗂𝗇𝖾𝖽 𝖥𝗂𝗅𝖾𝗌.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
