import os
import json
import shlex
import shutil
import time
import asyncio
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram, get_ffmpeg, get_ffprobe
from Deng_Enxi.Functions.task_queue import task_queue
from Deng_Enxi.Database.rename_db import rename_db


def apply_user_settings_to_cmd(cmd_list: list, user_settings: dict) -> list:
    vcodec = user_settings.get("vcodec", "libx264")
    acodec_raw = user_settings.get("acodec", "Opus")
    abitrate = user_settings.get("abitrate", "48k")
    preset = user_settings.get("preset", "veryfast")
    crf = user_settings.get("crf", 27)
    tune = user_settings.get("tune", "none")

    # Map audio codecs
    if acodec_raw.lower() == "opus":
        acodec = "libopus"
    elif acodec_raw.lower() == "mp3":
        acodec = "libmp3lame"
    elif acodec_raw.lower() == "aac":
        acodec = "aac"
    else:
        acodec = acodec_raw

    # Apply vcodec
    if "-c:v" in cmd_list:
        idx = cmd_list.index("-c:v")
        cmd_list[idx + 1] = vcodec

    # Apply acodec
    if "-c:a" in cmd_list:
        idx = cmd_list.index("-c:a")
        cmd_list[idx + 1] = acodec

    # Apply abitrate
    if "-b:a" in cmd_list:
        idx = cmd_list.index("-b:a")
        cmd_list[idx + 1] = abitrate

    if vcodec == "copy":
        # Remove preset, crf, vf, pix_fmt
        for arg in ["-preset", "-crf", "-vf", "-pix_fmt"]:
            if arg in cmd_list:
                idx = cmd_list.index(arg)
                del cmd_list[idx:idx+2]
    else:
        # Update preset, crf
        if "-preset" in cmd_list:
            idx = cmd_list.index("-preset")
            cmd_list[idx + 1] = preset
        if "-crf" in cmd_list:
            idx = cmd_list.index("-crf")
            cmd_list[idx + 1] = str(crf)

        # Insert tune if not none
        if tune != "none":
            # Insert after preset if possible
            if "-preset" in cmd_list:
                idx = cmd_list.index("-preset")
                cmd_list.insert(idx + 2, "-tune")
                cmd_list.insert(idx + 3, tune)
            else:
                # Append before output file
                out_file_idx = len(cmd_list) - 1
                if cmd_list[-1] == "-y":
                    out_file_idx = len(cmd_list) - 2
                cmd_list.insert(out_file_idx, "-tune")
                cmd_list.insert(out_file_idx + 1, tune)

    return cmd_list


def get_ffcode_template(quality: str) -> str:
    quality = quality.lower().strip()
    if quality in ["1080p", "1080"]:
        return config.FFCODE_1080
    elif quality in ["720p", "720"]:
        return config.FFCODE_720
    elif quality in ["480p", "480"]:
        return config.FFCODE_480
    elif quality in ["360p", "360"]:
        return config.FFCODE_360
    return config.FFCODE_720


def extract_media(message: Message):
    media_msg = None
    if message.reply_to_message:
        reply = message.reply_to_message
        if reply.video or reply.document or reply.animation:
            media_msg = reply
    return media_msg


async def get_video_duration(file_path: str) -> float:
    ffprobe = get_ffprobe()
    if ffprobe and shutil.which(ffprobe):
        cmd = [
            ffprobe,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            file_path
        ]
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            info = json.loads(stdout)
            duration = float(info.get("format", {}).get("duration", 0))
            if duration > 0:
                return duration
        except Exception:
            pass

    # Fallback to ffmpeg -i inspection
    ffmpeg_exe = get_ffmpeg()
    if ffmpeg_exe:
        try:
            process = await asyncio.create_subprocess_exec(
                ffmpeg_exe, "-i", file_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            _, stderr = await process.communicate()
            err_text = stderr.decode(errors="ignore")
            import re
            m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err_text)
            if m:
                h, m, s = m.groups()
                dur = int(h) * 3600 + int(m) * 60 + float(s)
                if dur > 0:
                    return dur
        except Exception:
            pass

    try:
        import cv2
        cap = cv2.VideoCapture(file_path)
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            cap.release()
            if fps > 0 and frame_count > 0:
                return frame_count / fps
    except Exception:
        pass

    return 0.0


