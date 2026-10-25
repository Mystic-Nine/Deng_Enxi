import os
import re
import shutil
import time
import asyncio
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.downloader import download_http_file
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram

async def resolve_video_and_subtitle(client: Client, message: Message):
    """
    Extracts video and subtitle sources from the message or replied message.
    Supports Telegram media, command text URLs, and replied text URLs.
    Returns (video_source_type, video_val, sub_source_type, sub_val)
    where source_type is 'media' or 'url'.
    """
    args = message.text.split()[1:] if message.text else []

    # Check if URLs were passed in command args
    urls_in_args = [arg for arg in args if re.match(r'^https?://[^\s]+$', arg)]

    video_source = None
    sub_source = None

    reply = message.reply_to_message

    # Priority 1: Reply contains video, and message args contains subtitle file/url
    if reply:
        reply_media = reply.video or reply.document or reply.animation
        if reply_media:
            video_source = ("media", reply)
        elif reply.text:
            url_match = re.search(r'(https?://[^\s]+)', reply.text)
            if url_match:
                video_source = ("url", url_match.group(1))

    # Determine subtitle source
    # Check if command text has URL or if current message has subtitle document
    curr_media = message.document or message.audio
    if curr_media:
        sub_source = ("media", message)
    elif urls_in_args:
        # If video_source is already set from reply, the first URL in args is subtitle
        if video_source:
            sub_source = ("url", urls_in_args[0])
        else:
            # First URL is video, second URL (if exists) is subtitle
            video_source = ("url", urls_in_args[0])
            if len(urls_in_args) > 1:
                sub_source = ("url", urls_in_args[1])

    return video_source, sub_source


