# 🎫 Pro Ticket System Setup

This bot links two Discord servers:
1. **Main Server**: Where users open tickets.
2. **Admin Server**: Where the team manages tickets.

## 🚀 Installation

1. **Install Python**: Make sure you have Python installed.
2. **Install Requirements**:
   ```bash
   pip install -r requirements.txt
   ```

## ⚙️ Configuration

1. **Create a Discord Application**:
   - Go to [Discord Developer Portal](https://discord.com/developers/applications).
   - Create a New Application -> Bot.
   - **Enable `Message Content Intent` and `Server Members Intent`** in the Bot tab.
   - Copy the **Bot Token**.

2. **Invite the Bot**:
   - Invite the bot to **BOTH** the Main Server and the Admin Server.
   - Give it `Administrator` permissions for ease, or at least `Manage Channels`, `Manage Webhooks`, `Manage Threads`, `Send Messages`, `Embed Links`.

3. **Edit `config.json`**:
   - Open `config.json` and fill in the details:
     - `TOKEN`: Your Bot Token.
     - `MAIN_GUILD_ID`: ID of your public server.
     - `ADMIN_GUILD_ID`: ID of your private admin server.
     - `ADMIN_CATEGORY_ID`: The Category ID in the Admin Server where new ticket channels will be created.

## ▶️ Running the Bot

1. Run the bot:
   ```bash
   python bot.py
   ```
2. In the Main Server, go to the channel where you want the "Open Ticket" panel.
3. Type: `!setup_ticket`
4. Use the panel!

## ✨ Features
- **Private Threads**: Users get a private thread in the main server.
- **Webhook Bridge**: Messages are relayed to the Admin server webhooks (looks like the user is talking).
- **Admin Replies**: Replies from the admin server act as "Support Team" replies in an embed.
- **Transcripts**: Simple text transcripts generated on close.
