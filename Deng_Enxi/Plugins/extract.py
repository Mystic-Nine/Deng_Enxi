import os
import re
import json
import asyncio
import logging
import shutil
import time
import aiohttp
import aiofiles
from pyrogram import filters, Client
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram

logger = logging.getLogger(__name__)

extract_sessions = {}
stream_items_store = {}

CHUNK_5MB = 5 * 1024 * 1024  # 5 MB in bytes


async def download_5mb_chunk(item, temp_dir, user_id):
    """Downloads first 5MB of a Telegram media or HTTP link for ffprobe stream inspection."""
    os.makedirs(temp_dir, exist_ok=True)
    item_type = item.get("type")

    if item_type == "media":
        media_msg = item["message"]
        chunk_file_path = os.path.join(temp_dir, f"extract_5mb_{user_id}_{media_msg.id}.tmp")
        full_file_path = os.path.join(temp_dir, f"full_{media_msg.id}")

        file_path = await media_msg.download(file_name=full_file_path)
        if file_path and os.path.exists(file_path):
            with open(file_path, "rb") as src, open(chunk_file_path, "wb") as dst:
                dst.write(src.read(CHUNK_5MB))
            try:
                os.remove(file_path)
            except Exception:
                pass
            return chunk_file_path
        else:
            raise Exception("Failed to download Telegram media file.")

    elif item_type == "link":
        url = item["url"]
        chunk_file_path = os.path.join(temp_dir, f"extract_5mb_link_{user_id}.tmp")
        headers = {"Range": f"bytes=0-{CHUNK_5MB - 1}"}

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as resp:
                if resp.status in (200, 206):
                    async with aiofiles.open(chunk_file_path, "wb") as f:
                        async for chunk in resp.content.iter_chunked(1024 * 64):
                            await f.write(chunk)
                else:
                    raise Exception(f"Failed to fetch HTTP link chunk. Status: {resp.status}")
        return chunk_file_path

    raise Exception("Invalid item type for extraction.")


