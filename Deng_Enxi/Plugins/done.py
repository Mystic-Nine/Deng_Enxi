import os
import zipfile
import asyncio
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config

from Deng_Enxi.Plugins.marge import user_sessions as marge_sessions
from Deng_Enxi.Plugins.zip import zip_sessions
from Deng_Enxi.Plugins.extract import extract_sessions, download_5mb_chunk, probe_file_streams, build_extract_buttons, stream_items_store

async def run_ffmpeg_concat(files, output_path, user_id):
    concat_file_path = f"concat_list_{user_id}.txt"
    with open(concat_file_path, "w") as f:
        for file in files:
            safe_file = file.replace("'", "'\\''")
            f.write(f"file '{safe_file}'\n")

    cmd = [
        "ffmpeg", "-f", "concat", "-safe", "0", "-i", concat_file_path,
        "-c", "copy", output_path, "-y"
    ]
    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await process.communicate()

    if os.path.exists(concat_file_path):
        os.remove(concat_file_path)

    if process.returncode != 0:
        raise Exception(f"FFmpeg error: {stderr.decode()}")
    return output_path


async def process_merge(client, message, user_id):
    from Deng_Enxi.Functions.auto_rename_utils import marge_progress_for_pyrogram
    from Deng_Enxi.Functions.downloader import download_http_file
    import time
    from Deng_Enxi.Database.rename_db import rename_db
    from Deng_Enxi.Database.metadata_db import metadata_db
    rexbots = rename_db
    from Deng_Enxi.Functions.gofile import upload_to_gofile

    MARGE_IMG = "https://graph.org/file/046e30dd5476fdbe1bdc7-d9a90e8714bf01a480.jpg"
    queue = marge_sessions[user_id]
    total_files = len(queue)

    msg = await message.reply_photo(
        photo=MARGE_IMG,
        caption=f"Starting download of {total_files} queued items..."
    )

    downloaded_files = []
    output_path = None

    try:
        for idx, item in enumerate(queue, 1):
            start_time = time.time()
            if isinstance(item, dict):
                item_type = item.get("type")
                if item_type == "media":
                    media_msg = item["message"]
                    media = media_msg.document or media_msg.video or media_msg.audio or media_msg.photo
                    file_name = getattr(media, 'file_name', f"file_{media_msg.id}")
                    if media_msg.photo:
                        file_name = f"photo_{media_msg.id}.jpg"

                    path = f"merge_{user_id}_{media_msg.id}_{file_name}"
                    file_path = await media_msg.download(
                        file_name=path,
                        progress=marge_progress_for_pyrogram,
                        progress_args=("Downloading", msg, start_time, idx, total_files)
                    )
                    downloaded_files.append(file_path)

                elif item_type == "link":
                    url = item["url"]
                    temp_dir = os.path.join("downloads", str(user_id))
                    file_path = await download_http_file(
                        url=url,
                        dest_dir=temp_dir,
                        progress=marge_progress_for_pyrogram,
                        progress_args=("Downloading", msg, start_time, idx, total_files)
                    )
                    downloaded_files.append(file_path)

            elif isinstance(item, str):
                if item.startswith("http://") or item.startswith("https://"):
                    temp_dir = os.path.join("downloads", str(user_id))
                    file_path = await download_http_file(
                        url=item,
                        dest_dir=temp_dir,
                        progress=marge_progress_for_pyrogram,
                        progress_args=("Downloading", msg, start_time, idx, total_files)
                    )
                    downloaded_files.append(file_path)
                else:
                    downloaded_files.append(item)

        if not downloaded_files:
            raise Exception("No files were successfully downloaded for merging.")

        try:
            await msg.edit_caption(f"Merging {len(downloaded_files)} files...")
        except Exception:
            pass

        files = downloaded_files
        is_pdf = all(f.lower().endswith(".pdf") for f in files)
        is_image = all(f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) for f in files)
        is_media = all(f.lower().endswith((".mp4", ".mkv", ".avi", ".webm", ".mp3", ".wav", ".flac", ".ogg")) for f in files)

        if is_pdf:
            from PyPDF2 import PdfMerger
            merger = PdfMerger()
            for file in files:
                merger.append(file)
            output_path = f"merged_{user_id}.pdf"
            merger.write(output_path)
            merger.close()

        elif is_image:
            from PIL import Image
            output_path = f"merged_{user_id}.pdf"
            images = [Image.open(f).convert("RGB") for f in files]
            images[0].save(output_path, save_all=True, append_images=images[1:])

        elif is_media:
            output_path = f"merged_{user_id}{os.path.splitext(files[0])[1]}"
            await run_ffmpeg_concat(files, output_path, user_id)
            media_type = "video" if output_path.endswith((".mp4", ".mkv", ".avi", ".webm")) else "audio"
        else:
            raise Exception("Unsupported file combination for merging. Ensure all files are of similar type (PDFs, Images, or Media).")

        if is_pdf or is_image:
            media_type = "document"

        # Upload Logic
        upload_dest = await rexbots.get_upload_dest(user_id)
        file_size = os.path.getsize(output_path)

        if upload_dest == "Gofile" or file_size > 4 * 1024 * 1024 * 1024:
            download_url = await upload_to_gofile(output_path, msg, time.time())
            await message.reply_text(f"File Uploaded to Gofile: {download_url}")
        else:
            from Deng_Enxi.Functions.splitter import split_file_if_needed
            parts = await split_file_if_needed(output_path)
            is_split = len(parts) > 1

            for part_idx, part_path in enumerate(parts, 1):
                if media_type == "video" and not is_split:
                    await message.reply_video(
                        video=part_path,
                        progress=marge_progress_for_pyrogram,
                        progress_args=("Uploading", msg, time.time(), total_files, total_files)
                    )
                elif media_type == "audio" and not is_split:
                    await message.reply_audio(
                        audio=part_path,
                        progress=marge_progress_for_pyrogram,
                        progress_args=("Uploading", msg, time.time(), total_files, total_files)
                    )
                else:
                    caption = f"Part {part_idx}/{len(parts)}" if is_split else None
                    await message.reply_document(
                        document=part_path,
                        caption=caption,
                        progress=marge_progress_for_pyrogram,
                        progress_args=("Uploading", msg, time.time(), total_files, total_files)
                    )

                if is_split and part_path != output_path and os.path.exists(part_path):
                    try:
                        os.remove(part_path)
                    except Exception:
                        pass

        await msg.delete()

    except Exception as e:
        try:
            await msg.edit_caption(f"Error: {e}")
        except Exception:
            await msg.edit_text(f"Error: {e}")
    finally:
        for file in downloaded_files:
            if file and os.path.exists(file):
                try:
                    os.remove(file)
                except Exception:
                    pass
        if output_path and os.path.exists(output_path):
            try:
                os.remove(output_path)
            except Exception:
                pass
        if user_id in marge_sessions:
            del marge_sessions[user_id]


