import os
import shutil
import time
import asyncio
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram, get_ffmpeg
from Deng_Enxi.Functions.task_queue import task_queue
from Deng_Enxi.Database.rename_db import rename_db

TEXT_SUBTITLE_EXTENSIONS = {".srt", ".ass", ".ssa", ".vtt", ".sub", ".smi", ".txt"}
BITMAP_SUBTITLE_EXTENSIONS = {".idx", ".sup", ".vob"}
MIME_EXTENSIONS = {
    "application/x-subrip": ".srt",
    "text/x-ssa": ".ssa",
    "text/x-ass": ".ass",
    "application/x-ass": ".ass",
    "text/vtt": ".vtt",
}


def _media_of(message: Message):
    return message.video or message.animation or message.document


def _subtitle_extension(message: Message) -> str:
    """Returns the subtitle file extension, defaulting to .srt when unknown.

    ffmpeg detects the subtitle format from the file extension, so the
    downloaded subtitle MUST keep its extension or hardsub/softsub fails.
    """
    document = message.document
    if not document:
        return ".srt"

    name = document.file_name or ""
    ext = os.path.splitext(name)[1].lower()
    if ext:
        return ext

    return MIME_EXTENSIONS.get((document.mime_type or "").lower(), ".srt")


def _is_subtitle(message: Message) -> bool:
    if not message.document:
        return False
    ext = os.path.splitext(message.document.file_name or "")[1].lower()
    return ext in TEXT_SUBTITLE_EXTENSIONS or ext in BITMAP_SUBTITLE_EXTENSIONS


async def resolve_video_and_subtitle(client: Client, message: Message):
    """
    Extracts video and subtitle sources from the message or replied message.
    Returns (video_media_msg, subtitle_media_msg)
    """
    video_source = None
    sub_source = None
    reply = message.reply_to_message

    if reply and _media_of(reply):
        if message.document and _is_subtitle(message):
            video_source, sub_source = reply, message
        elif reply.document and _is_subtitle(reply) and _media_of(message):
            video_source, sub_source = message, reply
        else:
            video_source = reply
            if message.document:
                sub_source = message
    elif message.video or message.animation:
        video_source = message
    elif message.document and _is_subtitle(message):
        sub_source = message

    return video_source, sub_source


async def _safe_edit(msg: Message, text: str):
    try:
        await msg.edit_text(text)
    except Exception:
        pass


def _download_name(temp_dir: str, prefix: str, message: Message) -> str:
    media = _media_of(message)
    ext = ""
    if media is not None:
        ext = os.path.splitext(getattr(media, "file_name", None) or "")[1].lower()
    return os.path.join(temp_dir, f"{prefix}{ext}")


async def _deliver(message: Message, msg: Message, output_path: str, user_id: int,
                   caption: str, mode: str):
    u_time = time.time()
    file_size = os.path.getsize(output_path)

    from Deng_Enxi.Functions.gdrive import is_gdrive_configured, upload_to_gdrive
    if file_size >= 2 * 1024 * 1024 * 1024 and await is_gdrive_configured(user_id):
        gdrive_url = await upload_to_gdrive(output_path, user_id, msg, u_time)
        await message.reply_text(f"📁 **{caption} Uploaded to Google Drive:**\n{gdrive_url}")
        return

    from Deng_Enxi.Functions.splitter import split_file_if_needed
    parts = await split_file_if_needed(output_path)
    is_split = len(parts) > 1

    user_settings = await rename_db.get_user_settings(user_id)
    send_as_setting = str(user_settings.get("send_as", "Document")).lower() if user_settings else "document"

    for part_idx, part_path in enumerate(parts, 1):
        p_caption = f"{caption}\n\n**Part {part_idx}/{len(parts)}**" if is_split else caption
        if send_as_setting == "document":
            await message.reply_document(
                document=part_path,
                caption=p_caption,
                progress=progress_for_pyrogram,
                progress_args=("Uploading", msg, u_time, mode)
            )
        else:
            await message.reply_video(
                video=part_path,
                caption=p_caption,
                progress=progress_for_pyrogram,
                progress_args=("Uploading", msg, u_time, mode)
            )

        if is_split and part_path != output_path and os.path.exists(part_path):
            try:
                os.remove(part_path)
            except Exception:
                pass


async def _download_inputs(client: Client, msg: Message, video_msg: Message,
                           sub_msg: Message, temp_dir: str, mode: str):
    c_time = time.time()
    video_path = await client.download_media(
        video_msg,
        file_name=_download_name(temp_dir, "input_video", video_msg),
        progress=progress_for_pyrogram,
        progress_args=("Downloading Video", msg, c_time, mode)
    )

    s_time = time.time()
    sub_ext = _subtitle_extension(sub_msg)
    sub_path = await client.download_media(
        sub_msg,
        file_name=os.path.join(temp_dir, f"input_sub{sub_ext}"),
        progress=progress_for_pyrogram,
        progress_args=("Downloading Subtitle", msg, s_time, mode)
    )

    return video_path, sub_path


async def _run_ffmpeg(cmd, cwd):
    process = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=cwd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    _, stderr = await process.communicate()
    return process.returncode, stderr.decode(errors="ignore")


