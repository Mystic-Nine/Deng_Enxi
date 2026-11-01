import os, math, time, shutil
from datetime import datetime
from pytz import timezone
from config import config
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def get_ffmpeg() -> str:
    """Finds the ffmpeg executable on PATH or via imageio_ffmpeg fallback."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.exists(exe):
            return exe
    except Exception:
        pass
    return "ffmpeg"


def get_ffprobe() -> str:
    """Finds the ffprobe executable on PATH or in the same dir as ffmpeg."""
    exe = shutil.which("ffprobe")
    if exe:
        return exe
    try:
        ffmpeg_exe = get_ffmpeg()
        if ffmpeg_exe and os.path.isabs(ffmpeg_exe):
            probe_cand = os.path.join(os.path.dirname(ffmpeg_exe), "ffprobe")
            if os.path.exists(probe_cand):
                return probe_cand
    except Exception:
        pass
    return "ffprobe"


async def styled_progress_for_pyrogram(current, total, ud_type, message, start, current_count=1, total_count=1, mode="Autorename", header_title=None):
    now = time.time()
    diff = now - start
    if round(diff % 5.00) == 0 or current == total:
        percentage = current * 100 / total if total else 0
        speed = current / diff if diff > 0 else 0
        time_to_completion = round((total - current) / speed) * 1000 if speed > 0 else 0

        eta_formatted = TimeFormatter(milliseconds=time_to_completion) if time_to_completion > 0 else "0 s"
        if not eta_formatted.strip():
            eta_formatted = "0 s"

        filled_blocks = math.floor(percentage / (100 / 14)) if percentage < 100 else 14
        progress = "".join(["▰" for _ in range(filled_blocks)]) + "".join(["▱" for _ in range(14 - filled_blocks)])

        if not header_title:
            header_title = mode

        process_clean = ud_type
        if "Downloading" in ud_type or "Dᴏᴡɴʟᴏᴀᴅ" in ud_type or "download" in ud_type.lower():
            process_clean = "Downloading"
        elif "Uploading" in ud_type or "Uᴘʟᴏᴀᴅ" in ud_type or "upload" in ud_type.lower():
            process_clean = "Uploading"
        elif "Encoding" in ud_type or "Eɴᴄᴏᴅɪɴɢ" in ud_type or "encode" in ud_type.lower():
            process_clean = "Encoding"

        file_count_str = f"{current_count:02d}/{total_count:02d} ( {current_count} out of {total_count} )"

        if process_clean == "Encoding":
            size_label = "𝖣𝗎𝗋𝖺𝗍𝗂𝗈𝗇"
            file_size_str = f"{convert(int(current))} / {convert(int(total))}"
            speed_str = f"{round(speed, 2)}x" if speed > 0 else "0x"
        else:
            size_label = "𝖲𝗂𝗓𝖾"
            file_size_str = humanbytes(total) if current >= total else f"{humanbytes(current)} / {humanbytes(total)}"
            speed_str = f"{humanbytes(speed)}/s" if speed > 0 else "0 B/s"

        text = (
            f"圆 𝖣𝖾𝗇𝗀 𝖤𝗇𝗑𝗂 ( {header_title} )\n"
            f"─────────────────\n\n"
            f"[{progress}] {round(percentage, 1)}%\n\n"
            f"➥ 𝖯𝗋𝗈𝖼𝖾𝗌𝗌 : {process_clean}\n"
            f"➥ 𝖬𝗈𝖽𝖾 : {mode}\n"
            f"➥ 𝖥𝗂𝗅𝖾 𝖢𝗈𝗎𝗇𝗍 : {file_count_str}\n"
            f"➥ {size_label} : {file_size_str}\n"
            f"➥ 𝖲𝗉𝖾𝖾𝖽 : {speed_str}\n"
            f"➥ 𝖤𝖳𝖠 : {eta_formatted}\n"
            f"➥ 𝖤𝗇𝗀𝗂𝗇𝖾 : 𝖶𝗓𝗀𝗋𝖺𝗆 ( 𝖢𝗎𝗋𝗋𝖾𝗇𝗍 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝗂𝗈𝗇 )\n"
            f"➥ 𝖠𝖯𝖨 : 𝖤𝗇𝗑𝗂 ( 2𝗇𝖽 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝗂𝗈𝗇 )\n\n"
            f"─────────────────\n\n"
            f"〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾"
        )

        try:
            if getattr(message, "photo", None) or getattr(message, "caption", None) is not None:
                await message.edit_caption(
                    caption=text,
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("➲ 𝖢𝖺𝗇𝖼𝖾𝗅", callback_data="close")]])
                )
            else:
                await message.edit_text(
                    text=text,
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("➲ 𝖢𝖺𝗇𝖼𝖾𝗅", callback_data="close")]])
                )
        except Exception:
            pass

async def progress_for_pyrogram(current, total, ud_type, message, start, mode="Autorename", current_count=1, total_count=1, header_title=None):
    await styled_progress_for_pyrogram(
        current=current,
        total=total,
        ud_type=ud_type,
        message=message,
        start=start,
        current_count=current_count,
        total_count=total_count,
        mode=mode,
        header_title=header_title
    )

async def marge_progress_for_pyrogram(current, total, ud_type, message, start, current_count=1, total_count=1, mode="Video Marger", header_title=None):
    await styled_progress_for_pyrogram(
        current=current,
        total=total,
        ud_type=ud_type,
        message=message,
        start=start,
        current_count=current_count,
        total_count=total_count,
        mode=mode,
        header_title=header_title
    )

def humanbytes(size):
    if not size:
        return ""
    power = 2**10
    n = 0
    Dic_powerN = {0: ' ', 1: 'K', 2: 'M', 3: 'G', 4: 'T'}
    while size > power:
        size /= power
        n += 1
    return str(round(size, 2)) + " " + Dic_powerN[n] + 'ʙ'


def TimeFormatter(milliseconds: int) -> str:
    seconds, milliseconds = divmod(int(milliseconds), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    tmp = ((str(days) + "ᴅ, ") if days else "") + \
        ((str(hours) + "ʜ, ") if hours else "") + \
        ((str(minutes) + "ᴍ, ") if minutes else "") + \
        ((str(seconds) + "ꜱ, ") if seconds else "") + \
        ((str(milliseconds) + "ᴍꜱ, ") if milliseconds else "")
    return tmp[:-2]

def convert(seconds):
    seconds = seconds % (24 * 3600)
    hour = seconds // 3600
    seconds %= 3600
    minutes = seconds // 60
    seconds %= 60
    return "%d:%02d:%02d" % (hour, minutes, seconds)

async def send_log(b, u):
    log_channel = getattr(config, "LOG_CHANNEL", None)
    if log_channel is not None:
        curr = datetime.now(timezone("Asia/Kolkata"))
        date = curr.strftime('%d %B, %Y')
        time_str = curr.strftime('%I:%M:%S %p')
        await b.send_message(
            log_channel,
            f"**--Nᴇᴡ Uꜱᴇʀ Sᴛᴀʀᴛᴇᴅ Tʜᴇ Bᴏᴛ--**\n\nUꜱᴇʀ: {u.mention}\nIᴅ: `{u.id}`\nUɴ: @{u.username}\n\nDᴀᴛᴇ: {date}\nTɪᴍᴇ: {time_str}\n\nBy: {b.mention}"
        )

def get_readable_time(seconds: int) -> str:
    count = 0
    readable_time = ""
    time_list = []
    time_suffix_list = ["s", "m", "h", " days"]
    while count < 4:
        count += 1
        if count < 3:
            remainder, result = divmod(seconds, 60)
        else:
            remainder, result = divmod(seconds, 24)
        if seconds == 0 and remainder == 0:
            break
        time_list.append(int(result))
        seconds = int(remainder)
    for x in range(len(time_list)):
        time_list[x] = str(time_list[x]) + time_suffix_list[x]
    if len(time_list) == 4:
        readable_time += time_list.pop() + ", "
    time_list.reverse()
    readable_time += ": ".join(time_list)
    return readable_time

async def get_seconds(time_string):
    def extract_value_and_unit(ts):
        value = ""
        index = 0
        while index < len(ts) and ts[index].isdigit():
            value += ts[index]
            index += 1

        unit = ts[index:].lstrip().lower().rstrip('s')

        if value:
            value = int(value)
        else:
            return 0, ""

        return value, unit

    value, unit = extract_value_and_unit(time_string)

    unit_to_seconds = {
        's': 1, 'sec': 1, 'second': 1,
        'min': 60, 'minute': 60,
        'h': 3600, 'hour': 3600,
        'd': 86400, 'day': 86400,
        'mon': 86400 * 30, 'month': 86400 * 30,
        'y': 86400 * 365, 'year': 86400 * 365
    }

    seconds_per_unit = unit_to_seconds.get(unit, 0)

    if seconds_per_unit > 0:
        return value * seconds_per_unit
    else:
        return 0
