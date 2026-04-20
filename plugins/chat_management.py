import logging
from pyrogram import Client, filters, types
from config import Config
from database import db
from plugins.ui_enhancements import send_random_sticker

logger = logging.getLogger(__name__)

@Client.on_message(filters.command(["ADD_CHAT", "add_chat"]) & filters.user(Config.OWNER_ID))
async def add_chat_handler(client, message):
    if len(message.command) < 2:
        return await message.reply("Usage: `/ADD_CHAT <group_id>`")

    try:
        chat_id = int(message.command[1])
        await db.add_chat(chat_id)
        await message.reply(f"✅ Chat `{chat_id}` has been added to the allowed groups list.")
        await send_random_sticker(client, message.chat.id)
    except ValueError:
        await message.reply("❌ Invalid Chat ID. Please provide a numeric group ID.")
    except Exception as e:
        logger.error(f"Error in ADD_CHAT: {e}")
        await message.reply(f"❌ Error: {e}")

@Client.on_message(filters.command(["DEL_CHAT", "del_chat"]) & filters.user(Config.OWNER_ID))
async def del_chat_handler(client, message):
    if len(message.command) < 2:
        return await message.reply("Usage: `/DEL_CHAT <group_id>`")

    try:
        chat_id = int(message.command[1])
        await db.del_chat(chat_id)
        await message.reply(f"✅ Chat `{chat_id}` has been removed from the allowed groups list.")
        await send_random_sticker(client, message.chat.id)
    except ValueError:
        await message.reply("❌ Invalid Chat ID. Please provide a numeric group ID.")
    except Exception as e:
        logger.error(f"Error in DEL_CHAT: {e}")
        await message.reply(f"❌ Error: {e}")

@Client.on_message(filters.command(["LISTCHATS", "listchats"]) & filters.user(Config.OWNER_ID))
async def list_chats_handler(client, message):
    try:
        chats = await db.get_all_chats()
        if not chats:
            return await message.reply("📂 No allowed chats found in the database.")

        chat_list = "\n".join([f"• `{chat_id}`" for chat_id in chats])
        await message.reply(f"📂 **Allowed Group IDs:**\n\n{chat_list}")
    except Exception as e:
        logger.error(f"Error in LISTCHATS: {e}")
        await message.reply(f"❌ Error: {e}")

@Client.on_message(filters.command(["mode", "MODE"]) & filters.user(Config.OWNER_ID))
async def mode_handler(client, message):
    is_advance = await db.get_advance_mode()
    status = "ENABLED" if is_advance else "DISABLED"
    button_text = f"Advance: {status}"

    await message.reply(
        "🛠 **Bot Mode Settings**\nClick the button below to toggle Advance Mode.",
        reply_markup=types.InlineKeyboardMarkup([[
            types.InlineKeyboardButton(button_text, callback_data="toggle_advance")
        ]])
    )

@Client.on_callback_query(filters.regex(r"^toggle_advance$"))
async def toggle_advance_callback(client, query):
    if query.from_user.id != Config.OWNER_ID:
        return await query.answer("❌ Only the owner can change modes.", show_alert=True)

    current_mode = await db.get_advance_mode()
    new_mode = not current_mode
    await db.set_advance_mode(new_mode)

    status = "ENABLED" if new_mode else "DISABLED"
    button_text = f"Advance: {status}"

    await query.message.edit_reply_markup(
        reply_markup=types.InlineKeyboardMarkup([[
            types.InlineKeyboardButton(button_text, callback_data="toggle_advance")
        ]])
    )
    await query.answer(f"✅ Advance mode {status}")

@Client.on_message(filters.private & filters.reply & filters.user(Config.OWNER_ID))
async def owner_reply_handler(client, message):
    """Handles owner replies to 'Not Found' notifications."""
    notification = await db.get_query_notification(message.reply_to_message_id)
    if not notification:
        return

    chat_id = notification["chat_id"]
    user_id = notification["user_id"]
    original_msg_id = notification["original_msg_id"]

    try:
        # Get user info for mention
        user = await client.get_users(user_id)
        mention = user.mention

        text = f"👋 {mention},\n\n{message.text}"

        try:
            # Try to reply to original message
            await client.send_message(
                chat_id=chat_id,
                text=text,
                reply_to_message_id=original_msg_id
            )
        except Exception:
            # Fallback to just mention if original message is unavailable
            await client.send_message(
                chat_id=chat_id,
                text=text
            )

        await message.reply("✅ Your reply has been sent to the group.")
    except Exception as e:
        logger.error(f"Error in owner_reply_handler: {e}")
        await message.reply(f"❌ Error sending reply: {e}")
