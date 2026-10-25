# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
from Deng_Enxi.Database.rename_db import rename_db
from Deng_Enxi.Database.metadata_db import metadata_db
rexbots = rename_db
from pyrogram import Client, filters
from Deng_Enxi import app
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from config import config as Config
# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_message(filters.command("metadata"))
async def metadata(client, message):
    user_id = message.from_user.id

    # Fetch user metadata from the database
    current = await metadata_db.get_metadata(user_id)
    title = await metadata_db.get_title(user_id)
    author = await metadata_db.get_author(user_id)
    artist = await metadata_db.get_artist(user_id)
    video = await metadata_db.get_video(user_id)
    audio = await metadata_db.get_audio(user_id)
    subtitle = await metadata_db.get_subtitle(user_id)
    encoded_by = await metadata_db.get_encoded_by(user_id)
    custom_tag = await metadata_db.get_custom_tag(user_id)
    comment = await metadata_db.get_comment(user_id)
    dubbed_by = await metadata_db.get_dubbed_by(user_id)
    channel = await metadata_db.get_channel(user_id)
    website = await metadata_db.get_website(user_id)
    copyright = await metadata_db.get_copyright(user_id)
    publisher = await metadata_db.get_publisher(user_id)
    encoder = await metadata_db.get_encoder(user_id)
    source = await metadata_db.get_source(user_id)
    studio = await metadata_db.get_studio(user_id)
    official_site = await metadata_db.get_official_site(user_id)

    # Display the current metadata
    text = f"""
**㊋ Yᴏᴜʀ Mᴇᴛᴀᴅᴀᴛᴀ ɪꜱ ᴄᴜʀʀᴇɴᴛʟʏ: {current}**

**◈ Tɪᴛʟᴇ ▹** `{title if title != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Aᴜᴛʜᴏʀ ▹** `{author if author != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Aʀᴛɪꜱᴛ ▹** `{artist if artist != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Aᴜᴅɪᴏ ▹** `{audio if audio != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Sᴜʙᴛɪᴛʟᴇ ▹** `{subtitle if subtitle != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Vɪᴅᴇᴏ ▹** `{video if video != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Eɴᴄᴏᴅᴇᴅ Bʏ ▹** `{encoded_by if encoded_by != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Cᴜsᴛᴏᴍ Tᴀɢ ▹** `{custom_tag if custom_tag != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Comment ▹** `{comment if comment != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Dubbed By ▹** `{dubbed_by if dubbed_by != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Channel ▹** `{channel if channel != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Website ▹** `{website if website != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Copyright ▹** `{copyright if copyright != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Publisher ▹** `{publisher if publisher != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Encoder ▹** `{encoder if encoder != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Source ▹** `{source if source != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Studio ▹** `{studio if studio != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Official Site ▹** `{official_site if official_site != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
    """

    # Inline buttons to toggle metadata
    buttons = [
        [
            InlineKeyboardButton(f"Oɴ{' ✅' if current == 'On' else ''}", callback_data='on_metadata'),
            InlineKeyboardButton(f"Oғғ{' ✅' if current == 'Off' else ''}", callback_data='off_metadata')
        ],
        [
            InlineKeyboardButton("Hᴏᴡ ᴛᴏ Sᴇᴛ Mᴇᴛᴀᴅᴀᴛᴀ...!!", callback_data="metainfo")
        ]
    ]
    keyboard = InlineKeyboardMarkup(buttons)

    await message.reply_text(text=text, reply_markup=keyboard, disable_web_page_preview=True)

# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_callback_query(filters.regex("^(on_metadata|off_metadata|metainfo)$"))
async def metadata_callback(client, query: CallbackQuery):
    user_id = query.from_user.id
    data = query.data

    if data == "on_metadata":
        await metadata_db.set_metadata(user_id, "On")
    elif data == "off_metadata":
        await metadata_db.set_metadata(user_id, "Off")
    elif data == "metainfo":
        await query.message.edit_text("<b><u>ᴍᴀɴᴀɢɪɴɢ ᴍᴇᴛᴀᴅᴀᴛᴀ ғᴏʀ ʏᴏᴜʀ ᴠɪᴅᴇᴏs ᴀɴᴅ ғɪʟᴇs</u></b> \n\n<b><u>ᴠᴀʀɪᴏᴜꜱ ᴍᴇᴛᴀᴅᴀᴛᴀ:</u></b> \n\n- <b>ᴛɪᴛʟᴇ</b>: Descriptive title of the media. \n- <b>ᴀᴜᴛʜᴏʀ</b>: The creator or owner of the media. \n- <b>ᴀʀᴛɪꜱᴛ</b>: The artist associated with the media. \n- <b>ᴀᴜᴅɪᴏ</b>: Title or description of audio content. \n- <b>ꜱᴜʙᴛɪᴛʟᴇ</b>: Title of subtitle content. \n- <b>ᴠɪᴅᴇᴏ</b>: Title or description of video content. \n\n<b><u>ᴄᴏᴍᴍᴀɴᴅꜱ ᴛᴏ ᴛᴜʀɴ ᴏɴ ᴏғғ ᴍᴇᴛᴀᴅᴀᴛᴀ:</u></b> \n➜ /metadata: Turn on or off metadata. \n\n<b><u>ᴄᴏᴍᴍᴀɴᴅꜱ ᴛᴏ ꜱᴇᴛ ᴍᴇᴛᴀᴅᴀᴛᴀ:</u></b> \n\n➜ /settitle: Set a custom title of media. \n➜ /setauthor: Set the author. \n➜ /setartist: Set the artist. \n➜ /setaudio: Set audio title. \n➜ /setsubtitle: Set subtitle title. \n➜ /setvideo: Set video title. \n➜ /setencoded_by: Set encoded by title. \n➜ /setcustom_tag: Set custom tag title. \n➜ /setcomment: Set comment title. \n➜ /setdubbed_by: Set dubbed by title. \n➜ /setchannel: Set channel title. \n➜ /setwebsite: Set website title. \n➜ /setcopyright: Set copyright title. \n➜ /setpublisher: Set publisher title. \n➜ /setencoder: Set encoder title. \n➜ /setsource: Set source title. \n➜ /setstudio: Set studio title. \n➜ /setofficial_site: Set official site title. \n\n<b><u>ᴇxᴀᴍᴘʟᴇ:</u></b> /settitle Your Title Here \n\n<b>ᴜꜱᴇ ᴛʜᴇꜱᴇ ᴄᴏᴍᴍᴀɴᴅꜱ ᴛᴏ ᴇɴʀɪᴄʜ ʏᴏᴜʀ ᴍᴇᴅɪᴀ ᴡɪᴛʜ ᴀᴅᴅɪᴛɪᴏɴᴀʟ ᴍᴇᴛᴀᴅᴀᴛᴀ ɪɴꜰᴏʀᴍᴀᴛɪᴏɴ!</b>",
            disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("Hᴏᴍᴇ", callback_data="start"),
                    InlineKeyboardButton("Bᴀᴄᴋ", callback_data="commands")
                ]
            ])
        )
        return
# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
    # Fetch updated metadata after toggling
    current = await metadata_db.get_metadata(user_id)
    title = await metadata_db.get_title(user_id)
    author = await metadata_db.get_author(user_id)
    artist = await metadata_db.get_artist(user_id)
    video = await metadata_db.get_video(user_id)
    audio = await metadata_db.get_audio(user_id)
    subtitle = await metadata_db.get_subtitle(user_id)
    encoded_by = await metadata_db.get_encoded_by(user_id)
    custom_tag = await metadata_db.get_custom_tag(user_id)
    comment = await metadata_db.get_comment(user_id)
    dubbed_by = await metadata_db.get_dubbed_by(user_id)
    channel = await metadata_db.get_channel(user_id)
    website = await metadata_db.get_website(user_id)
    copyright = await metadata_db.get_copyright(user_id)
    publisher = await metadata_db.get_publisher(user_id)
    encoder = await metadata_db.get_encoder(user_id)
    source = await metadata_db.get_source(user_id)
    studio = await metadata_db.get_studio(user_id)
    official_site = await metadata_db.get_official_site(user_id)

    # Updated metadata message after toggle
    text = f"""
**㊋ Yᴏᴜʀ Mᴇᴛᴀᴅᴀᴛᴀ ɪꜱ ᴄᴜʀʀᴇɴᴛʟʏ: {current}**

**◈ Tɪᴛʟᴇ ▹** `{title if title != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Aᴜᴛʜᴏʀ ▹** `{author if author != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Aʀᴛɪꜱᴛ ▹** `{artist if artist != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Aᴜᴅɪᴏ ▹** `{audio if audio != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Sᴜʙᴛɪᴛʟᴇ ▹** `{subtitle if subtitle != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Vɪᴅᴇᴏ ▹** `{video if video != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Eɴᴄᴏᴅᴇᴅ Bʏ ▹** `{encoded_by if encoded_by != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Cᴜsᴛᴏᴍ Tᴀɢ ▹** `{custom_tag if custom_tag != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Comment ▹** `{comment if comment != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Dubbed By ▹** `{dubbed_by if dubbed_by != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Channel ▹** `{channel if channel != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Website ▹** `{website if website != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Copyright ▹** `{copyright if copyright != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Publisher ▹** `{publisher if publisher != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Encoder ▹** `{encoder if encoder != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Source ▹** `{source if source != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Studio ▹** `{studio if studio != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
**◈ Official Site ▹** `{official_site if official_site != 'CantarellaBots' else 'Nᴏᴛ ꜰᴏᴜɴᴅ'}`
    """

    # Update inline buttons
    buttons = [
        [
            InlineKeyboardButton(f"Oɴ{' ✅' if current == 'On' else ''}", callback_data='on_metadata'),
            InlineKeyboardButton(f"Oғғ{' ✅' if current == 'Off' else ''}", callback_data='off_metadata')
        ],
        [
            InlineKeyboardButton("Hᴏᴡ ᴛᴏ Sᴇᴛ Mᴇᴛᴀᴅᴀᴛᴀ...!!", callback_data="metainfo")
        ]
    ]
    await query.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(buttons), disable_web_page_preview=True)


