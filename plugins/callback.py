import logging
import string
from pyrogram import Client, types, filters
from database import db
from utils.helpers import encode_data

logger = logging.getLogger(__name__)

@Client.on_callback_query(filters.regex(r"^selpg\|"))
async def select_page_handler(client, query):
    """Shows A-Z buttons for the selected page."""
    # Using maxsplit to handle page names with |
    page_name = query.data.split("|", 1)[1]

    buttons = []
    # Add # and 0-9 buttons first
    buttons.append([
        types.InlineKeyboardButton("#", callback_data=f"pbr|{page_name}|#|0"),
        types.InlineKeyboardButton("0-9", callback_data=f"pbr|{page_name}|0-9|0")
    ])

    alphabet_list = list(string.ascii_uppercase)
    for i in range(0, len(alphabet_list), 4):
        row = [
            types.InlineKeyboardButton(char, callback_data=f"pbr|{page_name}|{char.lower()}|0")
            for char in alphabet_list[i:i+4]
        ]
        buttons.append(row)

    buttons.append([types.InlineKeyboardButton("⬅️ Back to Pages", callback_data="main_menu")])

    await query.message.edit_text(
        f"📖 **Browsing Page: {page_name}**\n\nPlease select an alphabet to browse posts:",
        reply_markup=types.InlineKeyboardMarkup(buttons)
    )

@Client.on_callback_query(filters.regex(r"^pbr\|"))
async def browse_alphabet_handler(client, query):
    """Handles browsing posts within a page and alphabet."""
    # Using rsplit to safely extract alphabet and page_num, leaving page name
    data = query.data.rsplit("|", 2)
    # data[0] is 'pbr|<page>'
    page_name = data[0].split("|", 1)[1]
    char = data[1].lower()
    page_num = int(data[2])

    logger.info(f"User {query.from_user.id} browsing page {page_name} alphabet {char} page {page_num}")

    items_per_page = 10
    total_items = await db.count_posts_by_alphabet(char, page=page_name)

    if total_items == 0:
        nopost_msg = await db.get_nopost_msg()
        await query.answer(nopost_msg.format(char=char.upper()), show_alert=True)
        return

    total_pages = (total_items + items_per_page - 1) // items_per_page

    # Boundary check
    if page_num < 0: page_num = 0
    if page_num >= total_pages: page_num = total_pages - 1

    skip = page_num * items_per_page
    current_page_posts = await db.get_posts_paginated(char, skip, items_per_page, page=page_name)

    buttons = []
    for idx, post in enumerate(current_page_posts, start=skip + 1):
        encoded_id = encode_data(str(post["message_id"]))
        url = f"https://t.me/{client.me.username}?start={encoded_id}"
        button_text = f"{idx}. {post['title']}"
        buttons.append([types.InlineKeyboardButton(button_text, url=url)])

    # Navigation buttons
    nav_buttons = []
    if page_num > 0:
        nav_buttons.append(types.InlineKeyboardButton("⬅️ Prev", callback_data=f"pbr|{page_name}|{char}|{page_num-1}"))
    if page_num < total_pages - 1:
        nav_buttons.append(types.InlineKeyboardButton("Next ➡️", callback_data=f"pbr|{page_name}|{char}|{page_num+1}"))

    if nav_buttons:
        buttons.append(nav_buttons)

    buttons.append([
        types.InlineKeyboardButton("⬅️ Back to Categories", callback_data=f"selpg|{page_name}"),
        types.InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")
    ])

    try:
        await query.message.edit_text(
            f"📚 **Browsing: {page_name} → {char.upper()}** (Page {page_num+1}/{total_pages})\n\nSelect a post to view:",
            reply_markup=types.InlineKeyboardMarkup(buttons)
        )
    except Exception as e:
        logger.error(f"Callback edit error: {e}")

@Client.on_callback_query(filters.regex(r"^main_menu$"))
async def main_menu_handler(client, query):
    """Returns to page selection."""
    pages = await db.get_pages()
    buttons = []

    for i in range(0, len(pages), 2):
        row = [
            types.InlineKeyboardButton(page["name"], callback_data=f"selpg|{page['name']}")
            for page in pages[i:i+2]
        ]
        buttons.append(row)

    await query.message.edit_text(
        "🌟 **Welcome to Alphabetical Index!**\n\nPlease select a page to browse:",
        reply_markup=types.InlineKeyboardMarkup(buttons)
    )

@Client.on_callback_query(filters.regex(r"^page_"))
async def legacy_callback_handler(client, query):
    """Handles old callback format for backward compatibility, mapping to 'Main' page."""
    data = query.data.split("_")
    char = data[1].lower()
    page_num = int(data[2])

    # Redirect to new handler with page="Main"
    query.data = f"pbr|Main|{char}|{page_num}"
    await browse_alphabet_handler(client, query)
