import logging
import asyncio
import string
import re
import emoji
from pyrogram import Client, filters, errors, types
from config import Config
from database import db
from utils.helpers import encode_data
from utils.states import set_state, get_state, clear_state
from plugins.ui_enhancements import send_random_sticker

logger = logging.getLogger(__name__)

# --- HELPERS ---

def clean_text(text):
    if not text: return ""
    text = emoji.replace_emoji(text, replace='')
    return " ".join(text.split())

def detect_and_normalize_season(text):
    if not text: return None
    text = clean_text(text)
    # Supporting Season: 01, Season: [01], S01, S: [01], Season : s03
    # Look for Season/S followed by optional colon/spaces, optional s, then digits in optional brackets
    patterns = [r"(?i)(?:Season|S)[:\s]*s?\[?(\d+)\]?"]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match: return f"Season: {int(match.group(1)):02d}"
    return None

def detect_episode(text):
    if not text: return None
    text = clean_text(text)
    # Supporting Episode: 01, Episode: 01-12, Episode: [01-12], E 11, E: [11]
    # Handling spaces and colons robustly
    patterns = [
        r"(?i)(Episodes?[:\s]*\[?[\d\s-]+\]?)",
        r"(?i)\b(E[:\s]*s?\[?\d+\]?)"
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match: return match.group(1).strip()
    return None

async def extract_title_and_alphabet(msg):
    text = msg.text or msg.caption
    if not text: return None
    lines = text.split('\n')
    if not lines or not lines[0].strip(): return None
    cleaned_line = clean_text(lines[0].strip())
    if not cleaned_line: return None
    words = cleaned_line.split()
    if not words: return None
    first_char = words[0][0].lower()
    alphabet = first_char if first_char.isalpha() else ("0-9" if first_char.isdigit() else "#")
    return alphabet, cleaned_line

async def process_and_index(msg, page="Main"):
    """Extracts first line and indexes the message if valid, with Advance Mode awareness."""
    is_image = msg.photo or (msg.document and msg.document.mime_type and msg.document.mime_type.startswith("image/"))
    if not is_image: return None

    # First line (title) emoji cleaning is handled within extract_title_and_alphabet -> clean_text
    result = await extract_title_and_alphabet(msg)
    if result:
        alphabet, first_line = result

        is_advance = await db.get_advance_mode()

        season = None
        episode = None

        if is_advance:
            text = msg.text or msg.caption
            season = detect_and_normalize_season(text)
            episode = detect_episode(text)

        await db.add_post(alphabet, first_line, msg.id, page=page, season=season, episode=episode)
        return alphabet, first_line
    return None

def parse_msg_link(link):
    match = re.search(r"/(\d+)$", link)
    return int(match.group(1)) if match else None

# --- COMMAND HANDLERS ---

@Client.on_message(filters.command(["index", "INDEX"]) & filters.user(Config.OWNER_ID))
async def index_cmd(client, message):
    clear_state(message.from_user.id)
    set_state(message.from_user.id, "index", "start_link")
    await message.reply("🔗 Send the **First Message Link**:")

@Client.on_message(filters.command(["add_page", "ADD_PAGE"]) & filters.user(Config.OWNER_ID))
async def add_page_cmd(client, message):
    if len(message.command) < 2: return await message.reply("Usage: `/add_page <name>`")
    name = message.text.split(None, 1)[1]
    await db.add_page(name)
    await message.reply(f"✅ Page **{name}** created.")
    await send_random_sticker(client, message.chat.id)

@Client.on_message(filters.command(["del_page", "DEL_PAGE"]) & filters.user(Config.OWNER_ID))
async def del_page_cmd(client, message):
    pages = await db.get_pages()
    buttons = [[types.InlineKeyboardButton(p["name"], callback_data=f"delpg|{p['name']}")] for p in pages]
    await message.reply("🗑 Select a page to delete:", reply_markup=types.InlineKeyboardMarkup(buttons))

@Client.on_message(filters.command(["reset", "RESET"]) & filters.user(Config.OWNER_ID))
async def reset_cmd(client, message):
    await db.clear_all_posts()
    await message.reply("✅ All indexed posts cleared.")
    await send_random_sticker(client, message.chat.id)

# --- CALLBACK HANDLERS ---

@Client.on_callback_query(filters.regex(r"^idxpg\|"))
async def idx_callback(client, query):
    data = query.data.split("|", 3)
    start_id, end_id, page = int(data[1]), int(data[2]), data[3]
    if start_id > end_id: start_id, end_id = end_id, start_id
    await query.message.edit_text(f"🚀 Indexing `{start_id}` - `{end_id}` into **{page}**...")
    count = 0
    for msg_id in range(start_id, end_id + 1):
        try:
            msg = await client.get_messages(Config.DB_CHANNEL_ID, msg_id)
            if msg and not msg.empty and await process_and_index(msg, page=page): count += 1
            await asyncio.sleep(0.05)
        except errors.FloodWait as e: await asyncio.sleep(e.value)
        except Exception: continue
    await query.message.edit_text(f"✅ Indexed {count} posts into **{page}**.")
    clear_state(query.from_user.id)

@Client.on_message(filters.command(["nopost", "NOPOST"]) & filters.user(Config.OWNER_ID))
async def nopost_cmd(client, message):
    if len(message.command) < 2: return await message.reply("Usage: `/nopost <text>`")
    text = message.text.split(None, 1)[1]
    await db.set_nopost_msg(text)
    await message.reply(f"✅ No Post message updated.")

@Client.on_message(filters.command(["search", "SEARCH"]))
async def search_cmd(client, message):
    from plugins.group_search import group_search_handler
    if len(message.command) > 1:
        message.text = message.text.split(None, 1)[1]
        await group_search_handler(client, message)
    else:
        if message.chat.type == types.enums.ChatType.PRIVATE:
            await message.reply("Usage: `/search <query>`")

@Client.on_message(filters.chat(Config.DB_CHANNEL_ID) & (filters.photo | filters.document))
async def auto_index(client, message):
    try:
        await process_and_index(message)
    except Exception: pass
