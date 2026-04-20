import re
from motor.motor_asyncio import AsyncIOMotorClient
from config import Config

class Database:
    def __init__(self, uri, database_name):
        self._client = AsyncIOMotorClient(uri)
        self.db = self._client[database_name]
        self.collection = self.db["indexed_posts"]
        self.settings = self.db["bot_settings"]
        self.pages = self.db["pages"]
        self.allowed_chats = self.db["allowed_chats"]
        self.notifications = self.db["notifications"]

    async def add_chat(self, chat_id):
        """Adds a group ID to the allowed list."""
        await self.allowed_chats.update_one(
            {"chat_id": chat_id},
            {"$set": {"chat_id": chat_id}},
            upsert=True
        )

    async def del_chat(self, chat_id):
        """Removes a group ID from the allowed list."""
        await self.allowed_chats.delete_one({"chat_id": chat_id})

    async def get_all_chats(self):
        """Retrieves all allowed group IDs."""
        cursor = self.allowed_chats.find()
        chats = await cursor.to_list(length=None)
        return [chat["chat_id"] for chat in chats]

    async def is_chat_allowed(self, chat_id):
        """Checks if a group ID is in the allowed list."""
        doc = await self.allowed_chats.find_one({"chat_id": chat_id})
        return doc is not None

    async def set_advance_mode(self, enabled: bool):
        """Enables or disables Advance mode."""
        await self.settings.update_one(
            {"setting": "advance_mode"},
            {"$set": {"enabled": enabled}},
            upsert=True
        )

    async def get_advance_mode(self):
        """Retrieves the Advance mode state."""
        doc = await self.settings.find_one({"setting": "advance_mode"})
        return doc["enabled"] if doc else False

    async def set_nopost_msg(self, text):
        """Sets the 'no post found' message."""
        await self.settings.update_one(
            {"setting": "nopost_msg"},
            {"$set": {"text": text}},
            upsert=True
        )

    async def get_nopost_msg(self):
        """Retrieves the 'no post found' message."""
        doc = await self.settings.find_one({"setting": "nopost_msg"})
        return doc["text"] if doc else "No posts found for {char}"

    async def add_page(self, name):
        """Adds a new page."""
        await self.pages.update_one(
            {"name": name},
            {"$set": {"name": name}},
            upsert=True
        )

    async def get_pages(self):
        """Retrieves all pages."""
        cursor = self.pages.find().sort("name", 1)
        pages = await cursor.to_list(length=None)
        if not pages:
            # Default page if none exist
            await self.add_page("Main")
            return [{"name": "Main"}]
        return pages

    async def add_post(self, alphabet, title, message_id, page="Main", season=None, episode=None):
        """Adds or replaces a post, ensuring title uniqueness within a page."""
        escaped_title = re.escape(title)

        # In Advance mode, we might want multiple posts for the same title but different seasons.
        # However, the spec says "If found -> Bot collects ALL available seasons".
        # This implies we can have multiple entries for the same title if they have different seasons.

        query = {
            "page": page,
            "title": {"$regex": f"^{escaped_title}$", "$options": "i"},
            "message_id": message_id
        }

        post = {
            "alphabet": alphabet.lower(),
            "title": title,
            "message_id": message_id,
            "page": page,
            "season": season,
            "episode": episode
        }
        # Update by message_id and page to handle message updates too
        await self.collection.update_one(
            {"message_id": message_id, "page": page},
            {"$set": post},
            upsert=True
        )

    async def get_posts_paginated(self, alphabet, skip, limit, page="Main"):
        cursor = self.collection.find({
            "alphabet": alphabet.lower(),
            "page": page
        }).sort("title", 1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def get_posts_by_alphabet(self, alphabet, page="Main"):
        cursor = self.collection.find({
            "alphabet": alphabet.lower(),
            "page": page
        }).sort("title", 1)
        return await cursor.to_list(length=None)

    async def get_post_by_id(self, message_id):
        return await self.collection.find_one({"message_id": message_id})

    async def count_posts_by_alphabet(self, alphabet, page="Main"):
        return await self.collection.count_documents({
            "alphabet": alphabet.lower(),
            "page": page
        })

    async def search_posts(self, query, limit=20):
        """Searches for posts by title across all pages, supporting one-word match."""
        # Split query into words and create a regex that matches any word
        words = query.split()
        if not words:
            return []

        # Regex to match any of the words: (word1|word2|word3)
        regex_pattern = "|".join([re.escape(w) for w in words])

        cursor = self.collection.find({"title": {"$regex": regex_pattern, "$options": "i"}}).limit(limit)
        return await cursor.to_list(length=limit)

    async def save_query_notification(self, owner_msg_id, chat_id, user_id, original_msg_id):
        """Stores mapping for owner replies."""
        await self.notifications.update_one(
            {"owner_msg_id": owner_msg_id},
            {"$set": {
                "owner_msg_id": owner_msg_id,
                "chat_id": chat_id,
                "user_id": user_id,
                "original_msg_id": original_msg_id
            }},
            upsert=True
        )

    async def get_query_notification(self, owner_msg_id):
        """Retrieves mapping for owner replies."""
        return await self.notifications.find_one({"owner_msg_id": owner_msg_id})

    async def get_post_by_doc_id(self, doc_id):
        """Retrieves a post by its MongoDB document ID."""
        from bson.objectid import ObjectId
        return await self.collection.find_one({"_id": ObjectId(doc_id)})

    async def get_seasons_for_title(self, title, page="Main"):
        """Retrieves all unique seasons for a given title."""
        escaped_title = re.escape(title)
        cursor = self.collection.find({
            "title": {"$regex": f"^{escaped_title}$", "$options": "i"}
        })
        posts = await cursor.to_list(length=None)
        # Use a set for unique seasons, filter out None
        seasons = sorted(list(set(p["season"] for p in posts if p.get("season"))))
        return seasons

    async def get_posts_by_season(self, title, season, page="Main"):
        """Retrieves posts for a specific title and season."""
        escaped_title = re.escape(title)
        cursor = self.collection.find({
            "title": {"$regex": f"^{escaped_title}$", "$options": "i"},
            "season": season
        })
        return await cursor.to_list(length=None)

    async def delete_page(self, name):
        """Deletes a page and all its posts."""
        await self.pages.delete_one({"name": name})
        await self.collection.delete_many({"page": name})

    async def clear_all_posts(self):
        """Deletes all documents from the collection."""
        await self.collection.delete_many({})

    async def migrate_to_pages(self):
        """Migrates existing posts to include a default page."""
        await self.collection.update_many(
            {"page": {"$exists": False}},
            {"$set": {"page": "Main"}}
        )
        # Ensure "Main" page exists
        await self.add_page("Main")

db = Database(Config.MONGO_URI, Config.DATABASE_NAME)
