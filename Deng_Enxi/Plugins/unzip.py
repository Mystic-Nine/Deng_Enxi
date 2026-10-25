import os
import re
import time
import zipfile
import shutil
import logging
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.downloader import download_http_file
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram
from Deng_Enxi.Functions.splitter import split_file_if_needed

logger = logging.getLogger(__name__)

@app.on_message(filters.command(["unzip"], prefixes=config.COMMAND_PREFIXES))
async def unzip_cmd(client: Client, message: Message):
    user_id = message.from_user.id
    reply = message.reply_to_message

    target_zip = None
    target_type = None

    if reply:
        if reply.document:
            target_zip = reply
            target_type = "media"
        elif reply.text:
            url_match = re.search(r'(https?://[^\s]+)', reply.text)
            if url_match:
                target_zip = url_match.group(1)
                target_type = "link"
    else:
        args = message.text.split(maxsplit=1) if message.text else []
        if len(args) > 1:
            url_match = re.search(r'(https?://[^\s]+)', args[1])
            if url_match:
                target_zip = url_match.group(1)
                target_type = "link"

    if not target_zip:
        return await message.reply_text(
            "Please reply to a `.zip` file or send an HTTP zip link with `/unzip <URL>` or reply `/unzip` to a zip link."
        )

    msg = await message.reply_text("Downloading zip archive...")
    work_dir = os.path.join("downloads", f"unzip_{user_id}_{message.id}")
    extract_dir = os.path.join(work_dir, "extracted")
    os.makedirs(extract_dir, exist_ok=True)

    zip_file_path = None

    try:
        start_time = time.time()

        if target_type == "media":
            zip_file_path = await target_zip.download(
                file_name=os.path.join(work_dir, "archive.zip"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Zip", msg, start_time)
            )
        elif target_type == "link":
            zip_file_path = await download_http_file(
                url=target_zip,
                dest_dir=work_dir,
                progress=progress_for_pyrogram,
                progress_args=("Downloading Zip Link", msg, start_time)
            )

        if not zip_file_path or not os.path.exists(zip_file_path):
            return await msg.edit_text("Failed to download zip archive.")

        await msg.edit_text("Extracting archive...")

        try:
            with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
        except zipfile.BadZipFile:
            return await msg.edit_text("Invalid or corrupted zip archive.")

        # List all extracted files recursively
        extracted_files = []
        for root, _, files in os.walk(extract_dir):
            for file in files:
                extracted_files.append(os.path.join(root, file))

        if not extracted_files:
            return await msg.edit_text("The zip archive is empty.")

        total_extracted = len(extracted_files)
        await msg.edit_text(f"Extracted {total_extracted} file(s). Uploading...")

        for idx, file_path in enumerate(extracted_files, 1):
            file_size = os.path.getsize(file_path)

            # Check if file needs splitting (> 2 GB)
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
__help__ = """**Unzip Command**

- `/unzip`: Reply to a zip file or link (or send `/unzip <URL>`) to extract and upload all contents. Files >2 GB will be automatically split.
"""
