import os
import hashlib
import importlib
import asyncio
from pyrogram import filters, Client, idle
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery, Message
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified
from Deng_Enxi import app, log, telebot, scheduler
from config import config
from Deng_Enxi.Database.user_db import add_user
from Deng_Enxi.Functions.on_start import edit_restart_message, clear_downloads_folder
from Deng_Enxi.Functions.state import initialize_services

MODULES = ["Plugins"]
LOADED_MODULES = {}

START_PIC = "https://graph.org/file/8418d0dc3739cc0a84aa3-753b12423e927ff79c.jpg"

def _module_id(name: str) -> str:
    """Short, stable id for a module name - does NOT depend on how many other
    modules exist or their sort order, so old /help messages keep working
    correctly even after modules are added/removed in a later deploy."""
    return hashlib.md5(name.encode("utf-8")).hexdigest()[:8]

def get_start_text(first_name: str) -> str:
    return (
        f"✦ Hey, {first_name} 🧸\n\n"
        f"───────────────────────\n\n"
        f"I Am 𝖣𝖾𝗇𝗀 𝖤𝗇𝗑𝗂 ( 𝖵𝗂𝖽𝖾𝗈 𝖳𝗈𝗈𝗅𝗌 )♡, 𝖸𝗈𝗎𝗋 𝖵𝗂𝖽𝖾𝗈 𝖳𝗈𝗈𝗅𝗌 𝖡𝗈𝗍, 𝖣𝖾𝗌𝗂𝗀𝗇𝖾𝖽 𝖳𝗈 𝖧𝖾𝗅𝗉 𝖸𝗈𝗎 𝖶𝗂𝗍𝗁 𝖬𝗎𝗅𝗍𝗂𝗉𝗅𝖾 𝖵𝗂𝖽𝖾𝗈 𝖳𝗈𝗈𝗅𝗌 & 𝖬𝗎𝗅𝗍𝗂 𝖳𝖺𝗌𝗄 𝖲𝗎𝗉𝗉𝗈𝗋𝗍 𝖮𝗇 𝖮𝗇𝖾 𝖡𝗈𝗍.\n\n"
        f"───────────────────────\n\n"
        f"〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾"
    )

def get_main_menu_buttons():
    buttons = [
        [
            InlineKeyboardButton("📄 About", callback_data="source_code"),
            InlineKeyboardButton("🆘 Help", callback_data="Deng_Enxi_help")
        ],
        [
            InlineKeyboardButton("📢 Updates", url="https://t.me/flex_bots"),
            InlineKeyboardButton("💬 Support", url="https://t.me/FlexXD")
        ]
    ]
    return InlineKeyboardMarkup(buttons)

