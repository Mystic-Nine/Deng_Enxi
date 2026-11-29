import os

class config:

    # pyro client config
    PORT = os.environ.get("PORT", "8980")

    # Client
    API_ID = 3703684
    API_HASH = "4329a0ecb453c866bfbf8ba2f4522be7"
    BOT_TOKEN = "8688104348:AAG7ww7s9gzx8ifzpDqM1hHolRe6C6pZc7w"
    WORKERS = 30
    MAX_CONCURRENT_TRANSMISSIONS = 10

    # Info
    BOT_VERSION = "x"
    OWNER_ID = 8975947494

    # Sudoers
    SUPPORT_CHAT = -1002357831293
    SUPPORT_CHAT_LINK = "https://t.me/Rare_Bots_Support"
    COMMAND_PREFIXES = ["/" , "!" , "." , "#" , "$" , "%" , "&" , "?"] 
    CMD_STARTERS = "/.!&#%$"

    # ARQ API
    ARQ_API_URL = os.environ.get("ARQ_API_URL", "https://arq.hamker.dev")
    ARQ_API_KEY = os.environ.get("ARQ_API_KEY", "")

    # Database
    MONGODB_URI = "mongodb+srv://lededo7799_db_user:sPOmYeKw5XWnFXVU@cluster0.qvm1prv.mongodb.net/?appName=Cluster0" # Use Local Hosted Or Atlas !!
    DATABASE_NAME = "Shizuka1"

Config = config