def parse_ffmpeg_progress_seconds(content: str) -> float:
    if not content:
        return 0.0

    out_time_ms = None
    out_time_str = None

    for line in content.splitlines():
        line = line.strip()
        if line.startswith("out_time_ms="):
            val = line.split("=", 1)[1].strip()
            if val.isdigit():
                out_time_ms = float(val)
        elif line.startswith("out_time="):
            out_time_str = line.split("=", 1)[1].strip()

    if out_time_ms is not None and out_time_ms > 0:
        return out_time_ms / 1000000.0

    if out_time_str and out_time_str != "N/A":
        parts = out_time_str.split(":")
        try:
            if len(parts) == 3:
                h, m, s = float(parts[0]), float(parts[1]), float(parts[2])
                return h * 3600 + m * 60 + s
            elif len(parts) == 2:
                m, s = float(parts[0]), float(parts[1])
                return m * 60 + s
        except Exception:
            pass

    return 0.0


async def monitor_ffmpeg_progress(process, progress_file, total_duration, sts, quality, start_time):
    while process.returncode is None:
        if os.path.exists(progress_file) and total_duration > 0:
            try:
                with open(progress_file, "r") as f:
                    content = f.read()
                current_sec = parse_ffmpeg_progress_seconds(content)
                if current_sec > 0:
                    await progress_for_pyrogram(
                        current=int(current_sec),
                        total=int(total_duration),
                        ud_type="Encoding",
                        message=sts,
                        start=start_time,
                        mode=f"Encode ({quality})"
                    )
            except Exception:
                pass
        await asyncio.sleep(3)


