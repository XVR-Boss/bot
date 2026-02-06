import discord
from discord.ext import commands
from discord import app_commands

TOKEN = "YOUR_BOT_TOKEN_HERE"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")


class ChannelSelect(discord.ui.Select):
    def __init__(self, guild: discord.Guild):
        options = [
            discord.SelectOption(
                label=channel.name,
                value=str(channel.id),
                description=channel.__class__.__name__
            )
            for channel in guild.channels
        ]

        super().__init__(
            placeholder="Select channels to delete",
            min_values=1,
            max_values=min(25, len(options)),
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        self.view.selected_channels = self.values
        await interaction.response.send_message(
            f"Selected **{len(self.values)}** channel(s). Click **Confirm** to delete.",
            ephemeral=True
        )


class ConfirmView(discord.ui.View):
    def __init__(self, guild: discord.Guild):
        super().__init__(timeout=60)
        self.guild = guild
        self.selected_channels = []

        self.add_item(ChannelSelect(guild))

    @discord.ui.button(label="Confirm Delete", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.manage_channels:
            await interaction.response.send_message(
                "❌ You don't have permission to delete channels.",
                ephemeral=True
            )
            return

        deleted = 0
        for channel_id in self.selected_channels:
            channel = self.guild.get_channel(int(channel_id))
            if channel:
                try:
                    await channel.delete(reason=f"Deleted by {interaction.user}")
                    deleted += 1
                except Exception as e:
                    print(f"Failed to delete {channel}: {e}")

        await interaction.response.send_message(
            f"✅ Deleted **{deleted}** channel(s).",
            ephemeral=True
        )
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("❎ Deletion cancelled.", ephemeral=True)
        self.stop()


@bot.tree.command(name="deletechannels", description="Mass delete channels (Admin only)")
@app_commands.checks.has_permissions(manage_channels=True)
async def delete_channels(interaction: discord.Interaction):
    view = ConfirmView(interaction.guild)
    await interaction.response.send_message(
        "⚠️ Select channels to delete:",
        view=view,
        ephemeral=True
    )


@delete_channels.error
async def delete_channels_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message(
            "❌ You need **Manage Channels** permission.",
            ephemeral=True
        )


bot.run(TOKEN)
