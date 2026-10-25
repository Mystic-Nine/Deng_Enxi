from motor.motor_asyncio import AsyncIOMotorClient
from config import config

client = AsyncIOMotorClient(config.MONGODB_URI)
db = client[config.DATABASE_NAME]
users_col = db["users"]

async def add_user(user_id: int):
    """Adds a user to the database if they don't already exist."""
    user = await users_col.find_one({"user_id": user_id})
    if not user:
        await users_col.insert_one({"user_id": user_id})

async def get_user_count() -> int:
    """Returns the total number of users in the database."""
    return await users_col.count_documents({})

async def get_all_users():
    """Returns a list of all users in the database."""
    users = users_col.find({})
    return [user async for user in users]