async def process_zip(client, message, user_id):
    from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram
    from Deng_Enxi.Functions.downloader import download_http_file
    import time
    from Deng_Enxi.Database.rename_db import rename_db
    rexbots = rename_db
    from Deng_Enxi.Functions.gofile import upload_to_gofile

    queue = zip_sessions[user_id]
    total_files = len(queue)

    msg = await message.reply_text(
        f"Starting download of {total_files} queued items for archiving..."
    )

    downloaded_files = []
    output_path = None

    try:
        for idx, item in enumerate(queue, 1):
            start_time = time.time()
            if isinstance(item, dict):
                item_type = item.get("type")
                if item_type == "media":
                    media_msg = item["message"]
                    media = media_msg.document or media_msg.video or media_msg.audio or media_msg.photo
                    file_name = getattr(media, 'file_name', f"file_{media_msg.id}")
                    if media_msg.photo:
                        file_name = f"photo_{media_msg.id}.jpg"

                    path = f"zip_{user_id}_{media_msg.id}_{file_name}"
                    file_path = await media_msg.download(
                        file_name=path,
                        progress=progress_for_pyrogram,
                        progress_args=("Downloading", msg, start_time, "Achieve", idx, total_files)
                    )
                    downloaded_files.append(file_path)

                elif item_type == "link":
                    url = item["url"]
                    temp_dir = os.path.join("downloads", str(user_id))
                    file_path = await download_http_file(
                        url=url,
                        dest_dir=temp_dir,
                        progress=progress_for_pyrogram,
                        progress_args=("Downloading", msg, start_time, "Achieve", idx, total_files)
                    )
                    downloaded_files.append(file_path)

            elif isinstance(item, str):
                if item.startswith("http://") or item.startswith("https://"):
                    temp_dir = os.path.join("downloads", str(user_id))
                    file_path = await download_http_file(
                        url=item,
                        dest_dir=temp_dir,
                        progress=progress_for_pyrogram,
                        progress_args=("Downloading", msg, start_time, "Achieve", idx, total_files)
                    )
                    downloaded_files.append(file_path)
                else:
                    if os.path.exists(item):
                        downloaded_files.append(item)

        if not downloaded_files:
            raise Exception("No files were successfully downloaded for zipping.")

        try:
            await msg.edit_text(f"Creating zip archive for {len(downloaded_files)} files...")
        except Exception:
            pass

        output_path = f"archive_{user_id}.zip"
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file in downloaded_files:
                if os.path.exists(file):
                    zipf.write(file, os.path.basename(file))

        upload_dest = await rexbots.get_upload_dest(user_id)
        file_size = os.path.getsize(output_path)

        if upload_dest == "Gofile" or file_size > 4 * 1024 * 1024 * 1024:
            download_url = await upload_to_gofile(output_path, msg, time.time())
            await message.reply_text(f"Archive Uploaded to Gofile: {download_url}")
        else:
            from Deng_Enxi.Functions.splitter import split_file_if_needed
            parts = await split_file_if_needed(output_path)
            is_split = len(parts) > 1

            for part_idx, part_path in enumerate(parts, 1):
                caption = f"Part {part_idx}/{len(parts)}" if is_split else None
                await message.reply_document(
                    document=part_path,
                    caption=caption,
                    progress=progress_for_pyrogram,
                    progress_args=("Uploading", msg, time.time(), "Achieve", total_files, total_files)
                )
                if is_split and part_path != output_path and os.path.exists(part_path):
                    try:
                        os.remove(part_path)
                    except Exception:
                        pass

        await msg.delete()

    except Exception as e:
        try:
            await msg.edit_text(f"Error: {e}")
        except Exception:
            await message.reply_text(f"Error: {e}")
    finally:
        for file in downloaded_files:
            if file and os.path.exists(file):
                try:
                    os.remove(file)
                except Exception:
                    pass
        if output_path and os.path.exists(output_path):
            try:
                os.remove(output_path)
            except Exception:
                pass
        if user_id in zip_sessions:
            del zip_sessions[user_id]