@app.on_message(filters.command(["1080p", "720p", "480p", "360p", "encode"], prefixes=config.COMMAND_PREFIXES))
async def encode_cmd(client: Client, message: Message):
    cmd_name = message.command[0].lower() if message.command else "encode"

    quality = cmd_name
    if cmd_name == "encode":
        args = message.text.split()[1:] if message.text else []
        if args and any(res in args[0].lower() for res in ["1080", "720", "480", "360"]):
            quality = args[0].lower()
            if not quality.endswith("p"):
                quality += "p"
        else:
            quality = "720p"

    if quality not in ["1080p", "1080", "720p", "720", "480p", "480", "360p", "360"]:
        quality = "720p"

    if not quality.endswith("p"):
        quality += "p"

    media_msg = extract_media(message)

    if not media_msg:
        return await message.reply_text(
            "**Encode Commands Usage:**\n\n"
            "• Reply to a video/file message with `/1080p`, `/720p`, `/480p`, `/360p`, or `/encode [quality]`.\n"
            "• Example: Reply to a video with `/1080p` or `/encode 1080p`."
        )

    sts = await message.reply_text("⏳ Downloading video for encoding...")

    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task(f"Encode ({quality})", user_id, user_name, sts):
        msg_id = message.id
        temp_dir = os.path.join("downloads", f"encode_{user_id}_{msg_id}")
        os.makedirs(temp_dir, exist_ok=True)

        input_path = None
        output_path = os.path.join(temp_dir, f"encoded_{quality}.mp4")
        progress_file = os.path.join(temp_dir, "progress.txt")

        try:
            c_time = time.time()
            input_path = await client.download_media(
                media_msg,
                file_name=os.path.join(temp_dir, "input_video"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading", sts, c_time, f"Encode ({quality})")
            )

            if not input_path or not os.path.exists(input_path):
                return await sts.edit_text("❌ Failed to download input video.")

            await sts.edit_text(f"⏳ Encoding video to **{quality}**... Please wait.")

            total_duration = await get_video_duration(input_path)

            user_settings = await rename_db.get_user_settings(user_id)

            template = get_ffcode_template(quality)
            cmd_str = template.format(input_path, progress_file, output_path)
            cmd_list = shlex.split(cmd_str)

            cmd_list = apply_user_settings_to_cmd(cmd_list, user_settings)

            if cmd_list and cmd_list[0] == "ffmpeg":
                cmd_list[0] = get_ffmpeg()

            e_time = time.time()
            process = await asyncio.create_subprocess_exec(
                *cmd_list,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            monitor_task = asyncio.create_task(
                monitor_ffmpeg_progress(process, progress_file, total_duration, sts, quality, e_time)
            )

            stdout, stderr = await process.communicate()

            monitor_task.cancel()
            try:
                await monitor_task
            except asyncio.CancelledError:
                pass

            if process.returncode != 0 or not os.path.exists(output_path):
                error_msg = stderr.decode() if stderr else "Unknown error"
                return await sts.edit_text(f"❌ Encoding failed:\n`{error_msg[-300:]}`")

            await sts.edit_text(f"⏳ Uploading **{quality}** encoded video...")

            caption = f"🎬 **Encoded Video ({quality})**"
            u_time = time.time()
            file_size = os.path.getsize(output_path)

            from Deng_Enxi.Functions.gdrive import is_gdrive_configured, upload_to_gdrive
            if file_size >= 2 * 1024 * 1024 * 1024 and await is_gdrive_configured(user_id):
                gdrive_url = await upload_to_gdrive(output_path, user_id, sts, u_time)
                await message.reply_text(f"📁 **Encoded Video ({quality}) Uploaded to Google Drive:**\n{gdrive_url}")
                await sts.delete()
                return

            from Deng_Enxi.Functions.splitter import split_file_if_needed
            parts = await split_file_if_needed(output_path)
            is_split = len(parts) > 1

            from Deng_Enxi.Database.rename_db import rename_db
            rexbots = rename_db
            user_settings = await rexbots.get_user_settings(user_id)
            send_as_setting = user_settings.get("send_as", "Document").lower() if user_settings else "document"

            for part_idx, part_path in enumerate(parts, 1):
                p_caption = f"{caption}\n\n**Part {part_idx}/{len(parts)}**" if is_split else caption
                if send_as_setting == "document":
                    await message.reply_document(
                        document=part_path,
                        caption=p_caption,
                        progress=progress_for_pyrogram,
                        progress_args=("Uploading", sts, u_time, f"Encode ({quality})")
                    )
                else:
                    await message.reply_video(
                        video=part_path,
                        caption=p_caption,
                        progress=progress_for_pyrogram,
                        progress_args=("Uploading", sts, u_time, f"Encode ({quality})")
                    )

                if is_split and part_path != output_path and os.path.exists(part_path):
                    try:
                        os.remove(part_path)
                    except Exception:
                        pass
            await sts.delete()

        except Exception as e:
            await sts.edit_text(f"❌ Error during encoding: `{e}`")

        finally:
            if os.path.exists(temp_dir):
                try:
                    shutil.rmtree(temp_dir, ignore_errors=True)
                except Exception:
                    pass


__module__ = "Encode"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖤𝗇𝖼𝗈𝖽𝖾
───────────────────────

 ✧ /1080p : 𝖤𝗇𝖼𝗈𝖽𝖾 𝖵𝗂𝖽𝖾𝗈 𝖳𝗈 1080𝗉 𝖱𝖾𝗌𝗈𝗅𝗎𝗍𝗂𝗈𝗇.
 ✧ /720p : 𝖤𝗇𝖼𝗈𝖽𝖾 𝖵𝗂𝖽𝖾𝗈 𝖳𝗈 720𝗉 𝖱𝖾𝗌𝗈𝗅𝗎𝗍𝗂𝗈𝗇.
 ✧ /480p : 𝖤𝗇𝖼𝗈𝖽𝖾 𝖵𝗂𝖽𝖾𝗈 𝖳𝗈 480𝗉 𝖱𝖾𝗌𝗈𝗅𝗎𝗍𝗂𝗈𝗇.
 ✧ /360p : 𝖤𝗇𝖼𝗈𝖽𝖾 𝖵𝗂𝖽𝖾𝗈 𝖳𝗈 360𝗉 𝖱𝖾𝗌𝗈𝗅𝗎𝗍𝗂𝗈𝗇.
 ✧ /encode : 𝖤𝗇𝖼𝗈𝖽𝖾 𝖵𝗂𝖽𝖾𝗈 𝖳𝗈 𝖳𝖺𝗋𝗀𝖾𝗍 𝖱𝖾𝗌𝗈𝗅𝗎𝗍𝗂𝗈𝗇 𝖣𝖾𝖿𝖺𝗎𝗅𝗍 720𝗉.

❐ 𝖭𝗈𝗍𝖾 : 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖵𝗂𝖽𝖾𝗈 𝖮𝗋 𝖥𝗂𝗅𝖾 𝖬𝖾𝗌𝗌𝖺𝗀𝖾 𝖶𝗂𝗍𝗁 𝖠𝗇𝗒 𝖮𝖿 𝖳𝗁𝖾 𝖠𝖻𝗈𝗏𝖾 𝖢𝗈𝗆𝗆𝖺𝗇𝖽𝗌.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
