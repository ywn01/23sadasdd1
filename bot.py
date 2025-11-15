import discord
from discord import app_commands
from discord.ext import tasks
import os
from dotenv import load_dotenv
from roblox_api import RobloxAPI
from database import Database
from typing import Optional

# Load environment variables
load_dotenv()

# Bot configuration
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise ValueError("DISCORD_TOKEN not found in environment variables")

# Initialize components
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

roblox_api = RobloxAPI()
db = Database()


@client.event
async def on_ready():
    """Bot startup event"""
    print(f"Logged in as {client.user} (ID: {client.user.id})")
    print("------")
    
    # Sync commands
    try:
        synced = await tree.sync()
        print(f"Synced {len(synced)} command(s)")
    except Exception as e:
        print(f"Failed to sync commands: {e}")
    
    # Start monitoring task
    if not monitor_games.is_running():
        monitor_games.start()
    
    print("Bot is ready!")


@tree.command(name="gamevisits", description="Check the total visits for a Roblox game")
@app_commands.describe(game_id="The Roblox game/universe ID")
async def gamevisits(interaction: discord.Interaction, game_id: str):
    """Get game visit statistics"""
    await interaction.response.defer()
    
    try:
        # Validate game ID
        universe_id = int(game_id)
        if universe_id <= 0:
            raise ValueError("Game ID must be positive")
    except ValueError:
        await interaction.followup.send("❌ Invalid game ID. Please provide a valid numeric game ID.")
        return
    
    # Fetch game info
    game_info = await roblox_api.get_game_details(universe_id)
    
    if not game_info:
        await interaction.followup.send(f"❌ Could not find game with ID: {universe_id}")
        return
    
    # Get thumbnail
    thumbnail_url = await roblox_api.get_game_thumbnail(universe_id)
    
    # Create embed
    embed = discord.Embed(
        title=f"📊 {game_info['name']}",
        description=game_info['description'][:200] + "..." if len(game_info['description']) > 200 else game_info['description'],
        color=discord.Color.blue()
    )
    
    # Add fields
    embed.add_field(name="👥 Total Visits", value=f"{game_info['visits']:,}", inline=True)
    embed.add_field(name="🎮 Currently Playing", value=f"{game_info['playing']:,}", inline=True)
    embed.add_field(name="⭐ Favorites", value=f"{game_info['favoritedCount']:,}", inline=True)
    embed.add_field(name="👤 Max Players", value=f"{game_info['maxPlayers']}", inline=True)
    embed.add_field(name="🆔 Game ID", value=f"{universe_id}", inline=True)
    embed.add_field(name="🏠 Place ID", value=f"{game_info['rootPlaceId']}", inline=True)
    
    # Add creator info
    creator = game_info.get('creator', {})
    creator_name = creator.get('name', 'Unknown')
    creator_type = creator.get('type', 'Unknown')
    embed.add_field(name="👨‍💻 Creator", value=f"{creator_name} ({creator_type})", inline=False)
    
    # Add thumbnail
    if thumbnail_url:
        embed.set_thumbnail(url=thumbnail_url)
    
    # Add footer
    embed.set_footer(text=f"Requested by {interaction.user.name}", icon_url=interaction.user.display_avatar.url)
    
    await interaction.followup.send(embed=embed)


