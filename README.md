# Roblox Discord Bot

A Discord bot that integrates with Roblox APIs to provide game statistics and player monitoring features.

## Features

### Slash Commands

1. **`/gamevisits <game_id>`**
   - Check the total visits for a Roblox game
   - Displays comprehensive game information including:
     - Total visits
     - Currently playing count
     - Favorites
     - Max players
     - Creator information
     - Game thumbnail

2. **`/togglelogs <game_id> [channel_id]`**
   - Toggle join/leave logs for a Roblox game
   - Monitors player count changes and logs them to a specified Discord channel
   - Requires "Manage Channels" permission
   - Usage:
     - First time: `/togglelogs 123456789 987654321` (enables monitoring)
     - Toggle off: `/togglelogs 123456789` (disables monitoring)
     - Toggle on again: `/togglelogs 123456789` (re-enables monitoring)

3. **`/gamestats <game_id>`**
   - Get comprehensive statistics for a Roblox game
   - Shows detailed information including:
     - Player statistics (visits, current players, max players)
     - Engagement metrics (favorites)
     - Game information (creator, IDs, price)
     - Creation and update dates

## Setup Instructions

### Prerequisites

- Python 3.8 or higher
- A Discord bot token
- pip (Python package manager)

### Installation

1. **Clone or download this repository**

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create a Discord Bot**
   - Go to [Discord Developer Portal](https://discord.com/developers/applications)
   - Click "New Application" and give it a name
   - Go to the "Bot" section and click "Add Bot"
   - Under "Privileged Gateway Intents", enable:
     - Message Content Intent
     - Server Members Intent (optional)
   - Copy your bot token

4. **Configure the bot**
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Edit `.env` and add your Discord bot token:
     ```
     DISCORD_TOKEN=your_actual_bot_token_here
     ```

5. **Invite the bot to your server**
   - Go to the "OAuth2" > "URL Generator" section
   - Select scopes: `bot` and `applications.commands`
   - Select bot permissions:
     - Send Messages
     - Embed Links
     - Read Message History
     - Use Slash Commands
   - Copy the generated URL and open it in your browser
   - Select your server and authorize the bot

### Running the Bot

```bash
python bot.py
```

The bot will:
- Connect to Discord
- Sync slash commands (may take a few minutes to appear)
- Start monitoring configured games
- Display "Bot is ready!" when fully initialized

## Usage Examples

### Check Game Visits
```
/gamevisits 2753915549
```
This will display visit statistics for the game with ID 2753915549 (Blox Fruits).

### Enable Player Monitoring
```
/togglelogs 2753915549 1234567890123456789
```
This enables monitoring for game 2753915549 and sends player change notifications to channel 1234567890123456789.

### Get Comprehensive Stats
```
/gamestats 2753915549
```
This displays detailed statistics for the specified game.

## How to Find Game IDs

1. **From Roblox Game URL:**
   - Go to the game page on Roblox
   - The URL will look like: `https://www.roblox.com/games/123456789/Game-Name`
   - The number after `/games/` is the **Place ID**
   
2. **Convert Place ID to Universe ID:**
   - The bot uses Universe IDs (not Place IDs)
   - You can use the Roblox API to convert:
     ```
     https://apis.roblox.com/universes/v1/places/PLACE_ID/universe
     ```
   - Or try using the Place ID directly - the bot will attempt to work with it

3. **From Roblox API:**
   - Use: `https://games.roblox.com/v1/games/list?universeIds=UNIVERSE_ID`

## How to Find Discord Channel IDs

1. Enable Developer Mode in Discord:
   - User Settings > Advanced > Developer Mode (toggle on)

2. Right-click on any channel and select "Copy ID"

## Database

The bot uses SQLite to store:
- Game monitoring configurations
- Player state tracking for change detection

Database file: `roblox_bot.db` (created automatically)

## Monitoring System

The bot checks monitored games every **1 minute** for player count changes. When a change is detected:
- **Players Join**: Green embed with +X players
- **Players Leave**: Red embed with -X players

Each notification includes:
- Game name
- Player change amount
- Current player count
- Previous player count

## Troubleshooting

### Commands not appearing
- Wait a few minutes after starting the bot
- Try kicking and re-inviting the bot with the correct permissions
- Ensure the bot has `applications.commands` scope

### "Could not find game with ID"
- Verify you're using the correct Universe ID (not Place ID)
- Check if the game exists and is public

### "I don't have permission to send messages"
- Ensure the bot has "Send Messages" and "Embed Links" permissions in the target channel

### Monitoring not working
- Check that the bot is running continuously
- Verify the channel still exists
- Ensure the bot has permissions in the monitoring channel

## API Rate Limits

The bot uses public Roblox APIs which have rate limits. If you monitor many games simultaneously, you may encounter rate limiting. The bot includes basic error handling for this.

## Support

For issues or questions:
1. Check the console output for error messages
2. Verify all configuration steps were completed
3. Ensure your Discord bot token is valid

## License

This project is provided as-is for educational and personal use.
