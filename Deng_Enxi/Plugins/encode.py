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
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram
from Deng_Enxi.Functions.task_queue import task_queue
from Deng_Enxi.Database.rename_db import rename_db

rexbots = rename_db


def build_ffmpeg_command_from_settings(input_path: str, output_path: str, progress_file: str, settings: dict, override_quality: str = None) -> list:
    res = override_quality if override_quality else settings.get("resolution", "480p")
    crf = settings.get("crf", 27)
    preset = settings.get("preset", "veryfast")
    tune = settings.get("tune", "none")
    vcodec = settings.get("vcodec", "libx264")
    acodec = settings.get("acodec", "Opus")
    abitrate = settings.get("abitrate", "48k")

    acodec_map = {
        "opus": "libopus",
        "aac": "aac",
        "mp3": "libmp3lame",
        "copy": "copy"
    }
    ffmpeg_acodec = acodec_map.get(str(acodec).lower(), "aac")

    res_map = {
        "1080p": "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
        "720p": "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
        "480p": "scale=854:480:force_original_aspect_ratio=decrease,pad=854:480:(ow-iw)/2:(oh-ih)/2",
        "360p": "scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2",
    }
    vf_scale = res_map.get(str(res).lower(), res_map["480p"])

    cmd = ["ffmpeg", "-y", "-i", input_path]

    if str(vcodec).lower() == "copy":
        cmd.extend(["-c:v", "copy"])
    else:
        cmd.extend(["-c:v", str(vcodec), "-crf", str(crf), "-preset", str(preset)])
        if str(tune).lower() != "none":
            cmd.extend(["-tune", str(tune)])
        cmd.extend(["-vf", vf_scale])

    cmd.extend(["-c:a", ffmpeg_acodec])
    if ffmpeg_acodec != "copy":
        cmd.extend(["-b:a", str(abitrate)])

    cmd.extend(["-map", "0:v?", "-map", "0:a?", "-progress", progress_file, output_path])
    return cmd


def extract_media(message: Message):
    media_msg = None
    if message.reply_to_message:
        reply = message.reply_to_message
        if reply.video or reply.document or reply.animation:
            media_msg = reply
    return media_msg


async def get_video_duration(file_path: str) -> float:
    if not file_path or not os.path.exists(file_path):
        return 0.0

    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        cmd = [
            ffprobe,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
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
            format_info = info.get("format", {})
            duration_str = format_info.get("duration")
            if duration_str and duration_str != "N/A":
                dur = float(duration_str)
                if dur > 0:
                    return dur

            for stream in info.get("streams", []):
                s_dur = stream.get("duration")
                if s_dur and s_dur != "N/A":
                    dur = float(s_dur)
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
    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"
    user_settings = await rexbots.get_user_settings(user_id) if user_id else {}

    cmd_name = message.command[0].lower() if message.command else "encode"

    override_quality = None
    if cmd_name in ["1080p", "720p", "480p", "360p"]:
        override_quality = cmd_name
    elif cmd_name == "encode":
        args = message.text.split()[1:] if message.text else []
        if args and any(res in args[0].lower() for res in ["1080", "720", "480", "360"]):
            q = args[0].lower()
            if not q.endswith("p"):
                q += "p"
            override_quality = q

    quality = override_quality if override_quality else user_settings.get("resolution", "480p")

    media_msg = extract_media(message)

    if not media_msg:
        return await message.reply_text(
            "**Encode Commands Usage:**\n\n"
            "• Reply to a video/file message with `/1080p`, `/720p`, `/480p`, `/360p`, or `/encode [quality]`.\n"
            "• Example: Reply to a video with `/1080p` or `/encode 1080p`."
        )

    sts = await message.reply_text("⏳ Downloading video for encoding...")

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

            cmd_list = build_ffmpeg_command_from_settings(input_path, output_path, progress_file, user_settings, override_quality=override_quality)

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

            send_as = user_settings.get("send_as", "Document")

            for part_idx, part_path in enumerate(parts, 1):
                p_caption = f"{caption}\n\n**Part {part_idx}/{len(parts)}**" if is_split else caption
                part_dur = await get_video_duration(part_path) if os.path.exists(part_path) else total_duration
                if is_split or send_as.lower() == "document":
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
                        duration=int(part_dur) if part_dur > 0 else None,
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
__help__ = """**Video Encoding Commands**

- `/1080p`: Encode video to 1080p resolution.
- `/720p`: Encode video to 720p resolution.
- `/480p`: Encode video to 480p resolution.
- `/360p`: Encode video to 360p resolution.
- `/encode [quality]`: Encode video to target resolution (uses user resolution setting if not specified).

**Usage:** Reply to a video/file message with any of the above commands.
"""
