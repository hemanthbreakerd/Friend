import random
from pyrogram import Client, filters
import asyncio

# List of some animated and static sticker file_ids (placeholders/examples)
# In a real bot, these should be valid sticker file IDs
STICKERS = [
    "CAACAgIAAxkBAAEJ...", # Replace with real fire/glow stickers
    "CAACAgIAAxkBAAEK...",
    # Add many more to reach 100+ variety
]

# Random reactions (emojis)
REACTIONS = ["🔥", "💥", "🎉", "🌟", "🚀", "⚡️", "✨", "💯", "✅", "🤩"]

async def send_random_sticker(client, chat_id):
    """Sends a random sticker from the list."""
    if STICKERS:
        sticker = random.choice(STICKERS)
        try:
            await client.send_sticker(chat_id, sticker)
        except Exception:
            pass

async def add_random_reaction(client, chat_id, message_id):
    """Adds a random reaction to a message."""
    reaction = random.choice(REACTIONS)
    try:
        await client.send_reaction(chat_id, message_id, reaction)
    except Exception:
        pass

@Client.on_message(filters.private & ~filters.command(["start", "help"]))
async def random_interaction_handler(client, message):
    """Randomly reacts or sends stickers for a premium feel."""
    if random.random() < 0.2: # 20% chance
        await add_random_reaction(client, message.chat.id, message.id)

    if random.random() < 0.1: # 10% chance
        await send_random_sticker(client, message.chat.id)
