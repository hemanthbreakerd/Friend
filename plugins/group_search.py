import logging
from pyrogram import Client, filters, types
from database import db
from utils.helpers import encode_data
from plugins.index import clean_text
from config import Config

logger = logging.getLogger(__name__)

@Client.on_message(filters.group & ~filters.command(["start", "help", "search"]))
async def group_search_handler(client, message):
    """Searches for indexed posts in allowed groups with Advance Mode logic."""
    if not message.text:
        return

    chat_id = message.chat.id
    user_id = message.from_user.id

    # Check if the chat is allowed
    if not await db.is_chat_allowed(chat_id):
        return

    query = clean_text(message.text)
    if not query:
        return

    try:
        is_advance = await db.get_advance_mode()

        # search_posts now supports one-word match
        results = await db.search_posts(query)

        if not results:
            if message.chat.type == types.enums.ChatType.PRIVATE:
                return await message.reply(f"❌ No results found for: `{query}`")

            if is_advance:
                # Bot stays SILENT in group
                # Notify OWNER DM
                try:
                    owner_msg = await client.send_message(
                        Config.OWNER_ID,
                        f"🔍 **Not Found:** `{message.text}`\n\n"
                        f"👤 **User:** {message.from_user.mention} (`{user_id}`)\n"
                        f"📍 **Group:** `{message.chat.title}` (`{chat_id}`)"
                    )
                    # Save for reply system
                    await db.save_query_notification(owner_msg.id, chat_id, user_id, message.id)
                except Exception as e:
                    logger.error(f"Error notifying owner: {e}")
            return

        mention = message.from_user.mention

        if is_advance:
            # Group by Title and find seasons
            titles = sorted(list(set(post["title"] for post in results)))

            buttons = []
            for title in titles:
                seasons = await db.get_seasons_for_title(title)
                if seasons:
                    # We need the first post matching title and season to get a representative doc_id
                    # to avoid long titles in callback data.
                    for season in seasons:
                        posts = await db.get_posts_by_season(title, season)
                        if posts:
                            doc_id = str(posts[0]["_id"])
                            # callback: gsp|doc_id|user_id
                            buttons.append([types.InlineKeyboardButton(f"{title} - {season}", callback_data=f"gsp|{doc_id}|{user_id}")])

            if not buttons:
                # If no season found -> bot stays SILENT (Advance mode)
                return

            await message.reply(
                f"👋 {mention}, I found these seasons for your query:",
                reply_markup=types.InlineKeyboardMarkup(buttons)
            )
        else:
            # Normal Mode
            buttons = []
            for post in results:
                buttons.append([types.InlineKeyboardButton(post["title"], callback_data=f"get_link|{post['message_id']}")])

            mention = message.from_user.mention
            await message.reply(
                f"👋 {mention}, I found these results for **{query}**:",
                reply_markup=types.InlineKeyboardMarkup(buttons)
            )
    except Exception as e:
        logger.error(f"Group search error in chat {chat_id}: {e}")

@Client.on_callback_query(filters.regex(r"^gsp\|"))
async def get_season_posts_callback(client, query):
    """Shows specific posts for a title and season with user verification."""
    data = query.data.split("|")
    doc_id = data[1]
    user_id = int(data[2])

    if query.from_user.id != user_id:
        return await query.answer("❌ This menu is not for you!", show_alert=True)

    # Retrieve the post to get title and season
    base_post = await db.get_post_by_doc_id(doc_id)
    if not base_post:
        return await query.answer("❌ Post not found.", show_alert=True)

    title = base_post["title"]
    season = base_post["season"]

    posts = await db.get_posts_by_season(title, season)
    if not posts:
        # If no episode found -> bot stays SILENT (represented by query answer or silent skip)
        # But here we should at least tell the user why it failed since they clicked a button.
        return await query.answer("❌ No episodes found for this season.", show_alert=True)

    mention = query.from_user.mention

    if len(posts) == 1:
        # Single post -> Result button
        post = posts[0]
        btn_text = post.get("episode") or f"{title} {season}"
        buttons = [[types.InlineKeyboardButton(btn_text, callback_data=f"get_link|{post['message_id']}")]]

        await query.message.edit_text(
            f"👋 {mention}, here is the result for **{title} {season}**:",
            reply_markup=types.InlineKeyboardMarkup(buttons)
        )
    else:
        # Multiple posts -> Episode buttons
        buttons = []
        for post in posts:
            btn_text = post.get("episode") or f"Part {posts.index(post) + 1}"
            buttons.append([types.InlineKeyboardButton(btn_text, callback_data=f"get_link|{post['message_id']}")])

        await query.message.edit_text(
            f"👋 {mention}, select an episode for **{title} {season}**:",
            reply_markup=types.InlineKeyboardMarkup(buttons)
        )
    await query.answer()

@Client.on_callback_query(filters.regex(r"^get_link\|"))
async def get_link_callback(client, query):
    """Sends the deep-link when a search result button is clicked."""
    try:
        msg_id = query.data.split("|")[1]
        encoded_id = encode_data(msg_id)
        link = f"https://t.me/{client.me.username}?start={encoded_id}"

        await query.answer("Sending link...")
        await query.message.reply(f"🔗 Here is your link: [Click Here]({link})", disable_web_page_preview=True)
    except Exception as e:
        logger.error(f"Error in get_link_callback: {e}")
        await query.answer("❌ Error generating link.", show_alert=True)
