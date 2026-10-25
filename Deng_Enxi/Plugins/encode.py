import os
import re
import json
import shlex
import shutil
import time
import asyncio
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.downloader import download_http_file
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram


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


def extract_media_and_url(message: Message):
    args = message.text.split()[1:] if message.text else []

    url = None
    media_msg = None

    time_args = []
    for arg in args:
        if re.match(r'^https?://[^\s]+$', arg):
            url = arg
        else:
            time_args.append(arg)

    if not url and message.reply_to_message:
        reply = message.reply_to_message
        if reply.video or reply.document or reply.animation:
            media_msg = reply
        elif reply.text:
            url_match = re.search(r'(https?://[^\s]+)', reply.text)
            if url_match:
                url = url_match.group(1)

    return media_msg, url, time_args


async def get_video_duration(file_path: str) -> float:
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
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


@app.on_message(filters.command(["360p", "480p", "720p", "encode"], prefixes=config.COMMAND_PREFIXES))
async def encode_cmd(client: Client, message: Message):
    cmd_name = message.command[0].lower() if message.command else "encode"

    quality = cmd_name
    if cmd_name == "encode":
        args = message.text.split()[1:] if message.text else []
        if args and any(res in args[0].lower() for res in ["1080", "720", "480", "360"]):
            quality = args[0].lower()
        else:
            quality = "720p"

    if quality not in ["1080p", "1080", "720p", "720", "480p", "480", "360p", "360"]:
        quality = "720p"

    media_msg, url, _ = extract_media_and_url(message)

    if not media_msg and not url:
        return await message.reply_text(
            "**Encode Commands Usage:**\n\n"
            "• Reply to a video/file or send a URL with `/360p`, `/480p`, `/720p`, or `/encode`.\n"
            "• Example: `/720p https://example.com/video.mp4` or reply to a video with `/720p`."
        )

    sts = await message.reply_text("⏳ Downloading video for encoding...")

    user_id = message.from_user.id if message.from_user else "default"
    msg_id = message.id
    temp_dir = os.path.join("downloads", f"encode_{user_id}_{msg_id}")
    os.makedirs(temp_dir, exist_ok=True)

    input_path = None
    output_path = os.path.join(temp_dir, f"encoded_{quality}.mp4")
    progress_file = os.path.join(temp_dir, "progress.txt")

    try:
        c_time = time.time()
        if media_msg:
            input_path = await client.download_media(
                media_msg,
                file_name=os.path.join(temp_dir, "input_video"),
                progress=progress_for_pyrogram,
                progress_args=("Downloading", sts, c_time, f"Encode ({quality})")
            )
        elif url:
            input_path = await download_http_file(
                url,
                dest_dir=temp_dir,
                custom_filename="input_video.mp4",
                progress=progress_for_pyrogram,
                progress_args=("Downloading", sts, c_time, f"Encode ({quality})")
            )

        if not input_path or not os.path.exists(input_path):
            return await sts.edit_text("❌ Failed to download input video.")

        await sts.edit_text(f"⏳ Encoding video to **{quality}**... Please wait.")

        total_duration = await get_video_duration(input_path)

        template = get_ffcode_template(quality)
        cmd_str = template.format(input_path, progress_file, output_path)
        cmd_list = shlex.split(cmd_str)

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

        from Deng_Enxi.Functions.splitter import split_file_if_needed
        parts = await split_file_if_needed(output_path)
        is_split = len(parts) > 1

        for part_idx, part_path in enumerate(parts, 1):
            p_caption = f"{caption}\n\n**Part {part_idx}/{len(parts)}**" if is_split else caption
            if is_split:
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
__help__ = """**Video Encoding Commands**

- `/360p`: Encode video to 360p resolution.
- `/480p`: Encode video to 480p resolution.
- `/720p`: Encode video to 720p resolution.
- `/encode [quality]`: Encode video to target resolution (default: 720p).

**Usage:** Reply to a video/file message or pass a video link directly with any of the above commands.
"""