async def process_extract(client, message, user_id):
    queue = extract_sessions[user_id]
    total_files = len(queue)

    msg = await message.reply_text(
        f"Processing extract queue: downloading 5MB chunk for {total_files} queued item(s)..."
    )

    temp_dir = os.path.join("downloads", f"extract_{user_id}")

    try:
        for idx, item in enumerate(queue, 1):
            await msg.edit_text(f"Downloading 5MB chunk for item {idx}/{total_files}...")
            chunk_path = await download_5mb_chunk(item, temp_dir, user_id)

            await msg.edit_text(f"Probing video, audio, and subtitle streams for item {idx}/{total_files}...")
            categorized_streams = await probe_file_streams(chunk_path)

            v_count = len(categorized_streams["video"])
            a_count = len(categorized_streams["audio"])
            s_count = len(categorized_streams["subtitle"])

            if v_count == 0 and a_count == 0 and s_count == 0:
                await message.reply_text(f"Item #{idx}: No video, audio, or subtitle streams found in 5MB chunk.")
            else:
                item_id = id(item)
                stream_items_store[item_id] = {"item": item, "user_id": user_id}
                reply_markup = build_extract_buttons(user_id, item_id, categorized_streams)
                await message.reply_text(
                    f"**Streams for item #{idx}:**\n"
                    f"🎥 Video streams: {v_count}\n"
                    f"🎵 Audio streams: {a_count}\n"
                    f"💬 Subtitle streams: {s_count}\n\n"
                    f"Select an item button below to extract:",
                    reply_markup=reply_markup
                )

            if chunk_path and os.path.exists(chunk_path):
                os.remove(chunk_path)

        await msg.delete()

    except Exception as e:
        try:
            await msg.edit_text(f"Error extracting streams: {e}")
        except Exception:
            await message.reply_text(f"Error extracting streams: {e}")
    finally:
        if os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass
        if user_id in extract_sessions:
            del extract_sessions[user_id]


@app.on_message(filters.command(["done"], prefixes=config.COMMAND_PREFIXES))
async def done_cmd(client: Client, message: Message):
    user_id = message.from_user.id

    # Process Merge Queue
    if user_id in marge_sessions and len(marge_sessions[user_id]) > 0:
        await process_merge(client, message, user_id)
        return

    # Process Zip Queue
    if user_id in zip_sessions and len(zip_sessions[user_id]) > 0:
        await process_zip(client, message, user_id)
        return

    # Process Extract Queue
    if user_id in extract_sessions and len(extract_sessions[user_id]) > 0:
        await process_extract(client, message, user_id)
        return

    await message.reply_text("Your queue is empty. Reply to a file with /marge, /zip, or /extract to add files to the queue.")

__module__ = "Done"
__help__ = """**Done Command**

- `/done`: Process the queued files for merging or zipping.
"""
