import time
import asyncio
from pyrogram import filters, Client
from pyrogram.types import Message
from pyrogram.errors import FloodWait, InputUserDeactivated, UserIsBlocked, PeerIdInvalid
from config import config
from Deng_Enxi import app
from Deng_Enxi.Database.user_db import get_all_users

@app.on_message(filters.command("broadcast", prefixes=config.COMMAND_PREFIXES) & filters.user(config.OWNER_ID))
async def broadcast_command(client: Client, message: Message):
    if not message.reply_to_message:
        await message.reply_text("Please reply to a message to broadcast it.")
        return

    broadcast_msg = message.reply_to_message

    x = await message.reply_text("Starting broadcast...")

    users = await get_all_users()
    total_users = len(users)

    if total_users == 0:
        await x.edit_text("No users found in the database.")
        return

    successful = 0
    failed = 0
    start_time = time.time()

    await x.edit_text(f"Broadcasting to {total_users} users...")

    for user in users:
        try:
            user_id = user["user_id"]
            await broadcast_msg.copy(chat_id=user_id)
            successful += 1
            await asyncio.sleep(0.1)  # small delay to prevent flood waits
        except FloodWait as e:
            await asyncio.sleep(e.value)
            try:
                await broadcast_msg.copy(chat_id=user_id)
                successful += 1
            except Exception:
                failed += 1
        except (InputUserDeactivated, UserIsBlocked, PeerIdInvalid):
            failed += 1
        except Exception:
            failed += 1

    end_time = time.time()
    time_taken = round(end_time - start_time, 2)

    summary_text = (
        f"**📣 Broadcast Completed!**\n\n"
        f"👥 **Total Users:** `{total_users}`\n"
        f"✅ **Successful:** `{successful}`\n"
        f"❌ **Failed:** `{failed}`\n"
        f"⏱ **Time Taken:** `{time_taken} seconds`\n"
    )

    await x.edit_text(summary_text)

__module__ = "𝖡𝖱𝖮𝖠𝖣𝖢𝖠𝖲𝖳"

__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖡𝗋𝗈𝖺𝖽𝖼𝖺𝗌𝗍
───────────────────────

 ✧ /broadcast : 𝖱𝖾𝗉𝗅𝗒 𝖳𝗈 𝖠 𝖬𝖾𝗌𝗌𝖺𝗀𝖾 𝖳𝗈 𝖡𝗋𝗈𝖺𝖽𝖼𝖺𝗌𝗍 𝖨𝗍 𝖳𝗈 𝖠𝗅𝗅 𝖴𝗌𝖾𝗋𝗌 𝖨𝗇 𝖳𝗁𝖾 𝖣𝖺𝗍𝖺𝖻𝖺𝗌𝖾.

❐ 𝖭𝗈𝗍𝖾 : 𝖳𝗁𝗂𝗌 𝖢𝗈𝗆𝗆𝖺𝗇𝖽 𝖢𝖺𝗇 𝖮𝗇𝗅𝗒 𝖡𝖾 𝖤𝗑𝖾𝖼𝗎𝗍𝖾𝖽 𝖡𝗒 𝖡𝗈𝗍 𝖮𝗐𝗇𝖾𝗋.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
