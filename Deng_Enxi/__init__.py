from pyrogram import Client
from config import config
import uvloop
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import time 
from datetime import datetime
import pytz
import asyncio

start_time = time.time() 
ist = pytz.timezone("Asia/Kolkata")
start_time_str = datetime.now(ist).strftime("%d-%b-%Y %I:%M:%S %p")

scheduler = AsyncIOScheduler()

open("log.txt", "w").close()

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s - %(levelname)s] - Deng_Enxi - %(message)s",
    datefmt="%d-%b-%y %H:%M:%S",
    handlers=[
        logging.FileHandler("log.txt"),
        logging.StreamHandler(),
    ],
)

logging.getLogger("httpx").setLevel(logging.ERROR)
logging.getLogger("pyrogram").setLevel(logging.ERROR)

log = logging.getLogger(__name__)

uvloop.install()
asyncio.set_event_loop(asyncio.new_event_loop())

class App(Client):
    def __init__(self):
        super().__init__(
            name="bot",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            bot_token=config.BOT_TOKEN,
            workers=config.WORKERS,
            max_concurrent_transmissions=config.MAX_CONCURRENT_TRANSMISSIONS,
        )

app = App()
