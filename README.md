# 🚀 Advanced Alphabetical Index Bot (Final Version)

A high-performance, feature-rich Telegram Index Bot built with **Pyrogram**, **Motor (MongoDB)**, and **Aiohttp**. Optimized for scale, security, and a premium user experience.

---

## 🔥 Key Enhancements

- 🛡 **State-of-the-Art Management:** Centralized state machine to prevent command conflicts and ensure smooth multi-step workflows.
- 📂 **Flexible Indexing:** Supports automatic range indexing, manual bulk custom indexing, and real-time auto-indexing from a source channel.
- 🔍 **Advance Mode:** Interactive season and episode discovery with normalized formats and high-precision search.
- 🔄 **Bulk Content Tools:** Powerful text replacement across multiple posts with automated database synchronization.
- 💎 **Premium UI:** Animated stickers, random emoji reactions, and polished button navigation.
- 🔒 **Enterprise-Grade Security:** No hardcoded secrets, mandatory environment validation, and owner-only access controls.

---

## 🛠 Command Reference

### 👑 Owner Dashboard
| Command | Mode | Description |
|---------|------|-------------|
| `/custom` | Bulk | Manual indexing: Collect posts -> Page -> Alphabet -> Title. |
| `/replace` | Edit | Find and replace text in multiple posts instantly. |
| `/mode` | Logic | Toggle **Advance Mode** for seasonal search grouping. |
| `/index` | Range | Bulk index posts from source channel by link range. |
| `/add_page` | Config | Create a new categorization page (e.g., Anime, Movies). |
| `/del_page` | Config | Delete an index page and all its associated posts. |
| `/reset` | System | Wipe all indexed metadata from the database. |
| `/nopost` | UI | Set a custom message for empty alphabetical categories. |

### 🛡 Chat Authorization
| Command | Description |
|---------|-------------|
| `/ADD_CHAT <id>` | Grant a group access to the search system. |
| `/DEL_CHAT <id>` | Revoke group access. |
| `/LISTCHATS` | Display all authorized group IDs. |

### 👤 Global Commands
| Command | Usage |
|---------|-------|
| `/start` | Open the interactive A-Z browsing menu. |
| `/search <q>` | Global search across all indexed titles. |
| `Any Text` | (In Groups) Triggers authorized auto-search. |

---

## 📦 Setup & Deployment

### 1️⃣ Environment Configuration
| Key | Description |
|-----|-------------|
| `API_ID` / `API_HASH` | Your Telegram API credentials. |
| `BOT_TOKEN` | Token from @BotFather. |
| `MONGO_URI` | Your MongoDB connection string. |
| `OWNER_ID` | Your numeric Telegram ID. |
| `DB_CHANNEL_ID` | The numeric ID of your content source channel. |

### 2️⃣ Run with Docker
```bash
docker build -t index-bot .
docker run -d --env-file .env index-bot
```

### 3️⃣ Manual Installation
1. Clone the repository.
2. Install dependencies: `pip install -r requirements.txt`.
3. Configure `.env` and run `python bot.py`.

---

## 📄 License
This project is licensed under the MIT License. Built for performance and reliability.