@app.on_message(filters.private & filters.command('settitle'))
async def title(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /settitle Encoded By @RexBots_Official**")
    title = message.text.split(" ", 1)[1]
    await metadata_db.set_title(message.from_user.id, title=title)
    await message.reply_text("**✅ Tɪᴛʟᴇ Sᴀᴠᴇᴅ**")
# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_message(filters.private & filters.command('setauthor'))
async def author(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Aᴜᴛʜᴏʀ\n\nExᴀᴍᴩʟᴇ:- /setauthor @RexBots_Official**")
    author = message.text.split(" ", 1)[1]
    await metadata_db.set_author(message.from_user.id, author=author)
    await message.reply_text("**✅ Aᴜᴛʜᴏʀ Sᴀᴠᴇᴅ**")
# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_message(filters.private & filters.command('setartist'))
async def artist(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Aʀᴛɪꜱᴛ\n\nExᴀᴍᴩʟᴇ:- /setartist RexBots_Official**")
    artist = message.text.split(" ", 1)[1]
    await metadata_db.set_artist(message.from_user.id, artist=artist)
    await message.reply_text("**✅ Aʀᴛɪꜱᴛ Sᴀᴠᴇᴅ**")
# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_message(filters.private & filters.command('setaudio'))
async def audio(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Aᴜᴅɪᴏ Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setaudio @RexBots_Official**")
    audio = message.text.split(" ", 1)[1]
    await metadata_db.set_audio(message.from_user.id, audio=audio)
    await message.reply_text("**✅ Aᴜᴅɪᴏ Sᴀᴠᴇᴅ**")
# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_message(filters.private & filters.command('setsubtitle'))
async def subtitle(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Sᴜʙᴛɪᴛʟᴇ Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setsubtitle @RexBots_Official**")
    subtitle = message.text.split(" ", 1)[1]
    await metadata_db.set_subtitle(message.from_user.id, subtitle=subtitle)
    await message.reply_text("**✅ Sᴜʙᴛɪᴛʟᴇ Sᴀᴠᴇᴅ**")
# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_message(filters.private & filters.command('setvideo'))
async def video(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Vɪᴅᴇᴏ Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setvideo Encoded by @RexBots_Official**")
    video = message.text.split(" ", 1)[1]
    await metadata_db.set_video(message.from_user.id, video=video)
    await message.reply_text("**✅ Vɪᴅᴇᴏ Sᴀᴠᴇᴅ**")
# ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_message(filters.private & filters.command('setencoded_by'))
async def encoded_by(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Eɴᴄᴏᴅᴇᴅ Bʏ Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setencoded_by @RexBots_Official**")
    encoded_by = message.text.split(" ", 1)[1]
    await metadata_db.set_encoded_by(message.from_user.id, encoded_by=encoded_by)
    await message.reply_text("**✅ Eɴᴄᴏᴅᴇᴅ Bʏ Sᴀᴠᴇᴅ**")
 # ----------------------------------------
# 𝐌𝐀𝐃𝐄 𝐁𝐘 𝐀𝐁𝐇𝐈
# 𝐓𝐆 𝐈𝐃 : @𝐂𝐋𝐔𝐓𝐂𝐇𝟎𝟎𝟖
# 𝐀𝐍𝐘 𝐈𝐒𝐒𝐔𝐄𝐒 𝐎𝐑 𝐀𝐃𝐃𝐈𝐍𝐆 𝐌𝐎𝐑𝐄 𝐓𝐇𝐈𝐍𝐆𝐬 𝐂𝐀𝐍 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌𝐄
# ----------------------------------------
@app.on_message(filters.private & filters.command('setcustom_tag'))
async def custom_tag(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Cᴜsᴛᴏᴍ Tᴀɢ Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setcustom_tag @RexBots_Official**")
    custom_tag = message.text.split(" ", 1)[1]
    await metadata_db.set_custom_tag(message.from_user.id, custom_tag=custom_tag)
    await message.reply_text("**✅ Cᴜsᴛᴏᴍ Tᴀɢ Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setcomment'))
async def comment(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Comment Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setcomment @RexBots_Official**")
    comment = message.text.split(" ", 1)[1]
    await metadata_db.set_comment(message.from_user.id, comment=comment)
    await message.reply_text("**✅ Comment Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setdubbed_by'))
async def dubbed_by(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Dubbed By Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setdubbed_by @RexBots_Official**")
    dubbed_by = message.text.split(" ", 1)[1]
    await metadata_db.set_dubbed_by(message.from_user.id, dubbed_by=dubbed_by)
    await message.reply_text("**✅ Dubbed By Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setchannel'))
async def channel(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Channel Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setchannel @RexBots_Official**")
    channel = message.text.split(" ", 1)[1]
    await metadata_db.set_channel(message.from_user.id, channel=channel)
    await message.reply_text("**✅ Channel Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setwebsite'))
async def website(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Website Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setwebsite @RexBots_Official**")
    website = message.text.split(" ", 1)[1]
    await metadata_db.set_website(message.from_user.id, website=website)
    await message.reply_text("**✅ Website Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setcopyright'))
async def copyright(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Copyright Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setcopyright @RexBots_Official**")
    copyright = message.text.split(" ", 1)[1]
    await metadata_db.set_copyright(message.from_user.id, copyright=copyright)
    await message.reply_text("**✅ Copyright Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setpublisher'))
async def publisher(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Publisher Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setpublisher @RexBots_Official**")
    publisher = message.text.split(" ", 1)[1]
    await metadata_db.set_publisher(message.from_user.id, publisher=publisher)
    await message.reply_text("**✅ Publisher Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setencoder'))
async def encoder(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Encoder Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setencoder @RexBots_Official**")
    encoder = message.text.split(" ", 1)[1]
    await metadata_db.set_encoder(message.from_user.id, encoder=encoder)
    await message.reply_text("**✅ Encoder Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setsource'))
async def source(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Source Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setsource @RexBots_Official**")
    source = message.text.split(" ", 1)[1]
    await metadata_db.set_source(message.from_user.id, source=source)
    await message.reply_text("**✅ Source Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setstudio'))
async def studio(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Studio Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setstudio @RexBots_Official**")
    studio = message.text.split(" ", 1)[1]
    await metadata_db.set_studio(message.from_user.id, studio=studio)
    await message.reply_text("**✅ Studio Sᴀᴠᴇᴅ**")

@app.on_message(filters.private & filters.command('setofficial_site'))
async def official_site(client, message):
    if len(message.command) == 1:
        return await message.reply_text(
            "**Gɪᴠᴇ Tʜᴇ Official Site Tɪᴛʟᴇ\n\nExᴀᴍᴩʟᴇ:- /setofficial_site @RexBots_Official**")
    official_site = message.text.split(" ", 1)[1]
    await metadata_db.set_official_site(message.from_user.id, official_site=official_site)
    await message.reply_text("**✅ Official Site Sᴀᴠᴇᴅ**")
