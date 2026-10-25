import os
import time

class config:

    # pyro client config
    PORT = os.environ.get("PORT", "8980")

    # database config

    # other configs
    BOT_UPTIME  = time.time()

    PROGRESS_BAR = """\n
<b>📁 Size</b> : {1} | {2}
<b>⏳️ Done</b> : {0}%
<b>🚀 Speed</b> : {3}/s
<b>⏰️ ETA</b> : {4} """

    #Client
    API_ID = 3703684
    API_HASH = "4329a0ecb453c866bfbf8ba2f4522be7"
    BOT_TOKEN = "8688104348:AAG7ww7s9gzx8ifzpDqM1hHolRe6C6pZc7w"
    WORKERS = 30
    MAX_MESSAGE_CACHE_SIZE = 100
    MAX_CONCURRENT_TRANSMISSIONS = 10
    
     
    #Git
    GIT_USERNAME = ""
    GIT_URL_WITH_TOKEN = "" 


    #Info
    BOT_VERSION = "x"
    OWNER_ID = 8975947494
    OWNER_USERNAME = "Sourov_Nobita"

    # Sudoers
    Marquis = [6163647625]
    SUPPORT_CHAT = -1002357831293
    SUPPORT_CHAT_USERNAME = "Rare_Bots_Support"
    SUPPORT_CHAT_LINK = "https://t.me/Rare_Bots_Support"
    DOWNLOAD_LOCATION = "./downloads"
    COMMAND_PREFIXES = ["/" , "!" , "." , "#" , "$" , "%" , "&" , "?"] 
    CMD_STARTERS = "/.!&#%$"

    # Photos shown on the /link deep-link page (random.choice picks one each
    # time). Add as many as you want.
    
    
    #Database
    MONGODB_URI = "mongodb+srv://lededo7799_db_user:sPOmYeKw5XWnFXVU@cluster0.qvm1prv.mongodb.net/?appName=Cluster0" # Use Local Hosted Or Atlas !!
    DATABASE_NAME = "Shizuka1"

    #FFCODE
    FFCODE_1080 = os.environ.get("FFCODE_1080", 'ffmpeg -i {} -preset superfast -c:v libx264 -crf 24 -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" -c:a aac -b:a 128k -map 0:v:0? -map 0:a:0? -progress {} {} -y')
    FFCODE_720 = os.environ.get("FFCODE_720", 'ffmpeg -i {} -preset superfast -c:v libx264 -crf 26 -vf "scale=1280:720" -c:a aac -b:a 96k -map 0:a? -map 0:v? -progress {} {} -y')
    FFCODE_480 = os.environ.get("FFCODE_480", 'ffmpeg -i {} -preset superfast -c:v libx264 -crf 28 -vf "scale=854:480" -c:a aac -b:a 64k -map 0:v? -map 0:a? -progress {} {} -y')
    FFCODE_360 = os.environ.get("FFCODE_360", 'ffmpeg -i {} -preset superfast -c:v libx264 -crf 28 -vf "scale=640:360" -c:a aac -b:a 48k -map 0:v? -map 0:a? -progress {} {} -y')

    #API

    #Donate (used by /donate in donate.py) - fill in your own wallet addresses
    DONATE_BTC_ADDRESS = ""
    DONATE_USDT_TRC20_ADDRESS = ""
    DONATE_ETH_ADDRESS = ""
    DONATE_BNB_BEP20_ADDRESS = ""
    DONATE_OTHER_METHODS = "Contact the owner directly for other payment methods (PayPal, bKash, Nagad, etc)."
    ARQ_API_KEY = "RLWCED-WZASYO-AWOLTB-ITBWTP-ARQ"
    ARQ_API_URL = "arq.hamker.dev"

Config = config
