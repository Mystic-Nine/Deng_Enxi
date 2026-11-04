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



LOOKAHEAD_CAP = 20
X264_LOOKAHEAD = {
    "ultrafast": 0, "superfast": 0, "veryfast": 10, "faster": 20,
    "fast": 30, "medium": 40, "slow": 50, "slower": 60, "veryslow": 60,
}

VALID_TUNES = {
    "libx264": ("film", "animation", "grain", "stillimage", "fastdecode", "zerolatency"),
    "libx265": ("film", "animation", "grain", "fastdecode", "zerolatency"),
}
NO_BITRATE_CODECS = ("copy", "flac", "alac", "pcm_s16le")
VIDEO_LABELS = {"libx264": "H.264", "libx265": "H.265 (HEVC)", "copy": "Copy"}
AUDIO_LABELS = {"libopus": "Opus", "libmp3lame": "MP3", "aac": "AAC", "copy": "Copy"}


def apply_user_settings_to_cmd(cmd_list, settings):
    acodec_raw = settings.get("acodec", "").lower()
    audio_codec = None
    if acodec_raw == "opus":
        audio_codec = "libopus"
    elif acodec_raw == "mp3":
        audio_codec = "libmp3lame"
    elif acodec_raw:
        audio_codec = acodec_raw

    vcodec = settings.get("vcodec")
    preset = settings.get("preset")
    crf = settings.get("crf")
    tune = settings.get("tune")
    abitrate = settings.get("abitrate")

    res = []
    i = 0
    while i < len(cmd_list):
        arg = cmd_list[i]

        if arg == "-c:v" or arg == "-vcodec":
            res.append(arg)
            res.append(str(vcodec) if vcodec else cmd_list[i+1])
            i += 2
            continue

        if arg == "-c:a" or arg == "-acodec":
            res.append(arg)
            res.append(str(audio_codec) if audio_codec else cmd_list[i+1])
            i += 2
            continue

        if arg == "-b:a":
            res.append(arg)
            res.append(str(abitrate) if abitrate else cmd_list[i+1])
            i += 2
            continue

        if arg == "-preset":
            if vcodec == "copy":
                i += 2
                continue
            res.append(arg)
            res.append(str(preset) if preset else cmd_list[i+1])
            i += 2
            continue

        if arg == "-crf":
            if vcodec == "copy":
                i += 2
                continue
            res.append(arg)
            res.append(str(crf) if crf else cmd_list[i+1])
            i += 2
            continue

        if arg == "-vf" or arg == "-filter:v":
            if vcodec == "copy":
                i += 2
                continue
            res.append(arg)
            res.append(cmd_list[i+1])
            i += 2
            continue

        if arg == "-pix_fmt":
            if vcodec == "copy":
                i += 2
                continue
            res.append(arg)
            res.append(cmd_list[i+1])
            i += 2
            continue

        res.append(arg)
        i += 1

    if tune and str(tune).lower() != "none" and vcodec != "copy":
        if "-c:v" in res:
            idx = res.index("-c:v") + 2
            res.insert(idx, "-tune")
            res.insert(idx + 1, str(tune))

    return res

def _number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default

