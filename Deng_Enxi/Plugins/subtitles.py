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

async def resolve_video_and_subtitle(client: Client, message: Message):
    """
    Extracts video and subtitle sources from the message or replied message.
    Returns (video_media_msg, subtitle_media_msg)
    """
    video_source = None
    sub_source = None

    reply = message.reply_to_message

    if reply:
        reply_media = reply.video or reply.document or reply.animation
        if reply_media:
            video_source = reply

    curr_media = message.document or message.audio
    if curr_media:
        sub_source = message

    return video_source, sub_source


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

    msg = await message.reply_text("Downloading video and subtitle files...")

    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task("Hard Subtitle", user_id, user_name, msg):
        video_path = None
        sub_path = None
        output_path = None
        temp_dir = os.path.join("downloads", f"sub_{message.from_user.id}")
        os.makedirs(temp_dir, exist_ok=True)

        try:
            c_time = time.time()
            video_path = await client.download_media(
                video_msg,
                file_name=os.path.join(temp_dir, "input_video"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Video", msg, c_time, "HardSub")
            )

            s_time = time.time()
            sub_path = await client.download_media(
                sub_msg,
                file_name=os.path.join(temp_dir, "input_sub"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Subtitle", msg, s_time, "HardSub")
            )

            if not video_path or not os.path.exists(video_path):
                return await msg.edit_text("Failed to download input video.")
            if not sub_path or not os.path.exists(sub_path):
                return await msg.edit_text("Failed to download subtitle file.")

            await msg.edit_text("⏳ Burning hard subtitles into video... Please wait.")

            output_path = os.path.join(temp_dir, f"hardsub_{message.from_user.id}.mp4")

            escaped_sub_path = sub_path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")

            cmd = [
                get_ffmpeg(), "-y",
                "-i", video_path,
                "-vf", f"subtitles='{escaped_sub_path}'",
                "-pix_fmt", "yuv420p",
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
            file_size = os.path.getsize(output_path)

            from Deng_Enxi.Functions.gdrive import is_gdrive_configured, upload_to_gdrive
            if file_size >= 2 * 1024 * 1024 * 1024 and await is_gdrive_configured(user_id):
                gdrive_url = await upload_to_gdrive(output_path, user_id, msg, u_time)
                await message.reply_text(f"📁 **Hardsubbed Video Uploaded to Google Drive:**\n{gdrive_url}")
                await msg.delete()
                return

            from Deng_Enxi.Functions.splitter import split_file_if_needed
            parts = await split_file_if_needed(output_path)
            is_split = len(parts) > 1

            from Deng_Enxi.Database.rename_db import rename_db
            rexbots = rename_db
            user_settings = await rexbots.get_user_settings(user_id)
            send_as_setting = user_settings.get("send_as", "Document").lower() if user_settings else "document"

            for part_idx, part_path in enumerate(parts, 1):
                p_caption = f"Hardsubbed Video\n\n**Part {part_idx}/{len(parts)}**" if is_split else "Hardsubbed Video"
                if send_as_setting == "document":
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
        video_path = None
        sub_path = None
        output_path = None
        temp_dir = os.path.join("downloads", f"sub_{message.from_user.id}")
        os.makedirs(temp_dir, exist_ok=True)

        try:
            c_time = time.time()
            video_path = await client.download_media(
                video_msg,
                file_name=os.path.join(temp_dir, "input_video"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading Video", msg, c_time, "SoftSub")
            )

            s_time = time.time()
            sub_path = await client.download_media(
                sub_msg,
                file_name=os.path.join(temp_dir, "input_sub"),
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
                get_ffmpeg(), "-y",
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
            file_size = os.path.getsize(output_path)

            from Deng_Enxi.Functions.gdrive import is_gdrive_configured, upload_to_gdrive
            if file_size >= 2 * 1024 * 1024 * 1024 and await is_gdrive_configured(user_id):
                gdrive_url = await upload_to_gdrive(output_path, user_id, msg, u_time)
                await message.reply_text(f"📁 **Softsubbed Video Uploaded to Google Drive:**\n{gdrive_url}")
                await msg.delete()
                return

            from Deng_Enxi.Functions.splitter import split_file_if_needed
            parts = await split_file_if_needed(output_path)
            is_split = len(parts) > 1

            from Deng_Enxi.Database.rename_db import rename_db
            rexbots = rename_db
            user_settings = await rexbots.get_user_settings(user_id)
            send_as_setting = user_settings.get("send_as", "Document").lower() if user_settings else "document"

            for part_idx, part_path in enumerate(parts, 1):
                p_caption = f"Softsubbed Video\n\n**Part {part_idx}/{len(parts)}**" if is_split else "Softsubbed Video"
                if send_as_setting == "document":
                    await message.reply_document(
                        document=part_path,
                        caption=p_caption,
                        progress=progress_for_pyrogram,
                        progress_args=("Uploading", msg, u_time, "SoftSub")
                    )
                else:
                    await message.reply_video(
                        video=part_path,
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
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾𝗌
───────────────────────

 ✧ /hsub : 𝖧𝖺𝗋𝖽 𝖲𝗎𝖻 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖶𝗂𝗍𝗁 𝖠 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾 𝖥𝗂𝗅𝖾.
 ✧ /ssub : 𝖲𝗈𝖿𝗍 𝖲𝗎𝖻 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖶𝗂𝗍𝗁 𝖠 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾 𝖥𝗂𝗅𝖾.

❐ 𝖭𝗈𝗍𝖾 : 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖠𝗇𝖽 𝖲𝖾𝗇𝖽 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾 𝖥𝗂𝗅𝖾 𝖳𝗈 𝖬𝖾𝗋𝗀𝖾 𝖲𝗎𝖻𝗍𝗂𝗍𝗅𝖾𝗌.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
