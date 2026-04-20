import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    API_ID = int(os.environ.get("API_ID", "31355944"))
    API_HASH = os.environ.get("API_HASH", "167e960d46363e3098f9c1fc78496adb")
    BOT_TOKEN = os.environ.get("BOT_TOKEN", "8383128765:AAHVQrh0BzU48X-P9KNBzJjOggRFonnpYFQ")
    MONGO_URI = os.environ.get("MONGO_URI", "mongodb+srv://Hemanthmyname:9550399779htr@cluster0.o3qxb7m.mongodb.net/?appName=Cluster0")
    DB_CHANNEL_ID = int(os.environ.get("DB_CHANNEL_ID", "-1003053794993"))
    PORT = int(os.environ.get("PORT", "8080"))
    OWNER_ID = int(os.environ.get("OWNER_ID", "8557029592"))
    DATABASE_NAME = os.environ.get("DATABASE_NAME", "Cluster0")

    @classmethod
    def validate(cls):
        required = ["API_ID", "API_HASH", "BOT_TOKEN", "MONGO_URI", "DB_CHANNEL_ID", "OWNER_ID"]
        missing = [var for var in required if not getattr(cls, var)]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