@app.on_message(filters.command(["hsub"], prefixes=config.COMMAND_PREFIXES))
async def hard_sub_cmd(client: Client, message: Message):
    """
    /hsub: Hard sub a video with a subtitle file or URL.
    Usage:
      1. Reply to a video/file or video URL message, and send `/hsub` with subtitle document attached or subtitle URL.
      2. Send `/hsub <video_url> <subtitle_url>`.
    """
    video_source, sub_source = await resolve_video_and_subtitle(client, message)

    if not video_source or not sub_source:
        return await message.reply_text(
            "**Usage for /hsub (Hard Sub):**\n\n"
            "1. Reply to a video or video URL, then send `/hsub` with a subtitle file attached or subtitle URL.\n"
            "2. Direct command: `/hsub <video_url> <subtitle_url>`"
        )

    msg = await message.reply_text("Downloading video and subtitle files...")

    video_path = None
    sub_path = None
    output_path = None
    temp_dir = os.path.join("downloads", f"sub_{message.from_user.id}")
    os.makedirs(temp_dir, exist_ok=True)

    try:
        c_time = time.time()
        # Download Video
        if video_source[0] == "media":
            video_path = await client.download_media(
                video_source[1],
                file_name=os.path.join(temp_dir, "input_video"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Video", msg, c_time, "HardSub")
            )
        else:
            video_path = await download_http_file(
                video_source[1],
                dest_dir=temp_dir,
                custom_filename="input_video.mp4",
                progress=progress_for_pyrogram,
                progress_args=("Downloading Video", msg, c_time, "HardSub")
            )

        # Download Subtitle
        s_time = time.time()
        if sub_source[0] == "media":
            sub_path = await client.download_media(
                sub_source[1],
                file_name=os.path.join(temp_dir, "input_sub"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Subtitle", msg, s_time, "HardSub")
            )
        else:
            sub_path = await download_http_file(
                sub_source[1],
                dest_dir=temp_dir,
                custom_filename="input_sub.srt",
                progress=progress_for_pyrogram,
                progress_args=("Downloading Subtitle", msg, s_time, "HardSub")
            )

        if not video_path or not os.path.exists(video_path):
            return await msg.edit_text("Failed to download input video.")
        if not sub_path or not os.path.exists(sub_path):
            return await msg.edit_text("Failed to download subtitle file.")

        await msg.edit_text("⏳ Burning hard subtitles into video... Please wait.")

        output_path = os.path.join(temp_dir, f"hardsub_{message.from_user.id}.mp4")

        # Escape path for ffmpeg subtitles filter
        escaped_sub_path = sub_path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")

        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", f"subtitles='{escaped_sub_path}'",
            "-c:a", "copy",
            output_path
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        if process.returncode != 0 or not os.path.exists(output_path):
            raise Exception(f"FFmpeg error during hardsub: {stderr.decode()}")

        await msg.edit_text("Uploading hardsubbed video...")
        u_time = time.time()

        from Deng_Enxi.Functions.splitter import split_file_if_needed
        parts = await split_file_if_needed(output_path)
        is_split = len(parts) > 1

        for part_idx, part_path in enumerate(parts, 1):
            p_caption = f"Hardsubbed Video\n\n**Part {part_idx}/{len(parts)}**" if is_split else "Hardsubbed Video"
            if is_split:
                await message.reply_document(
                    document=part_path,
                    caption=p_caption,
                    progress=progress_for_pyrogram,
                    progress_args=("Uploading", msg, u_time, "HardSub")
                )
            else:
                await message.reply_video(
                    video=part_path,
                    caption=p_caption,
                    progress=progress_for_pyrogram,
                    progress_args=("Uploading", msg, u_time, "HardSub")
                )

            if is_split and part_path != output_path and os.path.exists(part_path):
                try:
                    os.remove(part_path)
                except Exception:
                    pass
        await msg.delete()

    except Exception as e:
        await msg.edit_text(f"Error: {e}")

    finally:
        if os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass


@app.on_message(filters.command(["ssub"], prefixes=config.COMMAND_PREFIXES))
async def soft_sub_cmd(client: Client, message: Message):
    """
    /ssub: Soft sub a video with a subtitle file or URL.
    Usage:
      1. Reply to a video/file or video URL message, and send `/ssub` with subtitle document attached or subtitle URL.
      2. Send `/ssub <video_url> <subtitle_url>`.
    """
    video_source, sub_source = await resolve_video_and_subtitle(client, message)

    if not video_source or not sub_source:
        return await message.reply_text(
            "**Usage for /ssub (Soft Sub):**\n\n"
            "1. Reply to a video or video URL, then send `/ssub` with a subtitle file attached or subtitle URL.\n"
            "2. Direct command: `/ssub <video_url> <subtitle_url>`"
        )

    msg = await message.reply_text("Downloading video and subtitle files...")

    video_path = None
    sub_path = None
    output_path = None
    temp_dir = os.path.join("downloads", f"sub_{message.from_user.id}")
    os.makedirs(temp_dir, exist_ok=True)

    try:
        c_time = time.time()
        # Download Video
        if video_source[0] == "media":
            video_path = await client.download_media(
                video_source[1],
                file_name=os.path.join(temp_dir, "input_video"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Video", msg, c_time, "SoftSub")
            )
        else:
            video_path = await download_http_file(
                video_source[1],
                dest_dir=temp_dir,
                custom_filename="input_video.mkv",
                progress=progress_for_pyrogram,
                progress_args=("Downloading Video", msg, c_time, "SoftSub")
            )

        # Download Subtitle
        s_time = time.time()
        if sub_source[0] == "media":
            sub_path = await client.download_media(
                sub_source[1],
                file_name=os.path.join(temp_dir, "input_sub"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Subtitle", msg, s_time, "SoftSub")
            )
        else:
            sub_path = await download_http_file(
                sub_source[1],
                dest_dir=temp_dir,
                custom_filename="input_sub.srt",
                progress=progress_for_pyrogram,
                progress_args=("Downloading Subtitle", msg, s_time, "SoftSub")
            )

        if not video_path or not os.path.exists(video_path):
            return await msg.edit_text("Failed to download input video.")
        if not sub_path or not os.path.exists(sub_path):
            return await msg.edit_text("Failed to download subtitle file.")

        await msg.edit_text("⏳ Muxing soft subtitles into video... Please wait.")

        output_path = os.path.join(temp_dir, f"softsub_{message.from_user.id}.mkv")

        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", sub_path,
            "-c", "copy",
            "-map", "0",
            "-map", "1:0",
            output_path
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        if process.returncode != 0 or not os.path.exists(output_path):
            raise Exception(f"FFmpeg error during softsub: {stderr.decode()}")

        await msg.edit_text("Uploading softsubbed video...")
        u_time = time.time()

        from Deng_Enxi.Functions.splitter import split_file_if_needed
        parts = await split_file_if_needed(output_path)
        is_split = len(parts) > 1

        for part_idx, part_path in enumerate(parts, 1):
            p_caption = f"Softsubbed Video\n\n**Part {part_idx}/{len(parts)}**" if is_split else "Softsubbed Video"
            await message.reply_document(
                document=part_path,
                caption=p_caption,
                progress=progress_for_pyrogram,
                progress_args=("Uploading", msg, u_time, "SoftSub")
            )

            if is_split and part_path != output_path and os.path.exists(part_path):
                try:
                    os.remove(part_path)
                except Exception:
                    pass
        await msg.delete()

    except Exception as e:
        await msg.edit_text(f"Error: {e}")

    finally:
        if os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass


__module__ = "Subtitles"
__help__ = """**Subtitle Commands**

- `/hsub`: Hard sub a video with a subtitle file or URL (reply to a video and send subtitle file/URL).
- `/ssub`: Soft sub a video with a subtitle file or URL (reply to a video and send subtitle file/URL).
"""
