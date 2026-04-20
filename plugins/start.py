import logging
import asyncio
from pyrogram import Client, filters, types
from config import Config
from database import db
from utils.helpers import decode_data

logger = logging.getLogger(__name__)

async def auto_delete(client, chat_id, message_id, delay=180):
    """Deletes a message after a specified delay."""
    await asyncio.sleep(delay)
    try:
        await client.delete_messages(chat_id, message_id)
    except Exception as e:
        logger.error(f"Auto-delete error for chat {chat_id} msg {message_id}: {e}")

@Client.on_message(filters.command(["start", "START"]))
async def start_handler(client, message):
    if len(message.command) > 1:
        # Handling Deep Link
        try:
            msg_id = int(decode_data(message.command[1]))
            logger.info(f"User {message.from_user.id} requested message_id {msg_id} via deep link")
            sent_msg = await client.copy_message(
                chat_id=message.chat.id,
                from_chat_id=Config.DB_CHANNEL_ID,
                message_id=msg_id
            )

            # Auto delete notification
            info_msg = await sent_msg.reply(
                f"🕒 This message will be automatically deleted in 180 seconds."
            )

            # Schedule auto delete for both the content and the info message
            asyncio.create_task(auto_delete(client, message.chat.id, sent_msg.id))
            asyncio.create_task(auto_delete(client, message.chat.id, info_msg.id))

        except Exception as e:
            logger.error(f"Error in deep link for user {message.from_user.id}: {e}")
            await message.reply(f"Error fetching post: {e}")
        return

    # Regular Start - Show Pages
    pages = await db.get_pages()
    buttons = []

    for i in range(0, len(pages), 2):
        row = [
            types.InlineKeyboardButton(page["name"], callback_data=f"selpg|{page['name']}")
            for page in pages[i:i+2]
        ]
        buttons.append(row)

    await message.reply(
        "🌟 **Welcome to Alphabetical Index!**\n\nPlease select a page to browse:",
        reply_markup=types.InlineKeyboardMarkup(buttons)
    )