@tree.command(name="togglelogs", description="Toggle join/leave logs for a Roblox game")
@app_commands.describe(
    game_id="The Roblox game/universe ID",
    channel_id="The Discord channel ID for logs (optional if toggling off)"
)
async def togglelogs(interaction: discord.Interaction, game_id: str, channel_id: Optional[str] = None):
    """Toggle game monitoring for join/leave logs"""
    await interaction.response.defer()
    
    # Check permissions
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.followup.send("❌ You need 'Manage Channels' permission to use this command.")
        return
    
    try:
        # Validate game ID
        universe_id = int(game_id)
        if universe_id <= 0:
            raise ValueError("Game ID must be positive")
    except ValueError:
        await interaction.followup.send("❌ Invalid game ID. Please provide a valid numeric game ID.")
        return
    
    # Check if monitor exists
    existing_monitor = db.get_monitor(interaction.guild_id, universe_id)
    
    if existing_monitor:
        # Toggle existing monitor
        new_state = db.toggle_monitor(interaction.guild_id, universe_id)
        
        if new_state is None:
            await interaction.followup.send("❌ Failed to toggle monitoring.")
            return
        
        if new_state:
            embed = discord.Embed(
                title="✅ Monitoring Enabled",
                description=f"Join/leave logs for game `{universe_id}` have been **enabled**.",
                color=discord.Color.green()
            )
            embed.add_field(name="Channel", value=f"<#{existing_monitor['channel_id']}>", inline=False)
        else:
            embed = discord.Embed(
                title="⏸️ Monitoring Disabled",
                description=f"Join/leave logs for game `{universe_id}` have been **disabled**.",
                color=discord.Color.orange()
            )
        
        await interaction.followup.send(embed=embed)
    else:
        # Create new monitor
        if not channel_id:
            await interaction.followup.send("❌ Please provide a channel ID to enable monitoring for this game.")
            return
        
        try:
            target_channel_id = int(channel_id)
            if target_channel_id <= 0:
                raise ValueError("Channel ID must be positive")
        except ValueError:
            await interaction.followup.send("❌ Invalid channel ID. Please provide a valid numeric channel ID.")
            return
        
        # Verify channel exists and bot has permissions
        channel = interaction.guild.get_channel(target_channel_id)
        if not channel:
            await interaction.followup.send(f"❌ Could not find channel with ID: {target_channel_id}")
            return
        
        if not channel.permissions_for(interaction.guild.me).send_messages:
            await interaction.followup.send(f"❌ I don't have permission to send messages in <#{target_channel_id}>")
            return
        
        # Verify game exists
        game_info = await roblox_api.get_game_info(universe_id)
        if not game_info:
            await interaction.followup.send(f"❌ Could not find game with ID: {universe_id}")
            return
        
        # Add monitor
        success = db.add_monitor(interaction.guild_id, universe_id, target_channel_id)
        
        if success:
            embed = discord.Embed(
                title="✅ Monitoring Enabled",
                description=f"Join/leave logs for **{game_info['name']}** are now being tracked!",
                color=discord.Color.green()
            )
            embed.add_field(name="Game ID", value=f"`{universe_id}`", inline=True)
            embed.add_field(name="Channel", value=f"<#{target_channel_id}>", inline=True)
            embed.set_footer(text="Player count changes will be logged in the specified channel")
            
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ Failed to enable monitoring. Please try again.")