async def probe_file_streams(file_path):
    """Probes video, audio, and subtitle streams using ffprobe."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise Exception("ffprobe not found on system.")

    cmd = [
        ffprobe,
        "-v", "error",
        "-analyzeduration", "10M",
        "-probesize", "10M",
        "-print_format", "json",
        "-show_streams",
        file_path
    ]

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await process.communicate()

    info = {}
    if stdout:
        try:
            info = json.loads(stdout)
        except Exception:
            pass

    streams = info.get("streams", [])

    if not streams and process.returncode != 0:
        err_msg = stderr.decode().strip() if stderr else "Unknown ffprobe error"
        raise Exception(f"ffprobe error: {err_msg}")

    categorized_streams = {
        "video": [],
        "audio": [],
        "subtitle": []
    }

    for s in streams:
        codec_type = s.get("codec_type")
        index = s.get("index")
        codec_name = s.get("codec_name", "unknown")
        lang = s.get("tags", {}).get("language", "und")
        title = s.get("tags", {}).get("title", f"Stream {index}")

        stream_data = {
            "index": index,
            "codec": codec_name,
            "lang": lang,
            "title": title,
            "codec_type": codec_type
        }

        if codec_type == "video":
            categorized_streams["video"].append(stream_data)
        elif codec_type == "audio":
            categorized_streams["audio"].append(stream_data)
        elif codec_type == "subtitle":
            categorized_streams["subtitle"].append(stream_data)

    return categorized_streams


def build_extract_buttons(user_id, item_id, categorized_streams):
    """Builds inline keyboard buttons for video, audio, and subtitle streams."""
    buttons = []

    # Video streams
    for v in categorized_streams.get("video", []):
        text = f"🎥 Video #{v['index']} ({v['codec']})"
        buttons.append([InlineKeyboardButton(text, callback_data=f"ext_{user_id}_{item_id}_{v['index']}")])

    # Audio streams
    for a in categorized_streams.get("audio", []):
        text = f"🎵 Audio #{a['index']} ({a['codec']}) [{a['lang']}]"
        buttons.append([InlineKeyboardButton(text, callback_data=f"ext_{user_id}_{item_id}_{a['index']}")])

    # Subtitle streams
    for s in categorized_streams.get("subtitle", []):
        text = f"💬 Subtitle #{s['index']} ({s['codec']}) [{s['lang']}]"
        buttons.append([InlineKeyboardButton(text, callback_data=f"ext_{user_id}_{item_id}_{s['index']}")])

    buttons.append([InlineKeyboardButton("❌ Close", callback_data="delete")])
    return InlineKeyboardMarkup(buttons)


async def extract_stream_from_item(item, stream_index, output_path, msg=None):
    """Extracts a specific stream from a full file or link using ffmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise Exception("ffmpeg not found on system.")

    input_source = None
    temp_download = None

    try:
        item_type = item.get("type")
        if item_type == "media":
            media_msg = item["message"]
            c_time = time.time()
            if msg:
                temp_download = await media_msg.download(
                    progress=progress_for_pyrogram,
                    progress_args=("Downloading", msg, c_time, "Extract")
                )
            else:
                temp_download = await media_msg.download()
            input_source = temp_download
        elif item_type == "link":
            input_source = item["url"]
        else:
            raise Exception("Unsupported item for extraction.")

        cmd = [
            ffmpeg,
            "-y",
            "-i", input_source,
            "-map", f"0:{stream_index}",
            "-c", "copy",
            output_path
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            raise Exception(f"FFmpeg extraction error: {stderr.decode()}")

        return output_path
    finally:
        if temp_download and os.path.exists(temp_download):
            try:
                os.remove(temp_download)
            except Exception:
                pass


@app.on_message(filters.command(["extract"], prefixes=config.COMMAND_PREFIXES))
async def extract_cmd(client: Client, message: Message):
    user_id = message.from_user.id

    if user_id not in extract_sessions:
        extract_sessions[user_id] = []

    reply = message.reply_to_message
    if reply:
        media = reply.document or reply.video or reply.audio or reply.photo
        if media:
            extract_sessions[user_id].append({"type": "media", "message": reply})
            await message.reply_text(
                f"File added to extract queue. Total items in queue: {len(extract_sessions[user_id])}. Send /done to start downloading 5MB chunk and extracting streams."
            )
            return

        if reply.text:
            url_match = re.search(r'(https?://[^\s]+)', reply.text)
            if url_match:
                extract_sessions[user_id].append({"type": "link", "url": url_match.group(1)})
                await message.reply_text(
                    f"Link added to extract queue. Total items in queue: {len(extract_sessions[user_id])}. Send /done to start downloading 5MB chunk and extracting streams."
                )
                return

    await message.reply_text(
        f"Extract mode activated! Total items in queue: {len(extract_sessions[user_id])}.\n\n"
        "Send files or HTTP links to add them to your queue. Once finished, send /done to download 5MB chunk and view video, audio, and subtitle streams."
    )


@app.on_callback_query(filters.regex(r"^ext_(\d+)_(\d+)_(\d+)$"))
async def extract_stream_callback(client: Client, callback_query: CallbackQuery):
    match = re.match(r"^ext_(\d+)_(\d+)_(\d+)$", callback_query.data)
    if not match:
        return

    target_user_id = int(match.group(1))
    item_id = int(match.group(2))
    stream_index = int(match.group(3))

    if callback_query.from_user.id != target_user_id:
        await callback_query.answer("This button is not for you!", show_alert=True)
        return

    item_data = stream_items_store.get(item_id)
    if not item_data:
        await callback_query.answer("Session expired or item not found.", show_alert=True)
        return

    await callback_query.answer("Extraction started...", show_alert=False)
    msg = await callback_query.message.reply_text(f"Extracting stream #{stream_index}... Please wait.")

    output_path = f"extracted_{target_user_id}_{item_id}_stream_{stream_index}.mkv"

    try:
        await extract_stream_from_item(item_data["item"], stream_index, output_path, msg=msg)

        if os.path.exists(output_path):
            u_time = time.time()
            await callback_query.message.reply_document(
                document=output_path,
                caption=f"Extracted stream index #{stream_index}",
                progress=progress_for_pyrogram,
                progress_args=("Uploading", msg, u_time, "Extract")
            )
            await msg.delete()
        else:
            await msg.edit_text("Extraction failed: Output file not created.")

    except Exception as e:
        await msg.edit_text(f"Error during extraction: {e}")
    finally:
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
            except Exception:
                pass


__module__ = "Extract"
__help__ = """**Extract Commands**

- `/extract`: Activate extract mode or reply to a file/link to add it to the extract queue.
- `/done`: Download 5MB chunk of queued items, inspect streams (video, audio, subtitles), and show extraction buttons.
"""
