import aiohttp
from typing import Optional, Dict, Any, List


class RobloxAPI:
    """Handles all Roblox API interactions"""
    
    BASE_URL = "https://games.roblox.com"
    USERS_URL = "https://users.roblox.com"
    THUMBNAILS_URL = "https://thumbnails.roblox.com"
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def create_session(self):
        """Create aiohttp session"""
        if not self.session:
            self.session = aiohttp.ClientSession()
    
    async def close_session(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def get_game_info(self, universe_id: int) -> Optional[Dict[str, Any]]:
        """
        Get game information by universe ID
        
        Args:
            universe_id: The Roblox universe/game ID
            
        Returns:
            Dictionary with game info or None if not found
        """
        await self.create_session()
        
        try:
            url = f"{self.BASE_URL}/v1/games"
            params = {"universeIds": universe_id}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("data") and len(data["data"]) > 0:
                        return data["data"][0]
                return None
        except Exception as e:
            print(f"Error fetching game info: {e}")
            return None
    
    async def get_game_visits(self, universe_id: int) -> Optional[int]:
        """
        Get total visits for a game
        
        Args:
            universe_id: The Roblox universe/game ID
            
        Returns:
            Number of visits or None if not found
        """
        game_info = await self.get_game_info(universe_id)
        if game_info:
            return game_info.get("visits", 0)
        return None
    
    async def get_game_players(self, universe_id: int) -> Optional[int]:
        """
        Get current active players in a game
        
        Args:
            universe_id: The Roblox universe/game ID
            
        Returns:
            Number of active players or None if not found
        """
        game_info = await self.get_game_info(universe_id)
        if game_info:
            return game_info.get("playing", 0)
        return None
    
    async def get_game_details(self, universe_id: int) -> Optional[Dict[str, Any]]:
        """
        Get comprehensive game details including stats
        
        Args:
            universe_id: The Roblox universe/game ID
            
        Returns:
            Dictionary with game details or None if not found
        """
        game_info = await self.get_game_info(universe_id)
        if not game_info:
            return None
        
        return {
            "id": game_info.get("id"),
            "rootPlaceId": game_info.get("rootPlaceId"),
            "name": game_info.get("name", "Unknown Game"),
            "description": game_info.get("description", "No description available"),
            "creator": game_info.get("creator", {}),
            "visits": game_info.get("visits", 0),
            "playing": game_info.get("playing", 0),
            "maxPlayers": game_info.get("maxPlayers", 0),
            "created": game_info.get("created"),
            "updated": game_info.get("updated"),
            "price": game_info.get("price"),
            "favoritedCount": game_info.get("favoritedCount", 0)
        }
    
    async def get_game_thumbnail(self, universe_id: int) -> Optional[str]:
        """
        Get game thumbnail URL
        
        Args:
            universe_id: The Roblox universe/game ID
            
        Returns:
            Thumbnail URL or None if not found
        """
        await self.create_session()
        
        try:
            url = f"{self.THUMBNAILS_URL}/v1/games/icons"
            params = {
                "universeIds": universe_id,
                "size": "512x512",
                "format": "Png"
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("data") and len(data["data"]) > 0:
                        return data["data"][0].get("imageUrl")
                return None
        except Exception as e:
            print(f"Error fetching game thumbnail: {e}")
            return None
    
    async def get_players_in_game(self, place_id: int) -> List[Dict[str, Any]]:
        """
        Get list of players currently in a game (limited by API)
        Note: This requires the place ID, not universe ID
        
        Args:
            place_id: The Roblox place ID
            
        Returns:
            List of player data
        """
        await self.create_session()
        
        try:
            # Note: This endpoint may have limitations or require authentication
            # For basic monitoring, we'll use the player count from game info
            url = f"{self.BASE_URL}/v1/games/{place_id}/servers/Public"
            params = {"limit": 10}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("data", [])
                return []
        except Exception as e:
            print(f"Error fetching players: {e}")
            return []
