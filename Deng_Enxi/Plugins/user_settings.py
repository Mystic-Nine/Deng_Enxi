from pyrogram import filters, Client
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from Deng_Enxi import app
from config import Config
from Deng_Enxi.Database.rename_db import rename_db

rexbots = rename_db

CRF_OPTIONS = [18, 20, 23, 25, 27, 28, 30]
RES_OPTIONS = ["360p", "480p", "720p", "1080p"]
PRESET_OPTIONS = ["ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow"]
TUNE_OPTIONS = ["none", "film", "animation", "grain", "stillimage", "fastdecode", "zerolatency"]
VCODEC_OPTIONS = ["libx264", "libx265", "copy"]
ACODEC_OPTIONS = ["Opus", "AAC", "mp3", "copy"]
ABITRATE_OPTIONS = ["32k", "48k", "64k", "96k", "128k", "192k"]


async def build_settings_panel(user_id: int):
    settings = await rexbots.get_user_settings(user_id)
    thumb_id = await rexbots.get_thumbnail(user_id)

    crf = settings.get("crf", 27)
    res = settings.get("resolution", "480p")
    preset = settings.get("preset", "veryfast")
    tune = settings.get("tune", "none")
    vcodec = settings.get("vcodec", "libx264")
    acodec = settings.get("acodec", "Opus")
    abitrate = settings.get("abitrate", "48k")
    auto_encode = "ON" if settings.get("auto_encode", True) else "OFF"
    send_as = settings.get("send_as", "Document")
    thumb_status = "Set ✅" if thumb_id else "Not set"

    text = (
        "⚙️ **User Settings Panel**\n\n"
        f"• **CRF:** `{crf}`\n"
        f"• **Resolution:** `{res}`\n"
        f"• **Preset:** `{preset}`\n"
        f"• **Tune:** `{tune}`\n"
        f"• **Video codec:** `{vcodec}`\n"
        f"• **Audio codec:** `{acodec}`\n"
        f"• **Audio bitrate:** `{abitrate}`\n"
        f"• **Auto encode:** `{auto_encode}`\n"
        f"• **Send as:** `{send_as}`\n"
        f"• **Thumbnail:** `{thumb_status}`"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(f"CRF: {crf}", callback_data="uset_cycle_crf"),
            InlineKeyboardButton(f"Res: {res}", callback_data="uset_cycle_res")
        ],
        [
            InlineKeyboardButton(f"Preset: {preset}", callback_data="uset_cycle_preset"),
            InlineKeyboardButton(f"Tune: {tune}", callback_data="uset_cycle_tune")
        ],
        [
            InlineKeyboardButton(f"V-Codec: {vcodec}", callback_data="uset_cycle_vcodec"),
            InlineKeyboardButton(f"A-Codec: {acodec}", callback_data="uset_cycle_acodec")
        ],
        [
            InlineKeyboardButton(f"A-Bitrate: {abitrate}", callback_data="uset_cycle_abitrate"),
            InlineKeyboardButton(f"Auto Encode: {auto_encode}", callback_data="uset_toggle_autoencode")
        ],
        [
            InlineKeyboardButton(f"Send as: {send_as}", callback_data="uset_toggle_sendas"),
            InlineKeyboardButton(f"Thumbnail: {thumb_status}", callback_data="uset_thumb_info")
        ],
        [
            InlineKeyboardButton("❌ Close", callback_data="delete")
        ]
    ])

    return text, keyboard


@app.on_message(filters.command(["us", "usersettings"], prefixes=Config.COMMAND_PREFIXES))
async def user_settings_cmd(client: Client, message: Message):
    user_id = message.from_user.id
    text, keyboard = await build_settings_panel(user_id)
    await message.reply_text(text, reply_markup=keyboard)


