import discord
from discord.ext import commands
import os
import io
import asyncio
from datetime import datetime
import json
import aiohttp

# Configuration
CONFIG_FILE = "config.json"
DATA_FILE = "data.json"

def load_config():
    # Priority: Environment Variables -> config.json -> Defaults
    config = {
        "TOKEN": os.getenv("TOKEN"),
        "MAIN_GUILD_ID": os.getenv("MAIN_GUILD_ID"),
        "ADMIN_GUILD_ID": os.getenv("ADMIN_GUILD_ID"),
        "ADMIN_CATEGORY_ID": os.getenv("ADMIN_CATEGORY_ID")
    }
    
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding='utf-8') as f:
            file_config = json.load(f)
            # Merge: File config overrides Env if present, or vice-versa? 
            # Usually Env overrides File. Let's start with File and update with Env if Env is not None.
            for key, value in file_config.items():
                 if not config.get(key): # Only fill if not in Env
                     config[key] = value
                     
    return config

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding='utf-8') as f:
            return json.load(f)
    return {"active_tickets": {}, "reverse_tickets": {}}

def save_data(data):
    with open(DATA_FILE, "w", encoding='utf-8') as f:
        json.dump(data, f, indent=4)

config = load_config()

class TicketBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.config = config
        self.data = load_data()

    async def setup_hook(self):
        await self.add_cog(TicketSystem(self))
        # Syncing globally for simplicity, but in production, sync to guild is faster
        # self.tree.copy_global_to(guild=discord.Object(id=...))
        # await self.tree.sync(guild=discord.Object(id=...))
        await self.tree.sync()

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")
        print("------")

# --- UI Components (Top Level) ---

class TicketButtonView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="فتح تذكرة | Open Ticket", style=discord.ButtonStyle.primary, custom_id="open_ticket_btn", emoji="🎫")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TicketModal())

