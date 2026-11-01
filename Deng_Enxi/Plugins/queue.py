from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.task_queue import task_queue

@app.on_message(filters.command(["queue", "status_queue"], prefixes=config.COMMAND_PREFIXES))
async def queue_status_cmd(client: Client, message: Message):
    current_task = task_queue.get_current_task()
    waiting_queue = task_queue.get_waiting_queue()

    if not current_task and not waiting_queue:
        return await message.reply_text("✨ **Task Queue Status:**\n\nNo tasks are currently running or waiting in queue.")

    lines = ["📊 **Bot Task Queue Status**\n"]

    if current_task:
        lines.append(f"▶️ **Active Task:** `{current_task.task_name}` (Started by {current_task.user_name})")
    else:
        lines.append("▶️ **Active Task:** None")

    lines.append(f"\n👥 **Waiting in Queue:** {len(waiting_queue)} task(s)\n")

    if waiting_queue:
        for idx, item in enumerate(waiting_queue, 1):
            lines.append(f"#{idx}. `{item.task_name}` (by {item.user_name})")

    await message.reply_text("\n".join(lines))

__module__ = "Task Queue"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖳𝖺𝗌𝗄 𝖰𝗎𝖾𝗎𝖾
───────────────────────

 ✧ /queue : 𝖵𝗂𝖾𝗐 𝖢𝗎𝗋𝗋𝖾𝗇𝗍𝗅𝗒 𝖠𝖼𝗍𝗂𝗏𝖾 𝖱𝗎𝗇𝗇𝗂𝗇𝗀 𝖳𝖺𝗌𝗄 𝖠𝗇𝖽 𝖳𝖺𝗌𝗄𝗌 𝖰𝗎𝖾𝗎𝖾𝖽 𝖨𝗇 𝖫𝗂𝗇𝖾.

❐ 𝖭𝗈𝗍𝖾 : 𝖬𝗈𝗇𝗂𝗍𝗈𝗋 𝖳𝗁𝖾 𝖯𝗋𝗈𝗀𝗋𝖾𝗌𝗌 𝖠𝗇𝖽 𝖰𝗎𝖾𝗎𝖾 𝖲𝗍𝖺𝗍𝗎𝗌 𝖮𝖿 𝖠𝗅𝗅 𝖡𝖺𝖼𝗄𝗀𝗋𝗈𝗎𝗇𝖽 𝖳𝖺𝗌𝗄𝗌.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