@app.on_callback_query(filters.regex(r"^uset_"))
async def user_settings_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    action = callback_query.data.replace("uset_", "")

    settings = await rexbots.get_user_settings(user_id)

    if action == "cycle_crf":
        curr = settings.get("crf", 27)
        idx = (CRF_OPTIONS.index(curr) + 1) % len(CRF_OPTIONS) if curr in CRF_OPTIONS else 0
        await rexbots.set_user_setting(user_id, "crf", CRF_OPTIONS[idx])
        await callback_query.answer(f"CRF set to {CRF_OPTIONS[idx]}")

    elif action == "cycle_res":
        curr = settings.get("resolution", "480p")
        idx = (RES_OPTIONS.index(curr) + 1) % len(RES_OPTIONS) if curr in RES_OPTIONS else 0
        await rexbots.set_user_setting(user_id, "resolution", RES_OPTIONS[idx])
        await callback_query.answer(f"Resolution set to {RES_OPTIONS[idx]}")

    elif action == "cycle_preset":
        curr = settings.get("preset", "veryfast")
        idx = (PRESET_OPTIONS.index(curr) + 1) % len(PRESET_OPTIONS) if curr in PRESET_OPTIONS else 0
        await rexbots.set_user_setting(user_id, "preset", PRESET_OPTIONS[idx])
        await callback_query.answer(f"Preset set to {PRESET_OPTIONS[idx]}")

    elif action == "cycle_tune":
        curr = settings.get("tune", "none")
        idx = (TUNE_OPTIONS.index(curr) + 1) % len(TUNE_OPTIONS) if curr in TUNE_OPTIONS else 0
        await rexbots.set_user_setting(user_id, "tune", TUNE_OPTIONS[idx])
        await callback_query.answer(f"Tune set to {TUNE_OPTIONS[idx]}")

    elif action == "cycle_vcodec":
        curr = settings.get("vcodec", "libx264")
        idx = (VCODEC_OPTIONS.index(curr) + 1) % len(VCODEC_OPTIONS) if curr in VCODEC_OPTIONS else 0
        await rexbots.set_user_setting(user_id, "vcodec", VCODEC_OPTIONS[idx])
        await callback_query.answer(f"Video codec set to {VCODEC_OPTIONS[idx]}")

    elif action == "cycle_acodec":
        curr = settings.get("acodec", "Opus")
        idx = (ACODEC_OPTIONS.index(curr) + 1) % len(ACODEC_OPTIONS) if curr in ACODEC_OPTIONS else 0
        await rexbots.set_user_setting(user_id, "acodec", ACODEC_OPTIONS[idx])
        await callback_query.answer(f"Audio codec set to {ACODEC_OPTIONS[idx]}")

    elif action == "cycle_abitrate":
        curr = settings.get("abitrate", "48k")
        idx = (ABITRATE_OPTIONS.index(curr) + 1) % len(ABITRATE_OPTIONS) if curr in ABITRATE_OPTIONS else 0
        await rexbots.set_user_setting(user_id, "abitrate", ABITRATE_OPTIONS[idx])
        await callback_query.answer(f"Audio bitrate set to {ABITRATE_OPTIONS[idx]}")

    elif action == "toggle_autoencode":
        curr = settings.get("auto_encode", True)
        new_val = not curr
        await rexbots.set_user_setting(user_id, "auto_encode", new_val)
        await callback_query.answer(f"Auto encode set to {'ON' if new_val else 'OFF'}")

    elif action == "toggle_sendas":
        curr = settings.get("send_as", "Document")
        new_val = "Video" if curr == "Document" else "Document"
        await rexbots.set_user_setting(user_id, "send_as", new_val)
        await rexbots.set_media_preference(user_id, new_val.lower())
        await callback_query.answer(f"Send as set to {new_val}")

    elif action == "thumb_info":
        thumb_id = await rexbots.get_thumbnail(user_id)
        if thumb_id:
            await callback_query.answer("Thumbnail is currently SET. Use /del_thumb to remove.", show_alert=True)
        else:
            await callback_query.answer("Thumbnail is NOT SET. Reply to an image with /set_thumb to set one.", show_alert=True)
        return

    text, keyboard = await build_settings_panel(user_id)
    try:
        await callback_query.message.edit_text(text, reply_markup=keyboard)
    except Exception:
        pass


__module__ = "User Settings"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖴𝗌𝖾𝗋 𝖲𝖾𝗍𝗍𝗂𝗇𝗀𝗌
───────────────────────

 ✧ /us : 𝖵𝗂𝖾𝗐 𝖠𝗇𝖽 𝖢𝗈𝗇𝖿𝗂𝗀𝗎𝗋𝖾 𝖸𝗈𝗎𝗋 𝖴𝗌𝖾𝗋 𝖮𝗉𝗍𝗂𝗈𝗇𝗌.
 ✧ /usersettings : 𝖵𝗂𝖾𝗐 𝖠𝗇𝖽 𝖢𝗈𝗇𝖿𝗂𝗀𝗎𝗋𝖾 𝖸𝗈𝗎𝗋 𝖴𝗌𝖾𝗋 𝖮𝗉𝗍𝗂𝗈𝗇𝗌.

❐ 𝖭𝗈𝗍𝖾 : 𝖢𝗈𝗇𝖿𝗂𝗀𝗎𝗋𝖾 𝖢𝖱𝖥 𝖱𝖾𝗌𝗈𝗅𝗎𝗍𝗂𝗈𝗇 𝖯𝗋𝖾𝗌𝖾𝗍 𝖳𝗎𝗇𝖾 𝖢𝗈𝖽𝖾𝖼𝗌 𝖠𝗎𝗍𝗈 𝖤𝗇𝖼𝗈𝖽𝖾 𝖠𝗇𝖽 𝖲𝖾𝗇𝖽 𝖠𝗌.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