@app.on_message(filters.command(["hsub"], prefixes=config.COMMAND_PREFIXES))
async def hard_sub_cmd(client: Client, message: Message):
    """
    /hsub: Hard sub a video with a subtitle file.
    Usage:
      Reply to a video/file message, and send `/hsub` with subtitle document attached.
    """
    video_msg, sub_msg = await resolve_video_and_subtitle(client, message)

    if not video_msg or not sub_msg:
        return await message.reply_text(
            "**Usage for /hsub (Hard Sub):**\n\n"
            "Reply to a video message, then send `/hsub` with a subtitle file attached."
        )

    sub_ext = _subtitle_extension(sub_msg)
    if sub_ext in BITMAP_SUBTITLE_EXTENSIONS:
        return await message.reply_text(
            f"Hard subtitles need a text subtitle file (.srt, .ass, .ssa, .vtt). "
            f"`{sub_ext}` is a bitmap format and cannot be burned in."
        )

    msg = await message.reply_text("Downloading video and subtitle files...")

    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task("Hard Subtitle", user_id, user_name, msg):
        temp_dir = os.path.join("downloads", f"hardsub_{user_id}_{message.id}")
        os.makedirs(temp_dir, exist_ok=True)
        output_path = os.path.join(temp_dir, f"hardsub_{user_id}.mp4")

        try:
            video_path, sub_path = await _download_inputs(
                client, msg, video_msg, sub_msg, temp_dir, "HardSub"
            )

            if not video_path or not os.path.exists(video_path):
                return await msg.edit_text("Failed to download input video.")
            if not sub_path or not os.path.exists(sub_path):
                return await msg.edit_text("Failed to download subtitle file.")

            await msg.edit_text("⏳ Burning hard subtitles into video... Please wait.")

            # Run inside temp_dir with bare filenames so no filter path escaping is needed.
            cmd = [
                get_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
                "-i", os.path.basename(video_path),
                "-map", "0:v:0", "-map", "0:a?",
                "-vf", f"subtitles={os.path.basename(sub_path)}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k",
                "-pix_fmt", "yuv420p", "-sn", "-movflags", "+faststart",
                os.path.basename(output_path)
            ]

            returncode, error = await _run_ffmpeg(cmd, temp_dir)

            if returncode != 0 or not os.path.exists(output_path):
                return await msg.edit_text(f"❌ Hardsub failed:\n`{error[-300:] or 'Unknown error'}`")

            await msg.edit_text("Uploading hardsubbed video...")
            await _deliver(message, msg, output_path, user_id, "Hardsubbed Video", "HardSub")
            await msg.delete()

        except Exception as e:
            await _safe_edit(msg, f"❌ Error: {e}")

        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)


@app.on_message(filters.command(["ssub"], prefixes=config.COMMAND_PREFIXES))
async def soft_sub_cmd(client: Client, message: Message):
    """
    /ssub: Soft sub a video with a subtitle file.
    Usage:
      Reply to a video/file message, and send `/ssub` with subtitle document attached.
    """
    video_msg, sub_msg = await resolve_video_and_subtitle(client, message)

    if not video_msg or not sub_msg:
        return await message.reply_text(
            "**Usage for /ssub (Soft Sub):**\n\n"
            "Reply to a video message, then send `/ssub` with a subtitle file attached."
        )

    msg = await message.reply_text("Downloading video and subtitle files...")

    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task("Soft Subtitle", user_id, user_name, msg):
        temp_dir = os.path.join("downloads", f"softsub_{user_id}_{message.id}")
        os.makedirs(temp_dir, exist_ok=True)
        output_path = os.path.join(temp_dir, f"softsub_{user_id}.mkv")

        try:
            video_path, sub_path = await _download_inputs(
                client, msg, video_msg, sub_msg, temp_dir, "SoftSub"
            )

            if not video_path or not os.path.exists(video_path):
                return await msg.edit_text("Failed to download input video.")
            if not sub_path or not os.path.exists(sub_path):
                return await msg.edit_text("Failed to download subtitle file.")

            await msg.edit_text("⏳ Muxing soft subtitles into video... Please wait.")

            cmd = [
                get_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
                "-i", os.path.basename(video_path),
                "-i", os.path.basename(sub_path),
                "-map", "0:v?", "-map", "0:a?", "-map", "1:0",
                "-c", "copy",
                "-max_muxing_queue_size", "1024",
                os.path.basename(output_path)
            ]

            returncode, error = await _run_ffmpeg(cmd, temp_dir)

            if returncode != 0 or not os.path.exists(output_path):
                return await msg.edit_text(f"❌ Softsub failed:\n`{error[-300:] or 'Unknown error'}`")

            await msg.edit_text("Uploading softsubbed video...")
            await _deliver(message, msg, output_path, user_id, "Softsubbed Video", "SoftSub")
            await msg.delete()

        except Exception as e:
            await _safe_edit(msg, f"❌ Error: {e}")

        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)


__module__ = "Subtitles"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾𝗌
───────────────────────

 ✧ /hsub : 𝖧𝖺𝗋𝖽 𝖲𝗎𝖻 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖶𝗂𝗍𝗁 𝖠 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾 𝖥𝗂𝗅𝖾.
 ✧ /ssub : 𝖲𝗈𝖿𝗍 𝖲𝗎𝖻 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖶𝗂𝗍𝗁 𝖠 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾 𝖥𝗂𝗅𝖾.

❐ 𝖭𝗈𝗍𝖾 : 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖠𝗇𝖽 𝖲𝖾𝗇𝖽 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾 𝖥𝗂𝗅𝖾 𝖳𝗈 𝖬𝖾𝗋𝗀𝖾 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾𝗌.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
