import logging
import asyncio
from aiohttp import web
from pyrogram import Client
from config import Config

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logging.getLogger("pyrogram").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

async def health_check(request):
    return web.Response(text="Bot is running!")

async def start_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", Config.PORT)
    await site.start()
    logger.info(f"Health check server started on port {Config.PORT}")

class Bot(Client):
    def __init__(self):
        super().__init__(
            name="index_bot",
            api_id=Config.API_ID,
            api_hash=Config.API_HASH,
            bot_token=Config.BOT_TOKEN,
            plugins=dict(root="plugins")
        )

    async def start(self):
        Config.validate()
        await super().start()
        from database import db
        await db.migrate_to_pages()
        me = await self.get_me()
        self.username = me.username
        logger.info(f"Bot started as @{me.username}")
        # Start the health check server for Render
        await start_server()

    async def stop(self, *args):
        await super().stop()
        logger.info("Bot stopped.")

if __name__ == "__main__":
    Bot().run()
