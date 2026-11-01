from pyrogram import filters, Client, enums
from pyrogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from Deng_Enxi import app
from config import config

_DONATE_NETWORKS = {
    "dn_btc": ("₿ Bitcoin (BTC)", "DONATE_BTC_ADDRESS"),
    "dn_usdt": ("💲 USDT (TRC20)", "DONATE_USDT_TRC20_ADDRESS"),
    "dn_eth": ("💎 Ethereum (ETH)", "DONATE_ETH_ADDRESS"),
    "dn_bnb": ("🟡 BNB (BEP20)", "DONATE_BNB_BEP20_ADDRESS"),
}

def _donate_menu_markup():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("₿ Bitcoin", callback_data="dn_btc"),
            InlineKeyboardButton("💲 USDT (TRC20)", callback_data="dn_usdt"),
        ],
        [
            InlineKeyboardButton("💎 Ethereum", callback_data="dn_eth"),
            InlineKeyboardButton("🟡 BNB (BEP20)", callback_data="dn_bnb"),
        ],
        [InlineKeyboardButton("💳 Other Methods", callback_data="dn_others")],
        [InlineKeyboardButton("✗ Close ✗", callback_data="dn_close")],
    ])

_DONATE_TEXT = (
    "<b>💸 Support & Donate</b>\n\n"
    "Support the development of this project by contributing. "
    "Your small help keeps our servers alive and fast! 🚀\n\n"
    "──────────────────────\n"
    "<b>Select payment network 👇</b>"
)

@app.on_message(filters.command("donate", prefixes=config.COMMAND_PREFIXES) & (filters.private))
async def donate_menu(client: Client, message: Message):
    await message.reply_text(
        text=_DONATE_TEXT,
        reply_markup=_donate_menu_markup(),
        disable_web_page_preview=True,
        quote=message.chat.type != enums.ChatType.PRIVATE,
    )

@app.on_callback_query(filters.regex(r"^dn_(btc|usdt|eth|bnb)$"))
async def donate_network_callback(client: Client, query: CallbackQuery):
    label, attr = _DONATE_NETWORKS[query.data]
    address = getattr(config, attr, "") or ""

    if not address:
        await query.answer("This network isn't configured yet - ask the bot owner to add it.", show_alert=True)
        return

    text = (
        f"<b>{label} Address</b>\n\n"
        f"<code>{address}</code>\n\n"
        f"<i>Tap the address above to copy it.</i>\n\n"
        f"Thank you for your support! 💜"
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back", callback_data="dn_back")],
        [InlineKeyboardButton("✗ Close ✗", callback_data="dn_close")],
    ])
    await query.message.edit_text(text, reply_markup=markup, disable_web_page_preview=True)
    await query.answer()

@app.on_callback_query(filters.regex(r"^dn_others$"))
async def donate_others_callback(client: Client, query: CallbackQuery):
    text = f"<b>💳 Other Methods</b>\n\n{getattr(config, 'DONATE_OTHER_METHODS', '')}"
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back", callback_data="dn_back")],
        [InlineKeyboardButton("✗ Close ✗", callback_data="dn_close")],
    ])
    await query.message.edit_text(text, reply_markup=markup, disable_web_page_preview=True)
    await query.answer()

@app.on_callback_query(filters.regex(r"^dn_back$"))
async def donate_back_callback(client: Client, query: CallbackQuery):
    await query.message.edit_text(_DONATE_TEXT, reply_markup=_donate_menu_markup(), disable_web_page_preview=True)
    await query.answer()

@app.on_callback_query(filters.regex(r"^dn_close$"))
async def donate_close_callback(client: Client, query: CallbackQuery):
    try:
        await query.message.delete()
    except Exception:
        await query.answer("❌ Couldn't close this menu.", show_alert=True)

__module__ = "Donate"

__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖣𝗈𝗇𝖺𝗍𝖾
───────────────────────

 ✧ /donate : 𝖮𝗉𝖾𝗇𝗌 𝖠 𝖬𝖾𝗇𝗎 𝖶𝗂𝗍𝗁 𝖶𝖺𝗅𝗅𝖾𝗍 𝖠𝖽𝖽𝗋𝖾𝗌𝗌𝖾𝗌 𝖳𝗈 𝖲𝗎𝗉𝗉𝗈𝗋𝗍 𝖳𝗁𝖾 𝖯𝗋𝗈𝗃𝖾𝖼𝗍.

❐ 𝖭𝗈𝗍𝖾 : 𝖣𝗈𝗇𝖺𝗍𝗂𝗈𝗇 𝖦𝗂𝗏𝖾𝗌 𝖴𝗌 𝖬𝗈𝗍𝗂𝗏𝖺𝗍𝗂𝗈𝗇 𝖳𝗈 𝖦𝗂𝗏𝖾𝗌 𝖸𝗈𝗎 𝖬𝗈𝗋𝖾 𝖡𝖾𝗍𝗍𝖾𝗋 𝖲𝖾𝗋𝗏𝗂𝖼𝖾.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
