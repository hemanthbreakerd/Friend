import logging
import asyncio
from pyrogram import Client, filters, types
from config import Config
from database import db
from utils.states import get_state, clear_state, set_state

logger = logging.getLogger(__name__)

@Client.on_message(filters.user(Config.OWNER_ID) & (filters.text | filters.media) & ~filters.regex(r"^/"))
async def state_router(client, message):
    user_id = message.from_user.id
    state = get_state(user_id)
    if not state: return

    # --- INDEX FLOW ---
    if state["type"] == "index":
        from plugins.index import parse_msg_link
        if state["step"] == "start_link":
            msg_id = parse_msg_link(message.text)
            if not msg_id: return await message.reply("❌ Invalid link. Send again:")
            state["data"]["start_id"] = msg_id
            state["step"] = "end_link"
            await message.reply("🔗 Send the **Last Message Link**:")
        elif state["step"] == "end_link":
            msg_id = parse_msg_link(message.text)
            if not msg_id: return await message.reply("❌ Invalid link. Send again:")
            state["data"]["end_id"] = msg_id
            pages = await db.get_pages()
            buttons = [[types.InlineKeyboardButton(p["name"], callback_data=f"idxpg|{state['data']['start_id']}|{msg_id}|{p['name']}")] for p in pages]
            await message.reply("📂 Select destination page:", reply_markup=types.InlineKeyboardMarkup(buttons))
            clear_state(user_id) # Callback will handle the rest

    # --- CUSTOM FLOW ---
    elif state["type"] == "custom":
        from plugins.ui_enhancements import send_random_sticker
        if state["step"] == "collecting":
            # Only collect messages with images
            is_image = message.photo or (message.document and message.document.mime_type and message.document.mime_type.startswith("image/"))
            if not is_image:
                return

            if "timer" in state: state["timer"].cancel()
            state["data"]["posts"].append(message)
            async def ask_page():
                await asyncio.sleep(3)
                pages = await db.get_pages()
                buttons = [[types.InlineKeyboardButton(p["name"], callback_data=f"custpg|{p['name']}")] for p in pages]
                await client.send_message(user_id, f"➤ Detected {len(state['data']['posts'])} posts. Store in?", reply_markup=types.InlineKeyboardMarkup(buttons))
            state["timer"] = asyncio.create_task(ask_page())
        elif state["step"] == "get_title":
            title = message.text.strip()
            data = state["data"]
            await message.reply("🚀 Saving...")
            count = 0
            for i, post in enumerate(data["posts"]):
                fwd = await post.forward(Config.DB_CHANNEL_ID)
                t = f"{title} - Part {i+1}" if len(data["posts"]) > 1 else title
                from plugins.index import detect_and_normalize_season, detect_episode, extract_title_and_alphabet
                # For custom, we already have title/alphabet, but we need season/episode from original message

                is_advance = await db.get_advance_mode()
                season = None
                episode = None

                if is_advance:
                    orig_text = post.text or post.caption
                    season = detect_and_normalize_season(orig_text)
                    episode = detect_episode(orig_text)

                await db.add_post(data["alphabet"], t, fwd.id, page=data["page"], season=season, episode=episode)
                count += 1
            await message.reply(f"✅ Saved {count} posts.")
            await send_random_sticker(client, user_id)
            clear_state(user_id)

    # --- REPLACE FLOW ---
    elif state["type"] == "replace":
        from plugins.ui_enhancements import send_random_sticker
        if state["step"] == "target":
            state["data"]["target"] = message.text
            state["step"] = "replacement"
            await message.reply("➤ Replace with which word?")
        elif state["step"] == "replacement":
            state["data"]["with"] = message.text
            state["step"] = "posts"
            state["data"]["collected"] = []
            await message.reply("➤ Now send post(s)")
        elif state["step"] == "posts":
            if "timer" in state: state["timer"].cancel()
            state["data"]["collected"].append(message)
            async def do_replace():
                await asyncio.sleep(3)
                data = state["data"]
                await client.send_message(user_id, f"🔄 Processing {len(data['collected'])} posts...")
                count = 0
                for post in data["collected"]:
                    text = post.text or post.caption
                    if text and data["target"] in text:
                        new_text = text.replace(data["target"], data["with"])

                        # Send modified version to DB channel
                        if post.text:
                            new_msg = await client.send_message(Config.DB_CHANNEL_ID, new_text)
                        else:
                            new_msg = await client.copy_message(Config.DB_CHANNEL_ID, post.chat.id, post.id, caption=new_text)

                        # Update index if the original message was already indexed
                        # This assumes the owner is sending messages from the DB channel or
                        # we want to link the NEW message ID to any title that was previously linked to the OLD one.
                        # However, replace is usually for existing posts.
                        # For simplicity, we update any record matching the old text's title (first line)
                        # or just rely on the fact that replace creates a NEW indexed entry if handled correctly.

                        # Actually, we should update the database mapping: old_message_id -> new_message_id
                        # But we don't necessarily have the old message ID from the DB channel here if it was forwarded from elsewhere.
                        # Re-reading spec: "Replace it in ALL posts".
                        # The most robust way is to just index the NEW message.

                        from plugins.index import process_and_index
                        if await process_and_index(new_msg):
                            count += 1
                await client.send_message(user_id, f"✅ Done ({count}).")
                await send_random_sticker(client, user_id)
                clear_state(user_id)
            state["timer"] = asyncio.create_task(do_replace())