@tree.command(name="gamestats", description="Get comprehensive statistics for a Roblox game")
@app_commands.describe(game_id="The Roblox game/universe ID")
async def gamestats(interaction: discord.Interaction, game_id: str):
    """Get comprehensive game statistics"""
    await interaction.response.defer()
    
    try:
        # Validate game ID
        universe_id = int(game_id)
        if universe_id <= 0:
            raise ValueError("Game ID must be positive")
    except ValueError:
        await interaction.followup.send("❌ Invalid game ID. Please provide a valid numeric game ID.")
        return
    
    # Fetch game info
    game_info = await roblox_api.get_game_details(universe_id)
    
    if not game_info:
        await interaction.followup.send(f"❌ Could not find game with ID: {universe_id}")
        return
    
    # Get thumbnail
    thumbnail_url = await roblox_api.get_game_thumbnail(universe_id)
    
    # Create embed
    embed = discord.Embed(
        title=f"📈 {game_info['name']} - Complete Stats",
        description=game_info['description'][:300] + "..." if len(game_info['description']) > 300 else game_info['description'],
        color=discord.Color.purple()
    )
    
    # Player stats
    embed.add_field(
        name="👥 Player Statistics",
        value=f"**Total Visits:** {game_info['visits']:,}\n"
              f"**Currently Playing:** {game_info['playing']:,}\n"
              f"**Max Players:** {game_info['maxPlayers']}",
        inline=False
    )
    
    # Engagement stats
    embed.add_field(
        name="⭐ Engagement",
        value=f"**Favorites:** {game_info['favoritedCount']:,}",
        inline=False
    )
    
    # Game info
    creator = game_info.get('creator', {})
    creator_name = creator.get('name', 'Unknown')
    creator_type = creator.get('type', 'Unknown')
    
    price_text = 'Free' if game_info.get('price') == 0 or not game_info.get('price') else f"{game_info.get('price')} Robux"
    embed.add_field(
        name="ℹ️ Game Information",
        value=f"**Creator:** {creator_name} ({creator_type})\n"
              f"**Game ID:** {universe_id}\n"
              f"**Place ID:** {game_info['rootPlaceId']}\n"
              f"**Price:** {price_text}",
        inline=False
    )
    
    # Dates
    if game_info.get('created'):
        created_date = game_info['created'].split('T')[0]
        embed.add_field(name="📅 Created", value=created_date, inline=True)
    
    if game_info.get('updated'):
        updated_date = game_info['updated'].split('T')[0]
        embed.add_field(name="🔄 Last Updated", value=updated_date, inline=True)
    
    # Add thumbnail
    if thumbnail_url:
        embed.set_thumbnail(url=thumbnail_url)
    
    # Add footer
    embed.set_footer(text=f"Requested by {interaction.user.name}", icon_url=interaction.user.display_avatar.url)
    
    await interaction.followup.send(embed=embed)


@tasks.loop(minutes=1)
async def monitor_games():
    """Background task to monitor games for player changes"""
    monitors = db.get_all_monitors(enabled_only=True)
    
    for monitor in monitors:
        try:
            game_id = monitor['game_id']
            channel_id = monitor['channel_id']
            guild_id = monitor['guild_id']
            
            # Get current player count
            current_count = await roblox_api.get_game_players(game_id)
            
            if current_count is None:
                continue
            
            # Get previous count
            previous_count = db.update_player_state(game_id, current_count)
            
            # Skip if first time checking
            if previous_count is None:
                continue
            
            # Check for changes
            if current_count != previous_count:
                # Get channel
                channel = client.get_channel(channel_id)
                if not channel:
                    continue
                
                # Get game info
                game_info = await roblox_api.get_game_info(game_id)
                game_name = game_info['name'] if game_info else f"Game {game_id}"
                
                # Calculate change
                change = current_count - previous_count
                
                # Create embed
                if change > 0:
                    embed = discord.Embed(
                        title="📈 Players Joined",
                        description=f"**{game_name}**",
                        color=discord.Color.green()
                    )
                    embed.add_field(name="Change", value=f"+{change} player(s)", inline=True)
                else:
                    embed = discord.Embed(
                        title="📉 Players Left",
                        description=f"**{game_name}**",
                        color=discord.Color.red()
                    )
                    embed.add_field(name="Change", value=f"{change} player(s)", inline=True)
                
                embed.add_field(name="Current Players", value=f"{current_count}", inline=True)
                embed.add_field(name="Previous Players", value=f"{previous_count}", inline=True)
                embed.set_footer(text=f"Game ID: {game_id}")
                
                try:
                    await channel.send(embed=embed)
                except discord.Forbidden:
                    print(f"No permission to send to channel {channel_id}")
                except Exception as e:
                    print(f"Error sending message: {e}")
        
        except Exception as e:
            print(f"Error monitoring game {monitor.get('game_id')}: {e}")


@monitor_games.before_loop
async def before_monitor():
    """Wait for bot to be ready before starting monitor"""
    await client.wait_until_ready()


@client.event
async def on_disconnect():
    """Cleanup on disconnect"""
    await roblox_api.close_session()


# Run the bot
if __name__ == "__main__":
    try:
        client.run(TOKEN)
    except KeyboardInterrupt:
        print("\nShutting down bot...")
    finally:
        import asyncio
        asyncio.run(roblox_api.close_session())