def get_paginated_buttons(page=1, items_per_page=15):
    modules = sorted(LOADED_MODULES.keys())
    total_pages = (len(modules) + items_per_page - 1) // items_per_page
    if total_pages == 0:
        total_pages = 1

    start_idx = (page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    current_modules = modules[start_idx:end_idx]

    buttons = [
        InlineKeyboardButton(mod, callback_data=f"help_{_module_id(mod)}_{page}")
        for mod in current_modules
    ]
    button_rows = [buttons[i:i + 3] for i in range(0, len(buttons), 3)]

    nav_buttons = []
    if page > 1:
        nav_buttons.append(InlineKeyboardButton("⬅️ 𝖯𝗋𝖾𝗏", callback_data=f"area_{page - 1}"))
    nav_buttons.append(InlineKeyboardButton("❌ 𝖢𝗅𝗈𝗌𝖾", callback_data="delete"))
    if page < total_pages:
        nav_buttons.append(InlineKeyboardButton("𝖭𝖾𝗑𝗍 ➡️", callback_data=f"area_{page + 1}"))

    button_rows.append(nav_buttons)

    button_rows.append([
        InlineKeyboardButton("🔙 𝖡𝖺𝖼𝗄", callback_data="st_back")
    ])

    return InlineKeyboardMarkup(button_rows)

@app.on_message(filters.command("start", config.COMMAND_PREFIXES) & filters.private)
async def start_cmd(_, message: Message):
    await add_user(message.from_user.id)

    if len(message.command) > 1 and message.command[1] == "help":
        await help_command(Client, message)
        return

    caption = get_start_text(message.from_user.first_name)
    await message.reply_photo(
        photo=START_PIC,
        caption=caption,
        reply_markup=get_main_menu_buttons(),
        quote=True,
        reply_to_message_id=message.id
    )

@app.on_callback_query(filters.regex(r"^st_back$"))
async def st_back_callback(client, query: CallbackQuery):
    caption = get_start_text(query.from_user.first_name)
    if query.message.photo or query.message.document or query.message.video:
        await query.message.edit_caption(
            caption=caption,
            reply_markup=get_main_menu_buttons()
        )
    else:
        await query.message.edit_text(
            text=caption,
            reply_markup=get_main_menu_buttons()
        )

@app.on_message(filters.command("help", prefixes=config.COMMAND_PREFIXES) & filters.private)
async def help_command(client, message: Message):
    prefixes = " ".join(config.COMMAND_PREFIXES)
    await message.reply(
        text=f"**𝖧𝖾𝗋𝖾 𝗂𝗌 𝗍𝗁𝖾 𝗅𝗂𝗌𝗍 𝗈𝖿 𝖺𝗅𝗅 𝗆𝗒 𝗆𝗈𝖽𝗎𝗅𝖾𝗌!**\n"
             f"**𝖢𝗅𝗂𝖼𝗄 𝗈𝗇 𝖺 𝗆𝗈𝖽𝗎𝗅𝖾 𝖻𝖾𝗅𝗈𝗐 𝗍𝗈 𝗀𝖾𝗍 𝖽𝖾𝗍𝖺𝗂𝗅𝖾𝖽 𝗂𝗇𝖿𝗈𝗋𝗆𝖺𝗍𝗂𝗈𝗇 𝖺𝖻𝗈𝗎𝗍 𝗂𝗍.**\n\n"
             f"🔹 **𝖠𝗏𝖺𝗂𝗅𝖺𝖻𝗅𝖾 𝖯𝗋𝖾𝖿𝗂𝗑𝖾𝗌:** {prefixes} \n\n"
             f"**𝖥𝗈𝗎𝗇𝖽 𝖺 𝖻𝗎𝗀?**\n"
             f"𝖱𝖾𝗉𝗈𝗋𝗍 𝗂𝗍 𝗎𝗌𝗂𝗇𝗀 𝗍𝗁𝖾 /𝖻𝗎𝗀 𝖼𝗈𝗆𝗆𝖺𝗇𝖽, 𝖺𝗇𝖽 𝖨’𝗅𝗅 𝗀𝖾𝗍 𝗂𝗍 𝖿𝗂𝗑𝖾𝖽 𝖺𝗌 𝗌𝗈𝗈𝗇 𝖺𝗌 𝗉𝗈𝗌𝗌𝗂𝖻𝗅𝖾!",
        reply_markup=get_paginated_buttons()
    )

@app.on_callback_query(filters.regex("source_code"))
async def source_code(_, clb: CallbackQuery):
    await clb.answer()
    await clb.message.edit(
        text=(
            "✨ **Name:** Mikasa\n"
            "👨‍💻 **Developer:** [Nobita](https://t.me/Sourov_Nobita)\n\n"
            "🤖 **Bots Under This Community:**\n"
            "   • [Auto Caption Bot](https://t.me/Rare_Auto_Caption_Bot)\n\n"
            "📂 **Source:** [Main Channel](https://t.me/Rare_Bots_Hub)"
        ),
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton("🔙 Bᴀᴄᴋ", callback_data="st_back")
            ]
        ]),
        disable_web_page_preview=True
    )

