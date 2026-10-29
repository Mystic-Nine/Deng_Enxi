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
__help__ = """**Task Queue Commands**

- `/queue`: View currently active running task and tasks queued in line.
"""
