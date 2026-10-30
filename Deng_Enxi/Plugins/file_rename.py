import os
import re
import json
import time
import shutil
import asyncio
import logging
import uuid
from datetime import datetime
from PIL import Image
from pyrogram import filters
from pyrogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup
from concurrent.futures import ThreadPoolExecutor
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram, humanbytes, convert
from Deng_Enxi.Plugins.marge import user_sessions as marge_sessions
from Deng_Enxi.Database.rename_db import rename_db
from Deng_Enxi.Database.metadata_db import metadata_db
rexbots = rename_db
from config import Config
from Deng_Enxi import app
from Deng_Enxi.Functions.task_queue import task_queue
from functools import wraps

Semaphore = asyncio.Semaphore(3)
chat_data_cache = {}
thread_pool = ThreadPoolExecutor(max_workers=4)

logger = logging.getLogger(__name__)

# ========== Decorators ==========

def check_ban(func):
    @wraps(func)
    async def wrapper(client, message, *args, **kwargs):
        user_id = message.from_user.id
        user = await rexbots.col.find_one({"_id": user_id})
        if user and user.get("ban_status", {}).get("is_banned", False):
            support_link = getattr(Config, "SUPPORT_CHAT_LINK", "https://t.me/Rare_Bots_Support")
            keyboard = InlineKeyboardMarkup(
                [[InlineKeyboardButton("Cᴏɴᴛᴀᴄᴛ ʜᴇʀᴇ...!!", url=support_link)]]
            )
            return await message.reply_text(
                "Wᴛғ ʏᴏᴜ ᴀʀᴇ ʙᴀɴɴᴇᴅ ғʀᴏᴍ ᴜsɪɴɢ ᴍᴇ ʙʏ ᴏᴜʀ ᴀᴅᴍɪɴ/ᴏᴡɴᴇʀ . Iғ ʏᴏᴜ ᴛʜɪɴᴋs ɪᴛ's ᴍɪsᴛᴀᴋᴇ ᴄʟɪᴄᴋ ᴏɴ ᴄᴏɴᴛᴀᴄᴛ ʜᴇʀᴇ...!!",
                reply_markup=keyboard
            )
        return await func(client, message, *args, **kwargs)
    return wrapper

async def check_user_premium(user_id):
    """Check if user has premium access - handles missing method gracefully"""
    try:
        if hasattr(rexbots, 'has_premium_access'):
            return await rexbots.has_premium_access(user_id)
        else:
            user_data = await rexbots.col.find_one({"_id": user_id})
            if not user_data:
                return False

            premium_data = user_data.get("premium", {})
            is_premium = premium_data.get("is_premium", False)
            expiry_date = premium_data.get("expiry_date")

            if is_premium and expiry_date:
                if isinstance(expiry_date, datetime):
                    return expiry_date > datetime.utcnow()
                else:
                    return True

            return is_premium
    except Exception as e:
        logger.error(f"Error checking premium status: {e}")
        return False

active_sequences = {}
message_ids = {}
renaming_operations = {}

def detect_quality(file_name):
    quality_order = {"360p": 0, "480p": 1, "720p": 2, "1080p": 3, "1440p": 4, "2160p": 5, "4k": 6}
    match = re.search(r"(360p|480p|720p|1080p|1440p|2160p|4k)\b", file_name, re.IGNORECASE)
    return quality_order.get(match.group(1).lower(), 7) if match else 7

