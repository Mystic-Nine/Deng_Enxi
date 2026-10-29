import asyncio
import logging
from contextlib import asynccontextmanager
from pyrogram.types import Message
from pyrogram.errors import MessageNotModified

logger = logging.getLogger(__name__)


async def update_status_msg(msg: Message, text: str):
    """Safely updates a Pyrogram message text or photo/media caption."""
    if not msg:
        return
    try:
        if msg.photo or msg.document or msg.video or msg.animation or msg.audio:
            await msg.edit_caption(caption=text)
        else:
            await msg.edit_text(text=text)
    except MessageNotModified:
        pass
    except Exception as e:
        logger.warning(f"Failed to update status message: {e}")


class TaskItem:
    def __init__(self, task_name: str, user_id: int, user_name: str, status_msg: Message = None):
        self.task_name = task_name
        self.user_id = user_id
        self.user_name = user_name
        self.status_msg = status_msg
        self.event = asyncio.Event()


class TaskQueueManager:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._running_task: TaskItem | None = None
        self._waiting_queue: list[TaskItem] = []

    def get_current_task(self) -> TaskItem | None:
        return self._running_task

    def get_waiting_queue(self) -> list[TaskItem]:
        return list(self._waiting_queue)

    async def _notify_queue_positions(self):
        async with self._lock:
            active_name = self._running_task.task_name if self._running_task else "Starting..."
            for pos, item in enumerate(self._waiting_queue, 1):
                updated_text = (
                    f"🕒 **Task Queued!**\n\n"
                    f"• **Task:** `{item.task_name}`\n"
                    f"• **Queue Position:** #{pos}\n"
                    f"• **Active Task:** `{active_name}`\n\n"
                    f"Please wait... Your task will start automatically when it's your turn."
                )
                asyncio.create_task(update_status_msg(item.status_msg, updated_text))

    @asynccontextmanager
    async def run_task(self, task_name: str, user_id: int, user_name: str, status_msg: Message = None):
        task_item = TaskItem(task_name=task_name, user_id=user_id, user_name=user_name, status_msg=status_msg)

        async with self._lock:
            if self._running_task is None:
                self._running_task = task_item
                is_queued = False
            else:
                self._waiting_queue.append(task_item)
                is_queued = True

        if is_queued:
            pos = len(self._waiting_queue)
            queue_text = (
                f"🕒 **Task Queued!**\n\n"
                f"• **Task:** `{task_name}`\n"
                f"• **Queue Position:** #{pos}\n"
                f"• **Active Task:** `{self._running_task.task_name if self._running_task else 'Running'}` (by {self._running_task.user_name if self._running_task else 'User'})\n\n"
                f"Please wait... Your task will start automatically when it's your turn."
            )
            await update_status_msg(status_msg, queue_text)

            # Wait until notified that it is this task's turn
            await task_item.event.wait()

        try:
            yield
        finally:
            async with self._lock:
                if self._running_task == task_item:
                    self._running_task = None
                    if self._waiting_queue:
                        next_item = self._waiting_queue.pop(0)
                        self._running_task = next_item
                        next_item.event.set()

            if is_queued or self._waiting_queue:
                await self._notify_queue_positions()


task_queue = TaskQueueManager()