async def media_info(path):
    try:
        process = await asyncio.create_subprocess_exec(
            "ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", path,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            stdout, _ = await asyncio.wait_for(process.communicate(), timeout=30)
        except asyncio.TimeoutError:
            process.kill()
            return {}
        return json.loads(stdout.decode()) if process.returncode == 0 else {}
    except Exception as e:
        return {}

def parse_media(info):
    streams = info.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    duration = _number(info.get("format", {}).get("duration")) or _number(video.get("duration"))
    return {
        "duration": duration,
        "width": int(video.get("width") or 0),
        "height": int(video.get("height") or 0),
        "audio_channels": [
            int(s.get("channels") or 0) for s in streams if s.get("codec_type") == "audio"
        ],
    }

def get_file_size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0

def _video_args(codec, preset, tune, threads):
    args = []
    if tune in VALID_TUNES.get(codec, ()):
        args += ["-tune", tune]
    if codec == "libx264" and X264_LOOKAHEAD.get(preset, 40) > LOOKAHEAD_CAP:
        args += ["-x264-params", f"rc-lookahead={LOOKAHEAD_CAP}"]
    if codec == "libx265":
        params = "log-level=error"
        if threads:
            params = f"pools={threads}:frame-threads={min(threads, 2)}:{params}"
        args += ["-x265-params", params]
    return args

def _audio_args(codec, bitrate, channels):
    if codec == "copy":
        return ["-c:a", "copy"]
    args = ["-c:a", codec]
    if codec not in NO_BITRATE_CODECS:
        args += ["-b:a", bitrate]
    for index, count in enumerate(channels):
        if count == 6:
            args += [f"-filter:a:{index}", "channelmap=channel_layout=5.1"]
        if count > 2 and codec == "libmp3lame":
            args += [f"-ac:a:{index}", "2"]
        elif count > 6 and codec == "libvorbis":
            args += [f"-ac:a:{index}", "6"]
    return args

def build_command(src, dst, settings, audio_channels):
    codec = settings.get("codec", "libx264")
    preset = settings.get("preset", "veryfast")
    res_str = str(settings.get("resolution", "854x480"))
    if ":" in res_str:
        height_val = res_str.split(":")[-1]
    else:
        height_val = res_str.split("x")[-1]
    try:
        height = int(height_val)
    except ValueError:
        height = 480
    threads = 0
    thread_args = ["-threads", str(threads)] if threads else []
    scale = (
        f"scale=w='if(gte(iw,ih),-2,min({height},iw))':"
        f"h='if(gte(iw,ih),min({height},ih),-2)',format=yuv420p"
    )

    cmd = []
    cmd += [
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-nostats", "-progress", "pipe:1",
        *thread_args, "-i", src,
        "-map", "0:v:0", "-map", "0:a?", "-map", "0:s?", "-map", "0:t?",
        "-vf", scale,
        "-c:v", codec, "-crf", str(settings.get("crf", "27")), "-preset", preset,
        *_video_args(codec, preset, settings.get("tune", "none"), threads),
        *thread_args,
        *_audio_args(settings.get("audio_codec", "libopus"), str(settings.get("audio_bitrate", "48k")), audio_channels),
        "-c:s", "copy", "-c:t", "copy", "-max_muxing_queue_size", "1024", "-metadata", "title=", "-y", dst,
    ]
    return cmd




def extract_media(message: Message):
    media_msg = None
    if message.reply_to_message:
        reply = message.reply_to_message
        if reply.video or reply.document or reply.animation:
            media_msg = reply
    return media_msg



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
            "**Encode Commands Usage:**\n\n" \

            "• Reply to a video/file message with `/1080p`, `/720p`, `/480p`, `/360p`, or `/encode [quality]`.\n" \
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

            media_info_data = await media_info(input_path)
            parsed_media = parse_media(media_info_data)
            total_duration = parsed_media.get("duration", 0.0)
            audio_channels = parsed_media.get("audio_channels", [])

            user_settings = await rename_db.get_user_settings(user_id)
            if not user_settings:
                user_settings = {}

            # Map quality to height
            height = int(quality.replace("p", ""))

            # Adjust audio codec logic from user_settings (acodec -> audio_codec)
            acodec_raw = user_settings.get("acodec", "Opus")
            if acodec_raw.lower() == "opus":
                audio_codec = "libopus"
            elif acodec_raw.lower() == "mp3":
                audio_codec = "libmp3lame"
            elif acodec_raw.lower() == "aac":
                audio_codec = "aac"
            else:
                audio_codec = acodec_raw

            settings = {
                "codec": user_settings.get("vcodec", "libx264"),
                "preset": user_settings.get("preset", "veryfast"),
                "crf": user_settings.get("crf", 27),
                "tune": user_settings.get("tune", "none"),
                "audio_codec": audio_codec,
                "audio_bitrate": user_settings.get("abitrate", "48k"),
                "resolution": f"scale=-2:{height}" if height else "854x480"
            }
            if height:
               settings["resolution"] = f"scale=-2:{height}"
            else:
               settings["resolution"] = "854x480"

            # Use build_command to apply the complex mappings
            cmd_list = build_command(input_path, output_path, settings, audio_channels)

            # Use apply_user_settings_to_cmd to apply logic like removing preset for copy
            # We map user_settings again slightly so the apply function works
            raw_user_settings = {
                "vcodec": user_settings.get("vcodec", "libx264"),
                "acodec": user_settings.get("acodec", "Opus"),
                "abitrate": user_settings.get("abitrate", "48k"),
                "preset": user_settings.get("preset", "veryfast"),
                "crf": user_settings.get("crf", 27),
                "tune": user_settings.get("tune", "none")
            }
            cmd_list = apply_user_settings_to_cmd(cmd_list, raw_user_settings)

            if cmd_list and cmd_list[0] == "ffmpeg":
                cmd_list[0] = get_ffmpeg()

            e_time = time.time()
            process = await asyncio.create_subprocess_exec(
                *cmd_list,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            # We don't have monitor_ffmpeg_progress anymore, but we can read progress from pipe if we set -progress pipe:1
            # But earlier code used -progress pipe:1 in build_command and no progress update here.
            # I'll just wait for it.


            async def _read_progress(stream, state):
                async for raw in stream:
                    key, _, value = raw.decode(errors="ignore").strip().partition("=")
                    state[key] = value

            state = {}
            reader = asyncio.ensure_future(_read_progress(process.stdout, state))

            async def monitor():
                while process.returncode is None:
                    if total_duration > 0:
                        microseconds = state.get("out_time_us") or state.get("out_time_ms") or "0"
                        current_sec = int(microseconds) / 1_000_000 if microseconds.lstrip("-").isdigit() else 0.0
                        if current_sec > 0:
                            await progress_for_pyrogram(
                                current=int(current_sec),
                                total=int(total_duration),
                                ud_type="Encoding",
                                message=sts,
                                start=e_time,
                                mode=f"Encode ({quality})"
                            )
                    await asyncio.sleep(3)




            monitor_task = asyncio.ensure_future(monitor())

            # Read stderr
            async def _read_stderr(stream):
                output = b""
                async for chunk in stream:
                    output += chunk
                return output

            stderr_task = asyncio.ensure_future(_read_stderr(process.stderr))

            # Use process.wait() instead of communicate() to avoid concurrent read errors
            # since reader is already reading process.stdout

            try:
                await asyncio.wait({monitor_task, reader, stderr_task, asyncio.ensure_future(process.wait())}, return_when=asyncio.ALL_COMPLETED)
            except Exception:
                pass

            monitor_task.cancel()

            stderr_data = stderr_task.result() if stderr_task.done() else b""

            if process.returncode != 0 or not os.path.exists(output_path):
                error_msg = stderr_data.decode(errors="ignore") if stderr_data else "Unknown error"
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
