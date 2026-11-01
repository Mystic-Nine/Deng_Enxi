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

    # FFCODE
    FFCODE_1080 = os.environ.get("FFCODE_1080", 'ffmpeg -i {} -preset superfast -c:v libx264 -crf 23 -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" -c:a aac -b:a 128k -pix_fmt yuv420p -map 0:v? -map 0:a? -progress {} {} -y')
    FFCODE_720 = os.environ.get("FFCODE_720", 'ffmpeg -i {} -preset superfast -c:v libx264 -crf 25 -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2" -c:a aac -b:a 96k -pix_fmt yuv420p -map 0:v? -map 0:a? -progress {} {} -y')
    FFCODE_480 = os.environ.get("FFCODE_480", 'ffmpeg -i {} -preset superfast -c:v libx264 -crf 27 -vf "scale=854:480:force_original_aspect_ratio=decrease,pad=854:480:(ow-iw)/2:(oh-ih)/2" -c:a aac -b:a 64k -pix_fmt yuv420p -map 0:v? -map 0:a? -progress {} {} -y')
    FFCODE_360 = os.environ.get("FFCODE_360", 'ffmpeg -i {} -preset superfast -c:v libx264 -crf 28 -vf "scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2" -c:a aac -b:a 48k -pix_fmt yuv420p -map 0:v? -map 0:a? -progress {} {} -y')

Config = config
