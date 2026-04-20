import logging
import asyncio
import string
from pyrogram import Client, filters, types
from config import Config
from database import db
from utils.states import set_state, get_state, clear_state
from plugins.ui_enhancements import send_random_sticker

logger = logging.getLogger(__name__)

@Client.on_message(filters.command(["custom", "CUSTOM"]) & filters.user(Config.OWNER_ID))
async def custom_cmd(client, message):
    clear_state(message.from_user.id)
    set_state(message.from_user.id, "custom", "collecting", {"posts": []})
    await message.reply("➤ Send multiple posts now")

@Client.on_message(filters.command(["replace", "REPLACE"]) & filters.user(Config.OWNER_ID))
async def replace_cmd(client, message):
    clear_state(message.from_user.id)
    set_state(message.from_user.id, "replace", "target")
    await message.reply("➤ Send text to replace")

# --- CALLBACKS ---

@Client.on_callback_query(filters.regex(r"^custpg\|"))
async def custom_page_cb(client, query):
    state = get_state(query.from_user.id)
    if not state or state["type"] != "custom": return
    state["data"]["page"] = query.data.split("|", 1)[1]
    buttons = [[types.InlineKeyboardButton(char, callback_data=f"custal|{char.lower()}") for char in list(string.ascii_uppercase)[i:i+4]] for i in range(0, 26, 4)]
    await query.message.edit_text("➤ Select Alphabet (A-Z)", reply_markup=types.InlineKeyboardMarkup(buttons))

@Client.on_callback_query(filters.regex(r"^custal\|"))
async def custom_alphabet_cb(client, query):
    state = get_state(query.from_user.id)
    if not state or state["type"] != "custom": return
    state["data"]["alphabet"] = query.data.split("|")[1]
    state["step"] = "get_title"
    await query.message.edit_text("➤ Send Title for these posts")