@app.on_callback_query(filters.regex(r"^Deng_Enxi_help$"))
async def show_help_menu(client, query: CallbackQuery):
    prefixes = " ".join(config.COMMAND_PREFIXES)
    await query.message.edit(
        text=f"**𝖧𝖾𝗋𝖾 𝗂𝗌 𝗍𝗁𝖾 𝗅𝗂𝗌𝗍 𝗈𝖿 𝖺𝗅𝗅 𝗆𝗒 𝗆𝗈𝖽𝗎𝗅𝖾𝗌!**\n"
             f"**𝖢𝗅𝗂𝖼𝗄 𝗈𝗇 𝖺 𝗆𝗈𝖽𝗎𝗅𝖾 𝖻𝖾𝗅𝗈𝗐 𝗍𝗈 𝗀𝖾𝗍 𝖽𝖾𝗍𝖺𝗂𝗅𝖾𝖽 𝗂𝗇𝖿𝗈𝗋𝗆𝖺𝗍𝗂𝗈𝗇 𝖺𝖻𝗈𝗎𝗍 𝗂𝗍.**\n\n"
             f"🔹 **𝖠𝗏𝖺𝗂𝗅𝖺𝖻𝗅𝖾 𝖯𝗋𝖾𝖿𝗂𝗑𝖾𝗌:** {prefixes} \n\n"
             f"**𝖥𝗈𝗎𝗇𝖽 𝖺 𝖻𝗎𝗀?**\n"
             f"𝖱𝖾𝗉𝗈𝗋𝗍 𝗂𝗍 𝗎𝗌𝗂𝗇𝗀 𝗍𝗁𝖾 /𝖻𝗎𝗀 𝖼𝗈𝗆𝗆𝖺𝗇𝖽, 𝖺𝗇𝖽 𝖨’𝗅𝗅 𝗀𝖾𝗍 𝗂𝗍 𝖿𝗂𝗑𝖾𝖽 𝖺𝗌 𝗌𝗈𝗈𝗇 𝖺𝗌 𝗉𝗈𝗌𝗌𝗂𝖻𝗅𝖾!",
        reply_markup=get_paginated_buttons()
    )

@app.on_callback_query(filters.regex(r"^help_[0-9a-f]+_\d+$"))
async def handle_help_callback(client, query: CallbackQuery):
    data = query.data
    try:
        parts = data.split("_")
        module_id = parts[1]
        current_page = int(parts[2])

        module_name = next((name for name in LOADED_MODULES if _module_id(name) == module_id), None)
        if module_name is None:
            await query.answer("This module no longer exists (the bot may have been updated). Please run /help again.", show_alert=True)
            return

        help_text = LOADED_MODULES.get(module_name, "No help available for this module.")

        await query.message.edit(
            text=f"{help_text}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 𝖡𝖺𝖼𝗄", callback_data=f"area_{current_page}")]
            ])
        )
        await query.answer()
    except (ValueError, IndexError):
        await query.answer(
            "This menu is outdated (the bot was updated since it was sent). Please run /help again.",
            show_alert=True
        )
    except Exception as e:
        log.warning(f"handle_help_callback failed for {data}: {e}")
        await query.answer("Couldn't open this module's help right now. Please try again.", show_alert=True)

@app.on_callback_query(filters.regex(r"^area_\d+$"))
async def handle_pagination_callback(client, query: CallbackQuery):
    data = query.data
    try:
        page = int(data[5:])
        prefixes = " ".join(config.COMMAND_PREFIXES)

        await query.message.edit(
            text=f"**𝖧𝖾𝗋𝖾 𝗂𝗌 𝗍𝗁𝖾 𝗅𝗂𝗌𝗍 𝗈𝖿 𝖺𝗅𝗅 𝗆𝗒 𝗆𝗈𝖽𝗎𝗅𝖾𝗌!**\n"
                 f"**𝖢𝗅𝗂𝖼𝗄 𝗈𝗇 𝖺 𝗆𝗈𝖽𝗎𝗅𝖾 𝖻𝖾𝗅𝗈𝗐 𝗍𝗈 𝗀𝖾𝗍 𝖽𝖾𝗍𝖺𝗂𝗅𝖾𝖽 𝗂𝗇𝖿𝗈𝗋𝗆𝖺𝗍𝗂𝗈𝗇 𝖺𝖻𝗈𝗎𝗍 𝗂𝗍.**\n\n"
                 f"🔹 **𝖠𝗏𝖺𝗂𝗅𝖺𝖻𝗅𝖾 𝖯𝗋𝖾𝖿𝗂𝗑𝖾𝗌:** {prefixes} \n\n"
                 f"**𝖥𝗈𝗎𝗇𝖽 𝖺 𝖻𝗎𝗀?**\n"
                 f"𝖱𝖾𝗉𝗈𝗋𝗍 𝗂𝗍 𝗎𝗌𝗂𝗇𝗀 𝗍𝗁𝖾 /𝖻𝗎𝗀 𝖼𝗈𝗆𝗆𝖺𝗇𝖽, 𝖺𝗇𝖽 𝖨’𝗅𝗅 𝗀𝖾𝗍 𝗂𝗍 𝖿𝗂𝗑𝖾𝖽 𝖺𝗌 𝗌𝗈𝗈𝗇 𝖺𝗌 𝗉𝗈𝗌𝗌𝗂𝖻𝗅𝖾!",
            reply_markup=get_paginated_buttons(page)
        )
        await query.answer()
    except Exception as e:
        if isinstance(e, MessageNotModified):
            await query.answer()
            return
        log.warning(f"handle_pagination_callback failed: {e}")
        await query.answer("Error occurred while navigating pages. Please try again.", show_alert=True)