class TicketModal(discord.ui.Modal, title="فتح تذكرة جديدة | New Ticket"):
    def __init__(self):
        super().__init__()

    subject = discord.ui.TextInput(
        label="عنوان المشكلة | Subject",
        placeholder="اكتب عنوان مختصر للمشكلة...",
        min_length=3,
        max_length=100
    )
    description = discord.ui.TextInput(
        label="الوصف | Description",
        style=discord.TextStyle.long,
        placeholder="اشرح مشكلتك بالتفصيل هنا...",
        min_length=10,
        max_length=2000
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        bot = interaction.client
        
        # 1. Create Private Thread in Main Server
        channel = interaction.channel
        if not isinstance(channel, discord.TextChannel):
            await interaction.followup.send("Error: Please use this button in a Text Channel.", ephemeral=True)
            return

        thread_name = f"ticket-{interaction.user.name}"
        try:
            # Only type=private_thread is truly private, but users can't create them usually unless they have permission
            # The bot creates it, so it's fine.
            thread = await channel.create_thread(
                name=thread_name,
                type=discord.ChannelType.private_thread,
                auto_archive_duration=1440,
                invitable=False
            )
        except Exception as e:
            await interaction.followup.send(f"Failed to create ticket: {str(e)}", ephemeral=True)
            return

        await thread.add_user(interaction.user)

        # 2. Main Server Embed
        embed = discord.Embed(
            title="🎫 تذكرة جديدة | New Ticket",
            description=f"مرحباً {interaction.user.mention}، تم استلام طلبك.\n\n**الموضوع:** {self.subject.value}\n**الوصف:** {self.description.value}\n\nيرجى الانتظار، سيقوم فريق الدعم بالرد عليك هنا.",
            color=0x2ecc71,
            timestamp=datetime.now()
        )
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        embed.set_footer(text="Ticket ID: " + str(thread.id))
        
        await thread.send(content=f"{interaction.user.mention}", embed=embed, view=CloseButtonView())
        await interaction.followup.send(f"✅ تم فتح تذكرتك: {thread.mention}", ephemeral=True)

        # 3. Create Channel in Admin Server
        admin_guild_id = int(bot.config.get("ADMIN_GUILD_ID", 0))
        admin_guild = bot.get_guild(admin_guild_id)
        if not admin_guild:
            await thread.send("⚠️ Warning: Admin server connection failed. Admins might not see this immediately.")
            return

        admin_category_id = int(bot.config.get("ADMIN_CATEGORY_ID", 0))
        category = admin_guild.get_channel(admin_category_id)
        
        overwrites = {
            admin_guild.default_role: discord.PermissionOverwrite(read_messages=False),
            admin_guild.me: discord.PermissionOverwrite(read_messages=True)
        }
        
        # Try to find a role to ping? (Optional)
        
        admin_channel = await admin_guild.create_text_channel(
            name=f"ticket-{interaction.user.name}",
            category=category,
            overwrites=overwrites,
            topic=f"User: {interaction.user.id} | Thread: {thread.id}"
        )

        # 4. Create Webhook in Admin Channel
        webhook = await admin_channel.create_webhook(name="Ticket Proxy")

        # 5. Send Info to Admin Channel
        admin_embed = discord.Embed(
            title="📥 تذكرة جديدة | Incoming Ticket",
            description=f"**العميل:** {interaction.user.mention} (`{interaction.user.id}`)\n**الموضوع:** {self.subject.value}\n**الوصف:** {self.description.value}",
            color=0x3498db,
            timestamp=datetime.now()
        )
        admin_embed.set_thumbnail(url=interaction.user.display_avatar.url)
        # admin_embed.add_field(name="Account Age", value=interaction.user.created_at.strftime("%Y-%m-%d"))
        
        await webhook.send(
            content="@here", # Ping admins
            username=interaction.user.display_name,
            avatar_url=interaction.user.display_avatar.url,
            embed=admin_embed,
            view=AdminControlView()
        )

        # 6. Save Data
        bot.data["active_tickets"][str(thread.id)] = admin_channel.id
        bot.data["reverse_tickets"][str(admin_channel.id)] = thread.id
        save_data(bot.data)


class CloseButtonView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 اغلاق | Close", style=discord.ButtonStyle.danger, custom_id="close_ticket_user")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await close_ticket_logic(interaction, interaction.user)

class AdminControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 اغلاق | Close", style=discord.ButtonStyle.danger, custom_id="close_ticket_admin")
    async def close_admin(self, interaction: discord.Interaction, button: discord.ui.Button):
        await close_ticket_logic(interaction, interaction.user)

async def close_ticket_logic(interaction, closer):
    await interaction.response.defer()
    bot = interaction.client
    
    # Identify channels
    channel_id = str(interaction.channel.id)
    
    main_thread_id = None
    admin_channel_id = None
    
    if channel_id in bot.data["active_tickets"]:
        main_thread_id = int(channel_id)
        admin_channel_id = bot.data["active_tickets"][channel_id]
    elif channel_id in bot.data["reverse_tickets"]:
        admin_channel_id = int(channel_id)
        main_thread_id = bot.data["reverse_tickets"][channel_id]
    else:
        await interaction.followup.send("❌ Could not find linked ticket data.", ephemeral=True)
        return

    main_thread = bot.get_channel(main_thread_id)
    admin_channel = bot.get_channel(admin_channel_id)

    # Generate Transcript (Simple)
    messages = []
    if main_thread:
        try:
            async for msg in main_thread.history(limit=None, oldest_first=True):
                messages.append(f"[{msg.created_at.strftime('%Y-%m-%d %H:%M:%S')}] {msg.author.name}: {msg.content}")
        except:
            messages.append("Failed to fetch history.")

    transcript_text = "\n".join(messages)
    
    # Send Logs & Delete Admin Channel
    if admin_channel:
        try:
            file = discord.File(io.BytesIO(transcript_text.encode('utf-8')), filename=f"transcript-{main_thread_id}.txt")
            await admin_channel.send(f"⛔ Ticket Closed by {closer.name}. Transcript:", file=file)
            await asyncio.sleep(5)
            await admin_channel.delete()
        except:
            pass
            
    # Send Logs & Archive Main Thread
    if main_thread:
        try:
            file = discord.File(io.BytesIO(transcript_text.encode('utf-8')), filename=f"transcript-{main_thread_id}.txt")
            await main_thread.send(f"⛔ Ticket Closed by {closer.name}. Thank you for contacting support.", file=file)
            await main_thread.edit(archived=True, locked=True)
        except:
            pass

    # Cleanup Data
    if str(main_thread_id) in bot.data["active_tickets"]:
        del bot.data["active_tickets"][str(main_thread_id)]
    if str(admin_channel_id) in bot.data["reverse_tickets"]:
        del bot.data["reverse_tickets"][str(admin_channel_id)]
    save_data(bot.data)


class TicketSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setup_ticket(self, ctx):
        """Deploy the ticket panel (Admins only)"""
        await ctx.message.delete()
        embed = discord.Embed(
            title="الدعم الفني | Technical Support",
            description="""
**مرحباً بك في نظام الدعم الفني**

للحصول على مساعدة، يرجى فتح تذكرة جديدة.
سيتم التعامل مع طلبك بخصوصية تامة.

**اضغط على الزر أدناه لفتح تذكرة** 🔽
            """,
            color=0x2f3136
        )
        # embed.set_image(url="YOUR_BANNER_URL_HERE")
        await ctx.send(embed=embed, view=TicketButtonView())

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        # 1. User -> Admin
        if str(message.channel.id) in self.bot.data["active_tickets"]:
            admin_channel_id = self.bot.data["active_tickets"][str(message.channel.id)]
            admin_channel = self.bot.get_channel(admin_channel_id)
            if admin_channel:
                webhooks = await admin_channel.webhooks()
                webhook = discord.utils.get(webhooks, name="Ticket Proxy")
                if not webhook:
                    webhook = await admin_channel.create_webhook(name="Ticket Proxy")
                
                files = [await a.to_file() for a in message.attachments]
                await webhook.send(
                    content=message.content,
                    username=message.author.display_name,
                    avatar_url=message.author.display_avatar.url,
                    files=files,
                    wait=False
                )

        # 2. Admin -> User
        elif str(message.channel.id) in self.bot.data["reverse_tickets"]:
            main_thread_id = self.bot.data["reverse_tickets"][str(message.channel.id)]
            main_thread = self.bot.get_channel(main_thread_id)
            if main_thread:
                embed = discord.Embed(
                    description=message.content,
                    color=0x3498db,
                    timestamp=datetime.now()
                )
                embed.set_author(name=f"الدعم الفني ({message.author.display_name})", icon_url=message.author.display_avatar.url)
                
                files = [await a.to_file() for a in message.attachments]
                await main_thread.send(embed=embed, files=files)

        # Ensure commands still process
        # await self.bot.process_commands(message) # Not needed in Cog listener usually, bot handles it.

if __name__ == "__main__":
    from keep_alive import keep_alive
    keep_alive()
    
    token = config.get("TOKEN")
    if not token or token == "YOUR_BOT_TOKEN_HERE":
        print("Error: TOKEN not found in config.json or Environment Variables!")
    else:
        bot = TicketBot()
        bot.run(token)
