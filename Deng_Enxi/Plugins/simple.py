import os
import asyncio
from pyrogram import filters, Client
from pyrogram.types import Message
from Deng_Enxi import app
from config import config
from Deng_Enxi.Functions.task_queue import task_queue
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor()

def generate_video(video_path):
    from moviepy import ColorClip
    clip = ColorClip(size=(640, 480), color=(255, 0, 0), duration=30)
    clip.write_videofile(video_path, fps=24, logger=None)

@app.on_message(filters.command(["simple"], prefixes=config.COMMAND_PREFIXES))
async def simple_cmd(client: Client, message: Message):
    msg = await message.reply_text("⏳ 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝗂𝗇𝗀 𝖲𝗂𝗆𝗉𝗅𝖾 𝖵𝗂𝖽𝖾𝗈... 𝖯𝗅𝖾𝖺𝗌𝖾 𝖶𝖺𝗂𝗍.")

    user_id = message.from_user.id if message.from_user else 0
    user_name = message.from_user.first_name if message.from_user else "User"

    async with task_queue.run_task("Simple Video", user_id, user_name, msg):
        try:
            video_path = f"simple_{message.from_user.id}.mp4"
            await asyncio.get_event_loop().run_in_executor(executor, generate_video, video_path)

            from Deng_Enxi.Database.rename_db import rename_db
            rexbots = rename_db
            user_settings = await rexbots.get_user_settings(user_id)
            send_as_setting = user_settings.get("send_as", "Document").lower() if user_settings else "document"

            if send_as_setting == "document":
                await message.reply_document(document=video_path)
            else:
                await message.reply_video(video=video_path)
            await msg.delete()
            if os.path.exists(video_path):
                os.remove(video_path)

        except Exception as e:
            await msg.edit_text(f"Error: {e}")

__module__ = "Simple Video"
__help__ = """㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 : 𝖲𝗂𝗆𝗉𝗅𝖾 𝖵𝗂𝖽𝖾𝗈
───────────────────────

 ✧ /simple : 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝖾𝗌 𝖠 𝖲𝗂𝗆𝗉𝗅𝖾 30 𝖲𝖾𝖼𝗈𝗇𝖽𝗌 𝖵𝗂𝖽𝖾𝗈.

❐ 𝖭𝗈𝗍𝖾 : 𝖰𝗎𝗂𝖼𝗄 𝖵𝗂𝖽𝖾𝗈 𝖦𝖾𝗇𝖾𝗋𝖺𝗍𝗂𝗈𝗇 𝖳𝗈𝗈𝗅.

───────────────────────
〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾
"""