@app.on_callback_query(filters.regex("delete"))
async def close_callback(_, query: CallbackQuery):
    await query.message.delete()

@app.on_callback_query(filters.regex(r"^main_menu$"))
async def handle_main_menu_callback(client, query: CallbackQuery):
    prefixes = " ".join(config.COMMAND_PREFIXES)

    try:
        await query.message.edit(
            text=f"**𝖧𝖾𝗋𝖾 𝗂𝗌 𝗍𝗁𝖾 𝗅𝗂𝗌𝗍 𝗈𝖿 𝖺𝗅𝗅 𝗆𝗒 𝗆𝗈𝖽𝗎𝗅𝖾𝗌!**\n"
                 f"**𝖢𝗅𝗂𝖼𝗄 𝗈𝗇 𝖺 𝗆𝗈𝖽𝗎𝗅𝖾 𝖻𝖾𝗅𝗈𝗐 𝗍𝗈 𝗀𝖾𝗍 𝖽𝖾𝗍𝖺𝗂𝗅𝖾𝖽 𝗂𝗇𝖿𝗈𝗋𝗆𝖺𝗍𝗂𝗈𝗇 𝖺𝖻𝗈𝗎𝗍 𝗂𝗍.**\n\n"
                 f"🔹 **𝖠𝗏𝖺𝗂𝗅𝖺𝖻𝗅𝖾 𝖯𝗋𝖾𝖿𝗂𝗑𝖾𝗌:** {prefixes} \n\n"
                 f"**𝖥𝗈𝗎𝗇𝖽 𝖺 𝖻𝗎𝗀?**\n"
                 f"𝖱𝖾𝗉𝗈𝗋𝗍 𝗂𝗍 𝗎𝗌𝗂𝗇𝗀 𝗍𝗁𝖾 /𝖻𝗎𝗀 𝖼𝗈𝗆𝗆𝖺𝗇𝖽, 𝖺𝗇𝖽 𝖨’𝗅𝗅 𝗀𝖾𝗍 𝗂𝗍 𝖿𝗂𝗑𝖾𝖽 𝖺𝗌 𝗌𝗈𝗈𝗇 𝖺𝗌 𝗉𝗈𝗌𝗌𝗂𝖻𝗅𝖾!",
            reply_markup=get_paginated_buttons()
        )
        await query.answer()
    except Exception as e:
        if isinstance(e, MessageNotModified):
            await query.answer()
            return
        log.warning(f"handle_main_menu_callback failed: {e}")
        await query.answer("Couldn't open the module list right now. Please try again.", show_alert=True)

def load_modules_from_folder(folder_name):
    folder_path = os.path.join(os.path.dirname(__file__), folder_name)
    for filename in os.listdir(folder_path):
        if filename.endswith(".py") and filename != "__init__.py":
            module_name = filename[:-3]
            module = importlib.import_module(f"Deng_Enxi.{folder_name.replace('/', '.')}.{module_name}")
            __module__ = getattr(module, "__module__", None)
            __help__ = getattr(module, "__help__", None)
            if __module__ and __help__:
                LOADED_MODULES[__module__] = __help__

def load_all_modules():
    for folder in MODULES:
        load_modules_from_folder(folder)
    log.info(f"Loaded {len(LOADED_MODULES)} modules: {', '.join(sorted(LOADED_MODULES.keys()))}")


if __name__ == "__main__":
    load_all_modules()

    try:
        loop = asyncio.get_event_loop()

        async def main():
            await app.start()
            await telebot.start(bot_token=config.BOT_TOKEN)

            # Start scheduler before other services? Let's just start it.
            scheduler.start()
            log.info("Async components initialized.")

            bot_details = await app.get_me()
            log.info(f"Bot Configured: Name: {bot_details.first_name}, ID: {bot_details.id}, Username: @{bot_details.username}")

            # Initialize services that might need the client to be running
            initialize_services()
            edit_restart_message()
            clear_downloads_folder()

            log.info("Bot started. Press Ctrl+C to stop.")
            await idle()

        loop.run_until_complete(main())

    except Exception as e:
        log.exception(e)