async def detect_duration(file_path):
    """Detect the duration of a video or audio file using ffprobe and fallbacks."""
    if not file_path or not os.path.exists(file_path):
        return 0

    ffprobe = shutil.which('ffprobe')
    if ffprobe:
        cmd = [
            ffprobe,
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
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
            format_info = info.get('format', {})
            duration_str = format_info.get('duration')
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
        except Exception as e:
            logger.error(f"Duration detection error in ffprobe: {e}")

    try:
        import cv2
        cap = cv2.VideoCapture(file_path)
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            cap.release()
            if fps > 0 and frame_count > 0:
                return frame_count / fps
    except Exception as e:
        logger.error(f"Duration detection error in cv2: {e}")

    return 0

def extract_episode_number(filename):
    if not filename:
        return None

    quality_and_year_indicators = [
        r'\d{2,4}[pP]',
        r'\dK',
        r'HD(?:RIP)?',
        r'WEB(?:-)?DL',
        r'BLURAY',
        r'X264',
        r'X265',
        r'HEVC',
        r'FHD',
        r'UHD',
        r'HDR',
        r'H\.264', r'H\.265',
        r'(?:19|20)\d{2}',
        r'Multi(?:audio)?',
        r'Dual(?:audio)?',
    ]
    quality_pattern_for_exclusion = r'(?:' + '|'.join([f'(?:[\\s._-]*{ind})' for ind in quality_and_year_indicators]) + r')'

    patterns = [
        re.compile(r'S\d+[.-_]?E(\d+)', re.IGNORECASE),
        re.compile(r'(?:Episode|EP)[\s._-]*(\d+)', re.IGNORECASE),
        re.compile(r'\bE(\d+)\b', re.IGNORECASE),
        re.compile(r'[\[\(]E(\d+)[\]\)]', re.IGNORECASE),
        re.compile(r'\b(\d+)\s*of\s*\d+\b', re.IGNORECASE),

        re.compile(
            r'(?:^|[^0-9A-Z])'
            r'(\d{1,4})'
            r'(?:[^0-9A-Z]|$)'
            r'(?!' + quality_pattern_for_exclusion + r')'
            , re.IGNORECASE
        ),
    ]

    for i, pattern in enumerate(patterns):
        matches = pattern.findall(filename)
        if matches:
            for match in matches:
                try:
                    if isinstance(match, tuple):
                        episode_str = match[0]
                    else:
                        episode_str = match

                    episode_num = int(episode_str)

                    if 1 <= episode_num <= 9999:
                        if episode_num in [360, 480, 720, 1080, 1440, 2160, 2020, 2021, 2022, 2023, 2024, 2025]:
                            if re.search(r'\b' + str(episode_num) + r'(?:p|K|HD|WEB|BLURAY|X264|X265|HEVC|Multi|Dual)\b', filename, re.IGNORECASE) or \
                                re.search(r'\b(?:19|20)\d{2}\b', filename, re.IGNORECASE) and len(str(episode_num)) == 4:
                                continue

                        return episode_num
                except ValueError:
                    continue

    return None

def extract_season_number(filename):
    if not filename:
        return None

    quality_and_year_indicators = [
        r'\d{2,4}[pP]',
        r'\dK',
        r'HD(?:RIP)?',
        r'WEB(?:-)?DL',
        r'BLURAY',
        r'X264',
        r'X265',
        r'HEVC',
        r'FHD',
        r'UHD',
        r'HDR',
        r'H\.264', r'H\.265',
        r'(?:19|20)\d{2}',
        r'Multi(?:audio)?',
        r'Dual(?:audio)?',
    ]
    quality_pattern_for_exclusion = r'(?:' + '|'.join([f'(?:[\\s._-]*{ind})' for ind in quality_and_year_indicators]) + r')'

    patterns = [
        re.compile(r'S(\d+)[._-]?E\d+', re.IGNORECASE),
        re.compile(r'(?:Season|SEASON|season)[\s._-]*(\d+)', re.IGNORECASE),
        re.compile(r'\bS(\d+)\b(?!E\d|' + quality_pattern_for_exclusion + r')', re.IGNORECASE),
        re.compile(r'[\[\(]S(\d+)[\]\)]', re.IGNORECASE),
        re.compile(r'[._-]S(\d+)(?:[._-]|$)', re.IGNORECASE),
        re.compile(r'(?:season|SEASON|Season)[\s._-]*(\d+)', re.IGNORECASE),
        re.compile(r'(?:^|[\s._-])(?:season|SEASON|Season)[\s._-]*(\d+)(?:[\s._-]|$)', re.IGNORECASE),
        re.compile(r'[\[\(](?:season|SEASON|Season)[\s._-]*(\d+)[\]\)]', re.IGNORECASE),
        re.compile(r'(?:season|SEASON|Season)[._\s-]+(\d+)', re.IGNORECASE),
        re.compile(r'(?:^season|season$)[\s._-]*(\d+)', re.IGNORECASE),
    ]

    for i, pattern in enumerate(patterns):
        match = pattern.search(filename)
        if match:
            try:
                season_num = int(match.group(1))
                if 1 <= season_num <= 99:
                    return season_num
            except ValueError:
                continue

    return None

def extract_audio_info(filename):
    """Extract audio information from filename, including languages and 'dual'/'multi'."""
    audio_keywords = {
        'Hindi': re.compile(r'Hindi', re.IGNORECASE),
        'English': re.compile(r'English', re.IGNORECASE),
        'Multi': re.compile(r'Multi(?:audio)?', re.IGNORECASE),
        'Telugu': re.compile(r'Telugu', re.IGNORECASE),
        'Eng': re.compile(r'Eng', re.IGNORECASE),
        'Sub': re.compile(r'Sub', re.IGNORECASE),
        'Eng sub': re.compile(r'Eng sub', re.IGNORECASE),
        'Dub': re.compile(r'Dub', re.IGNORECASE),
        'Eng dub': re.compile(r'Eng dub', re.IGNORECASE),
        'Tamil': re.compile(r'Tamil', re.IGNORECASE),
        'Jap': re.compile(r'Jap', re.IGNORECASE),
        'Dual': re.compile(r'Dual(?:audio)?', re.IGNORECASE),
        'Dual_Enhanced': re.compile(r'(?:DUAL(?:[\s._-]?AUDIO)?|\[DUAL\])', re.IGNORECASE),
        'AAC': re.compile(r'AAC', re.IGNORECASE),
        'AC3': re.compile(r'AC3', re.IGNORECASE),
        'DTS': re.compile(r'DTS', re.IGNORECASE),
        'MP3': re.compile(r'MP3', re.IGNORECASE),
        '5.1': re.compile(r'5\.1', re.IGNORECASE),
        '2.0': re.compile(r'2\.0', re.IGNORECASE),
    }

    detected_audio = []

    if re.search(r'\bMulti(?:audio)?\b', filename, re.IGNORECASE):
        detected_audio.append("Multi")
    if re.search(r'\bDual(?:audio)?\b', filename, re.IGNORECASE):
        detected_audio.append("Dual")

    priority_keywords = ['Hindi', 'English', 'Telugu', 'Tamil', 'Eng', 'Sub', 'Eng sub', 'Dub', 'Eng dub', 'Jap']
    for keyword in priority_keywords:
        if audio_keywords[keyword].search(filename):
            if keyword not in detected_audio:
                detected_audio.append(keyword)

    for keyword in ['AAC', 'AC3', 'DTS', 'MP3', '5.1', '2.0']:
        if audio_keywords[keyword].search(filename):
            if keyword not in detected_audio:
                detected_audio.append(keyword)

    detected_audio = list(dict.fromkeys(detected_audio))

    if detected_audio:
        return ' '.join(detected_audio)

    return None

def extract_quality(filename):
    """Extract video quality from filename."""
    patterns = [
        re.compile(r'\b(4K|2K|2160p|1440p|1080p|720p|480p|360p)\b', re.IGNORECASE),
        re.compile(r'\b(HD(?:RIP)?|WEB(?:-)?DL|BLURAY)\b', re.IGNORECASE),
        re.compile(r'\b(X264|X265|HEVC)\b', re.IGNORECASE),
    ]

    for pattern in patterns:
        match = re.search(pattern, filename)
        if match:
            found_quality = match.group(1)
            if found_quality.lower() in ["4k", "2k", "hdrip", "web-dl", "bluray"]:
                return found_quality.upper() if found_quality.upper() in ["4K", "2K"] else found_quality.capitalize()
            return found_quality

    return None

@app.on_message(filters.command(["start_sequence", "s_rename"]) & filters.private)
async def start_sequence(client, message: Message):
    user_id = message.from_user.id
    if user_id in active_sequences:
        await message.reply_text("Hᴇʏ ᴅᴜᴅᴇ...!! A sᴇǫᴜᴇɴᴄᴇ ɪs ᴀʟʀᴇᴀᴅʏ ᴀᴄᴛɪᴠᴇ! Usᴇ /e_rename ᴛᴏ ᴇɴᴅ ɪᴛ.")
    else:
        active_sequences[user_id] = []
        message_ids[user_id] = []
        msg = await message.reply_text("Sᴇǫᴜᴇɴᴄᴇ sᴛᴀʀᴛᴇᴅ! Sᴇɴᴅ ʏᴏᴜʀ ғɪʟᴇs ɴᴏᴡ ʙʀᴏ....Fᴀsᴛ\nUsᴇ /e_rename ᴛᴏ ᴇɴᴅ sᴇǫᴜᴇɴᴄᴇ aɴᴅ ᴘʀᴏᴄᴇss ғɪʟᴇs.")
        message_ids[user_id].append(msg.id)

async def process_single_file_rename(client, user_id, message, target_chat_id=None, current_count=1, total_count=1, mode="Autorename", status_msg=None, custom_file_name=None):
    """Processes auto-renaming for a single message/file"""
    if target_chat_id is None:
        target_chat_id = message.chat.id

    async with Semaphore:
        msg = status_msg
        download_path = None
        metadata_path = None
        output_path = None
        input_path = None
        ph_path = None

        try:
            user = message.from_user
            format_template = await rexbots.get_format_template(user_id)
            media_preference = await rexbots.get_media_preference(user_id)
            user_settings = await rexbots.get_user_settings(user_id)
            auto_encode = user_settings.get("auto_encode", True)
            send_as_setting = user_settings.get("send_as", "Document").lower()

            if not format_template and not custom_file_name:
                if status_msg:
                    await status_msg.edit("Pʟᴇᴀsᴇ Sᴇᴛ Aɴ Aᴜᴛᴏ Rᴇɴᴀᴍᴇ FᴏRᴍᴀᴛ Fɪʀsᴛ Usɪɴɢ /format")
                else:
                    await client.send_message(target_chat_id, "Pʟᴇᴀsᴇ Sᴇᴛ Aɴ Aᴜᴛᴏ Rᴇɴᴀᴍᴇ FᴏRᴍᴀᴛ Fɪʀsᴛ Usɪɴɢ /format")
                return

            if message.document:
                file_id = message.document.file_id
                file_name = message.document.file_name or f"file_{message.id}"
                file_size = message.document.file_size
                media_type = "document"
            elif message.video:
                file_id = message.video.file_id
                file_name = message.video.file_name or f"video_{message.id}.mp4"
                file_size = message.video.file_size
                media_type = "video"
            elif message.audio:
                file_id = message.audio.file_id
                file_name = message.audio.file_name or f"audio_{message.id}.mp3"
                file_size = message.audio.file_size
                media_type = "audio"
            else:
                if status_msg:
                    await status_msg.edit("Unsupported file type")
                else:
                    await client.send_message(target_chat_id, "Unsupported file type")
                return

            if file_id in renaming_operations:
                if (datetime.now() - renaming_operations[file_id]).seconds < 10:
                    return
            renaming_operations[file_id] = datetime.now()

            file_info = {
                "file_id": file_id,
                "file_name": file_name,
                "message": message,
                "episode_num": extract_episode_number(file_name)
            }

            if user_id in active_sequences:
                active_sequences[user_id].append(file_info)
                reply_msg = await client.send_message(target_chat_id, "Wᴇᴡ...ғɪʟᴇs ʀᴇᴄᴇɪᴠᴇᴅ ɴᴏᴡ ᴜsᴇ /end_sequence ᴛᴏ ɢᴇᴛ ʏᴏᴜʀ ғɪʟᴇs...!!")
                message_ids[user_id].append(reply_msg.id)
                return

            if media_preference:
                media_type = media_preference.lower()
            elif send_as_setting:
                if file_name.endswith((".mp3", ".flac", ".wav", ".ogg")):
                    media_type = "audio"
                else:
                    media_type = send_as_setting
            else:
                if file_name.endswith((".mp4", ".mkv", ".avi", ".webm")):
                    media_type = "document"
                elif file_name.endswith((".mp3", ".flac", ".wav", ".ogg")):
                    media_type = "audio"
                else:
                    media_type = "video"

            episode_number = extract_episode_number(file_name)
            season_number = extract_season_number(file_name)
            audio_info_extracted = extract_audio_info(file_name)
            quality_extracted = extract_quality(file_name)

            season_value_formatted = str(season_number).zfill(2) if season_number is not None else "01"
            episode_value_formatted = str(episode_number).zfill(2) if episode_number is not None else "01"

            template = re.sub(r'S(?:Season|season|SEASON)(\d+)', f'S{season_value_formatted}', format_template, flags=re.IGNORECASE) if format_template else ""

            season_replacements = [
                (re.compile(r'\{season\}', re.IGNORECASE), season_value_formatted),
                (re.compile(r'\{Season\}', re.IGNORECASE), season_value_formatted),
                (re.compile(r'\{SEASON\}', re.IGNORECASE), season_value_formatted),
                (re.compile(r'\bseason\b', re.IGNORECASE), season_value_formatted),
                (re.compile(r'\bSeason\b', re.IGNORECASE), season_value_formatted),
                (re.compile(r'\bSEASON\b', re.IGNORECASE), season_value_formatted),
                (re.compile(r'Season[\s._-]*\d*', re.IGNORECASE), season_value_formatted),
                (re.compile(r'season[\s._-]*\d*', re.IGNORECASE), season_value_formatted),
                (re.compile(r'SEASON[\s._-]*\d*', re.IGNORECASE), season_value_formatted),
            ]

            for pattern, replacement in season_replacements:
                template = pattern.sub(replacement, template)

            template = re.sub(r'EP(?:Episode|episode|EPISODE)', f'EP{episode_value_formatted}', template, flags=re.IGNORECASE)

            episode_patterns = [
                re.compile(r'\{episode\}', re.IGNORECASE),
                re.compile(r'\bEpisode\b', re.IGNORECASE),
                re.compile(r'\bEP\b', re.IGNORECASE)
            ]

            for pattern in episode_patterns:
                template = pattern.sub(episode_value_formatted, template)

            audio_replacement = audio_info_extracted if audio_info_extracted else ""
            for pattern in [re.compile(r'\{audio\}', re.IGNORECASE), re.compile(r'\bAudio\b', re.IGNORECASE)]:
                template = pattern.sub(audio_replacement, template)

            quality_replacement = quality_extracted if quality_extracted else ""
            for pattern in [re.compile(r'\{quality\}', re.IGNORECASE), re.compile(r'\bQuality\b', re.IGNORECASE)]:
                template = pattern.sub(quality_replacement, template)

            template = re.sub(r'\[\s*\]', '', template)
            template = re.sub(r'\(\s*\)', '', template)
            template = re.sub(r'\{\s*\}', '', template)

            _, file_extension = os.path.splitext(file_name)

            if file_extension.lower() in ['.mp4', '.m4v']:
                final_extension = ".mkv"
            else:
                final_extension = file_extension or ".mkv"

            if not final_extension.startswith('.'):
                final_extension = '.' + final_extension

            if custom_file_name:
                new_file_name = custom_file_name
            else:
                new_file_name = f"{template}{final_extension}"

            user_folder = str(user_id)
            unique_prefix = str(uuid.uuid4())[:8]
            download_path = os.path.join("downloads", user_folder, f"{unique_prefix}_{new_file_name}")
            metadata_path = os.path.join("metadata", user_folder, f"{unique_prefix}_{new_file_name}")
            output_path = os.path.join("processed", user_folder, f"{unique_prefix}_{new_file_name}")

            os.makedirs(os.path.dirname(download_path), exist_ok=True)
            os.makedirs(os.path.dirname(metadata_path), exist_ok=True)
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            if not msg:
                msg = await client.send_message(target_chat_id, "Wᴇᴡ... I ᴀᴍ ᴅᴏᴡɴʟᴏᴀᴅɪɴɢ ʏᴏᴜʀ ғɪʟᴇ...!!")

            user_name = user.first_name if user else "User"
            async with task_queue.run_task(f"{mode} ({new_file_name})", user_id, user_name, msg):
                start_time = time.time()
                try:
                    file_path = await client.download_media(
                        message,
                        file_name=download_path,
                        progress=progress_for_pyrogram,
                        progress_args=("Downloading", msg, start_time, mode, current_count, total_count)
                    )
                except Exception as e:
                    await msg.edit(f"Dᴏᴡɴʟᴏᴀᴅ ғᴀɪʟᴇᴅ: {e}")
                    raise

                if file_extension.lower() in ['.mp4', '.m4v']:
                    try:
                        await convert_to_mkv(file_path, metadata_path, user_id)
                        file_path = metadata_path
                    except Exception as e:
                        await msg.edit(f"❌ EʀʀᴏR Dᴜʀɪɴɢ ᴄᴏɴᴠᴇʀᴛɪɴɢ ᴛᴏ ᴍᴋᴠ... {str(e)}")
                        return

                duration = 0
                if media_type in ["video", "audio"] or file_name.endswith((".mp4", ".mkv", ".avi", ".webm", ".mp3", ".flac", ".wav", ".ogg")):
                    try:
                        duration = await detect_duration(file_path)
                    except Exception as e:
                        logger.error(f"Failed to detect duration: {e}")
                        duration = 0
                human_readable_duration = convert(duration) if duration > 0 else "N/A"

                if not file_extension.lower() in ['.mp4', '.m4v']:
                    try:
                        await add_metadata(file_path, metadata_path, user_id)
                        if os.path.exists(metadata_path):
                            file_path = metadata_path
                    except Exception as e:
                        logger.error(f"Failed to add metadata: {e}")

                if auto_encode and (media_type in ["video", "document"] or file_name.endswith((".mp4", ".mkv", ".avi", ".webm"))):
                    try:
                        from Deng_Enxi.Plugins.encode import build_ffmpeg_command_from_settings
                        encoded_output = os.path.join("processed", user_folder, f"encoded_{unique_prefix}_{new_file_name}")
                        progress_file = os.path.join("processed", user_folder, f"prog_{unique_prefix}.txt")
                        cmd_list = build_ffmpeg_command_from_settings(file_path, encoded_output, progress_file, user_settings)

                        await msg.edit("⏳ Auto-encoding video with user settings...")
                        process = await asyncio.create_subprocess_exec(
                            *cmd_list,
                            stdout=asyncio.subprocess.PIPE,
                            stderr=asyncio.subprocess.PIPE
                        )
                        await process.communicate()
                        if process.returncode == 0 and os.path.exists(encoded_output):
                            file_path = encoded_output
                            try:
                                duration = await detect_duration(file_path)
                                human_readable_duration = convert(duration) if duration > 0 else "N/A"
                            except Exception:
                                pass
                    except Exception as e:
                        logger.error(f"Auto-encode failed: {e}")

                try:
                    await rexbots.col.update_one(
                        {"_id": user_id},
                        {
                            "$inc": {"rename_count": 1},
                            "$set": {
                                "last_activity_timestamp": datetime.now()
                            }
                        }
                    )
                except Exception as e:
                    logger.error(f"Failed to update database: {e}")

                c_caption = await rexbots.get_caption(target_chat_id)
                if c_caption:
                    caption = c_caption.format(
                        filename=new_file_name,
                        filesize=humanbytes(file_size),
                        duration=human_readable_duration
                    )
                else:
                    caption = f"**{new_file_name}**"

                c_thumb = await rexbots.get_thumbnail(target_chat_id)
                ph_path = None
                if c_thumb:
                    ph_path = await client.download_media(c_thumb)
                elif media_type == "video" and message.video and message.video.thumbs:
                    try:
                        ph_path = await client.download_media(message.video.thumbs[0].file_id)
                    except Exception:
                        ph_path = None

                if ph_path:
                    try:
                        img = Image.open(ph_path).convert("RGB")
                        img.save(ph_path, "JPEG")
                    except Exception as e:
                        logger.error(f"Failed to process video thumbnail: {e}")
                        ph_path = None

                upload_start_time = time.time()
                common_upload_params = {
                    'chat_id': target_chat_id,
                    'caption': caption,
                    'thumb': ph_path,
                    'progress': progress_for_pyrogram,
                    'progress_args': ("Uploading", msg, upload_start_time, mode, current_count, total_count)
                }

                upload_dest = await rexbots.get_upload_dest(target_chat_id)
                curr_size = os.path.getsize(file_path)

                from Deng_Enxi.Functions.gdrive import is_gdrive_configured, upload_to_gdrive

                sent_message = None
                if curr_size >= 2 * 1024 * 1024 * 1024 and await is_gdrive_configured(user_id):
                    gdrive_url = await upload_to_gdrive(file_path, user_id, msg, upload_start_time)
                    sent_message = await client.send_message(
                        chat_id=target_chat_id,
                        text=f"📁 **File successfully uploaded to Google Drive:**\n{gdrive_url}\n\n**Caption:** {caption}"
                    )
                elif upload_dest == "Gofile" or curr_size > 4 * 1024 * 1024 * 1024:
                    from Deng_Enxi.Functions.gofile import upload_to_gofile
                    download_url = await upload_to_gofile(file_path, msg, upload_start_time)
                    sent_message = await client.send_message(
                        chat_id=target_chat_id,
                        text=f"File successfully uploaded to Gofile:\n{download_url}\n\n**Caption:** {caption}"
                    )
                else:
                    from Deng_Enxi.Functions.splitter import split_file_if_needed
                    parts = await split_file_if_needed(file_path)
                    is_split = len(parts) > 1

                    for part_idx, part_path in enumerate(parts, 1):
                        part_params = dict(common_upload_params)
                        if is_split:
                            part_params['caption'] = f"{caption}\n\n**Part {part_idx}/{len(parts)}**"
                        if is_split or send_as_setting == "document" or (media_type == "document" and send_as_setting != "video"):
                            sent_message = await client.send_document(document=part_path, **part_params)
                        elif media_type == "video" or send_as_setting == "video":
                            part_dur = await detect_duration(part_path) if os.path.exists(part_path) else duration
                            if part_dur > 0:
                                part_params['duration'] = int(part_dur)
                            sent_message = await client.send_video(video=part_path, **part_params)
                        elif media_type == "audio":
                            if duration > 0:
                                part_params['duration'] = int(duration)
                            sent_message = await client.send_audio(audio=part_path, **part_params)

                        if is_split and part_path != file_path and os.path.exists(part_path):
                            try:
                                os.remove(part_path)
                            except Exception:
                                pass

                dump_channel = getattr(Config, "DUMP_CHANNEL", None)
                if dump_channel:
                    try:
                        import pytz
                        ist = pytz.timezone('Asia/Kolkata')
                        current_time = datetime.now(ist).strftime("%Y-%m-%d %H:%M:%S IST")
                        first_name = user.first_name if user else "N/A"
                        username = f"@{user.username}" if user and user.username else "N/A"
                        has_premium_accesss = await check_user_premium(user_id)
                        premium_status = '🗸' if has_premium_accesss else '✘'

                        dump_caption = (
                            f"» UsᴇR DᴇTᴀIʟS «\n"
                            f"ID: {user_id}\n"
                            f"NᴀMᴇ: {first_name}\n"
                            f"UsᴇRɴAᴍE: {username}\n"
                            f"PʀEᴍIᴜM: {premium_status}\n"
                            f"TɪMᴇ: {current_time}\n"
                            f"OʀIɢIɴAʟ FɪLᴇɴAᴍE: {file_name}\n"
                            f"RᴇNᴀMᴇD FɪLᴇɴAᴍE: {new_file_name}"
                        )

                        if sent_message:
                            if media_type == "document" and sent_message.document:
                                await client.send_document(chat_id=dump_channel, document=sent_message.document.file_id, thumb=ph_path, caption=dump_caption)
                            elif media_type == "video" and sent_message.video:
                                await client.send_video(chat_id=dump_channel, video=sent_message.video.file_id, thumb=ph_path, caption=dump_caption, duration=sent_message.video.duration)
                            elif media_type == "audio" and sent_message.audio:
                                await client.send_audio(chat_id=dump_channel, audio=sent_message.audio.file_id, thumb=ph_path, caption=dump_caption)
                    except Exception as e:
                        logger.error(f"Error sending to dump channel: {e}")

                await msg.delete()

        except Exception as e:
            if msg:
                try:
                    await msg.edit(f"❌ EʀʀᴏR ᴅᴜʀɪɴɢ ʀᴇɴᴀᴍɪɴɢ: {str(e)}")
                except Exception:
                    pass
            raise e
        finally:
            for path in [download_path, metadata_path, output_path, input_path, ph_path]:
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except Exception as e:
                        print(f"Error removing file {path}: {e}")

@app.on_message(filters.private & (filters.document | filters.video | filters.audio))
async def auto_rename_files(client, message):
    """Main handler for auto-renaming files"""
    user_id = message.from_user.id
    if user_id in marge_sessions:
        marge_sessions[user_id].append({"type": "media", "message": message})
        current_count = len(marge_sessions[user_id])
        await message.reply_text(f"File added to merge queue. Total items: {current_count}. Send /done to merge.")
        return

    from Deng_Enxi.Plugins.zip import zip_sessions
    if user_id in zip_sessions:
        zip_sessions[user_id].append({"type": "media", "message": message})
        current_count = len(zip_sessions[user_id])
        await message.reply_text(f"File added to zip queue. Total items: {current_count}. Send /done to zip.")
        return

    from Deng_Enxi.Plugins.extract import extract_sessions
    if user_id in extract_sessions:
        extract_sessions[user_id].append({"type": "media", "message": message})
        current_count = len(extract_sessions[user_id])
        await message.reply_text(f"File added to extract queue. Total items: {current_count}. Send /done to extract.")
        return

    await process_single_file_rename(client, user_id, message)

@app.on_message(filters.command("showformat") & filters.private)
async def show_format_cmd(client, message: Message):
    """Shows the user their currently set auto-rename format."""
    user_id = message.from_user.id

    try:
        format_template = await rexbots.get_format_template(user_id)
    except Exception as e:
        await message.reply_text(f"❌ EʀʀᴏR ғᴇᴛᴄʜɪɴɢ ғᴏʀᴍᴀᴛ: {e}")
        return

    if format_template:
        response_text = (
            f"✨ Yᴏᴜʀ ᴄᴜʀʀᴇɴᴛ Aᴜᴛᴏ Rᴇɴᴀᴍᴇ Fᴏʀᴍᴀᴛ ɪs:\n\n"
            f"/autorename `{format_template}`\n\n"
            "Uꜱᴇ /autorename ᴛᴏ ᴄʜᴀɴɢᴇ ɪᴛ."
        )
    else:
        response_text = (
            "⚠️ Yᴏᴜ ʜᴀᴠᴇ ɴᴏᴛ ꜱᴇᴛ ᴀɴ Aᴜᴛᴏ Rᴇɴᴀᴍᴇ Fᴏʀᴍᴀᴛ ʏᴇᴛ.\n"
            "Pʟᴇᴀꜱᴇ ꜱᴇᴛ ᴏɴᴇ ᴜꜱɪɴɢ /autorename."
        )

    await message.reply_text(response_text)

@app.on_message(filters.command(["end_sequence", "e_rename"]) & filters.private)
async def end_sequence(client, message: Message):
    user_id = message.from_user.id
    if user_id not in active_sequences:
        await message.reply_text("Wʜᴀᴛ ᴀʀᴇ ʏᴏᴜ ᴅᴏɪɴɢ ɴᴏ ᴀᴄᴛɪᴠᴇ sᴇǫᴜᴇɴᴄᴇ ғᴏᴜɴᴅ...!!")
    else:
        file_list = active_sequences.pop(user_id, [])
        delete_messages = message_ids.pop(user_id, [])
        count = len(file_list)

        if not file_list:
            await message.reply_text("Nᴏ ғɪʟᴇs ᴡᴇʀᴇ sᴇɴᴛ ɪɴ ᴛʜɪs sᴇǫᴜᴇɴᴄᴇ....ʙʀᴏ...!!")
        else:
            file_list.sort(key=lambda x: x["episode_num"] if x["episode_num"] is not None else float('inf'))
            status_msg = await message.reply_text(f"Sᴇǫᴜᴇɴᴄᴇ ᴇɴᴅᴇᴅ. Nᴏᴡ ᴘʀᴏᴄᴇssɪɴɢ {count} ғɪʟe(s) ɪɴ sᴇǫᴜᴇɴᴄᴇ...!!")

            for index, file_info in enumerate(file_list, 1):
                try:
                    cur_msg = await message.reply_text(f"Processing sequence file {index}/{count}...")
                    await process_single_file_rename(
                        client=client,
                        user_id=user_id,
                        message=file_info["message"],
                        target_chat_id=message.chat.id,
                        current_count=index,
                        total_count=count,
                        mode="Autorename",
                        status_msg=cur_msg
                    )
                except Exception as e:
                    logger.error(f"Failed to process file in sequence: {file_info.get('file_name', '')}\n{e}")

            await status_msg.edit(f"✅ Aʟʟ {count} ғɪʟes ᴘʀᴏᴄᴇssᴇᴅ sᴜᴄᴄᴇssғᴜʟʟʏ ɪɴ sᴇǫᴜᴇɴᴄᴇ!")

        try:
            await client.delete_messages(chat_id=message.chat.id, message_ids=delete_messages)
        except Exception as e:
            logger.error(f"Error deleting sequence messages: {e}")

@app.on_message(filters.private & filters.command(["r", "rename"]))
async def manual_rename_command(client, message: Message):
    user_id = message.from_user.id
    reply = message.reply_to_message

    if not reply or not (reply.document or reply.video or reply.audio):
        await message.reply_text(
            "⚠️ **Please reply to a document, video, or audio file to rename it.**\n\n"
            "**Usage:** Reply to a file with `/r <new_filename>` or `/rename <new_filename>`"
        )
        return

    command_parts = message.text.split(maxsplit=1)
    if len(command_parts) < 2 or not command_parts[1].strip():
        await message.reply_text(
            "⚠️ **Please specify a new filename.**\n\n"
            "**Example:** Reply to a file with `/r MyMovie.mkv` or `/r New Name`"
        )
        return

    custom_name = command_parts[1].strip()

    orig_file_name = None
    if reply.document:
        orig_file_name = reply.document.file_name or "file"
    elif reply.video:
        orig_file_name = reply.video.file_name or "video.mp4"
    elif reply.audio:
        orig_file_name = reply.audio.file_name or "audio.mp3"

    _, orig_ext = os.path.splitext(orig_file_name)

    if not os.path.splitext(custom_name)[1] and orig_ext:
        custom_name = f"{custom_name}{orig_ext}"

    status_msg = await message.reply_text("🚀 Starting manual rename...")
    try:
        await process_single_file_rename(
            client=client,
            user_id=user_id,
            message=reply,
            target_chat_id=message.chat.id,
            current_count=1,
            total_count=1,
            mode="Rename",
            status_msg=status_msg,
            custom_file_name=custom_name
        )
    except Exception as e:
        logger.error(f"Error in manual rename: {e}")

async def add_metadata(input_path, output_path, user_id):
    ffmpeg_cmd = shutil.which('ffmpeg')
    if not ffmpeg_cmd:
        raise RuntimeError("FFmpeg not found in PATH")

    metadata_command = [
        ffmpeg_cmd,
        '-i', input_path,
        '-metadata', f'title={await metadata_db.get_title(user_id)}',
        '-metadata', f'artist={await metadata_db.get_artist(user_id)}',
        '-metadata', f'author={await metadata_db.get_author(user_id)}',
        '-metadata:s:v', f'title={await metadata_db.get_video(user_id)}',
        '-metadata:s:a', f'title={await metadata_db.get_audio(user_id)}',
        '-metadata:s:s', f'title={await metadata_db.get_subtitle(user_id)}',
        '-metadata', f'encoded_by={await metadata_db.get_encoded_by(user_id)}',
        '-metadata', f'custom_tag={await metadata_db.get_custom_tag(user_id)}',
        '-metadata', f'comment={await metadata_db.get_comment(user_id)}',
        '-metadata', f'dubbed_by={await metadata_db.get_dubbed_by(user_id)}',
        '-metadata', f'channel={await metadata_db.get_channel(user_id)}',
        '-metadata', f'website={await metadata_db.get_website(user_id)}',
        '-metadata', f'copyright={await metadata_db.get_copyright(user_id)}',
        '-metadata', f'publisher={await metadata_db.get_publisher(user_id)}',
        '-metadata', f'encoder={await metadata_db.get_encoder(user_id)}',
        '-metadata', f'source={await metadata_db.get_source(user_id)}',
        '-metadata', f'studio={await metadata_db.get_studio(user_id)}',
        '-metadata', f'official_site={await metadata_db.get_official_site(user_id)}',
        '-map', '0',
        '-c', 'copy',
        '-loglevel', 'error',
        '-y',
        output_path
    ]

    process = await asyncio.create_subprocess_exec(
        *metadata_command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    _, stderr = await process.communicate()

    if process.returncode != 0:
        raise RuntimeError(f"FFmpeg error: {stderr.decode()}")

async def convert_to_mkv(input_path, output_path, user_id):
    """Convert video file to MKV format"""
    ffmpeg_cmd = shutil.which('ffmpeg')
    if not ffmpeg_cmd:
        raise RuntimeError("FFmpeg not found in PATH")

    metadata_add_cmd = [
        ffmpeg_cmd,
        '-hide_banner',
        '-i', input_path,
        '-metadata', f'title={await metadata_db.get_title(user_id)}',
        '-metadata', f'artist={await metadata_db.get_artist(user_id)}',
        '-metadata', f'author={await metadata_db.get_author(user_id)}',
        '-metadata:s:v', f'title={await metadata_db.get_video(user_id)}',
        '-metadata:s:a', f'title={await metadata_db.get_audio(user_id)}',
        '-metadata:s:s', f'title={await metadata_db.get_subtitle(user_id)}',
        '-metadata', f'encoded_by={await metadata_db.get_encoded_by(user_id)}',
        '-metadata', f'custom_tag={await metadata_db.get_custom_tag(user_id)}',
        '-metadata', f'comment={await metadata_db.get_comment(user_id)}',
        '-metadata', f'dubbed_by={await metadata_db.get_dubbed_by(user_id)}',
        '-metadata', f'channel={await metadata_db.get_channel(user_id)}',
        '-metadata', f'website={await metadata_db.get_website(user_id)}',
        '-metadata', f'copyright={await metadata_db.get_copyright(user_id)}',
        '-metadata', f'publisher={await metadata_db.get_publisher(user_id)}',
        '-metadata', f'encoder={await metadata_db.get_encoder(user_id)}',
        '-metadata', f'source={await metadata_db.get_source(user_id)}',
        '-metadata', f'studio={await metadata_db.get_studio(user_id)}',
        '-metadata', f'official_site={await metadata_db.get_official_site(user_id)}',
        '-map', '0',
        '-c', 'copy',
        '-f', 'matroska',
        '-y',
        output_path
    ]

    process = await asyncio.create_subprocess_exec(
        *metadata_add_cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    _, stderr = await process.communicate()

    if process.returncode != 0:
        error_msg = stderr.decode().strip()
        raise RuntimeError(f"MKV conversion failed: {error_msg}")
