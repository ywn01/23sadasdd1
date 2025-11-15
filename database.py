import sqlite3
import json
from typing import Optional, List, Dict, Any
from datetime import datetime


class Database:
    """Handles database operations for game monitoring"""
    
    def __init__(self, db_path: str = "roblox_bot.db"):
        self.db_path = db_path
        self._conn = None
        self.init_database()
    
    def _get_connection(self):
        """Get database connection (reuse for in-memory databases)"""
        if self.db_path == ":memory:":
            if self._conn is None:
                self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
            return self._conn
        return sqlite3.connect(self.db_path)
    
    def _close_connection(self, conn):
        """Close connection only if not in-memory"""
        if self.db_path != ":memory:":
            conn.close()
    
    def init_database(self):
        """Initialize database tables"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Table for monitoring configurations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS game_monitors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                game_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                enabled INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(guild_id, game_id)
            )
        """)
        
        # Table for tracking player states (for join/leave detection)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS player_states (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id INTEGER NOT NULL,
                player_count INTEGER NOT NULL,
                last_checked TEXT NOT NULL,
                UNIQUE(game_id)
            )
        """)
        
        conn.commit()
        self._close_connection(conn)
    
    def add_monitor(self, guild_id: int, game_id: int, channel_id: int) -> bool:
        """
        Add or update a game monitor
        
        Args:
            guild_id: Discord guild/server ID
            game_id: Roblox game/universe ID
            channel_id: Discord channel ID for logs
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            now = datetime.utcnow().isoformat()
            
            cursor.execute("""
                INSERT INTO game_monitors (guild_id, game_id, channel_id, enabled, created_at, updated_at)
                VALUES (?, ?, ?, 1, ?, ?)
                ON CONFLICT(guild_id, game_id) 
                DO UPDATE SET 
                    channel_id = excluded.channel_id,
                    enabled = 1,
                    updated_at = excluded.updated_at
            """, (guild_id, game_id, channel_id, now, now))
            
            conn.commit()
            self._close_connection(conn)
            return True
        except Exception as e:
            print(f"Error adding monitor: {e}")
            return False
    
    def remove_monitor(self, guild_id: int, game_id: int) -> bool:
        """
        Remove a game monitor
        
        Args:
            guild_id: Discord guild/server ID
            game_id: Roblox game/universe ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                DELETE FROM game_monitors 
                WHERE guild_id = ? AND game_id = ?
            """, (guild_id, game_id))
            
            conn.commit()
            self._close_connection(conn)
            return True
        except Exception as e:
            print(f"Error removing monitor: {e}")
            return False
    
    def toggle_monitor(self, guild_id: int, game_id: int) -> Optional[bool]:
        """
        Toggle a game monitor on/off
        
        Args:
            guild_id: Discord guild/server ID
            game_id: Roblox game/universe ID
            
        Returns:
            New enabled state (True/False) or None if not found
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Get current state
            cursor.execute("""
                SELECT enabled FROM game_monitors 
                WHERE guild_id = ? AND game_id = ?
            """, (guild_id, game_id))
            
            result = cursor.fetchone()
            if not result:
                self._close_connection(conn)
                return None
            
            new_state = 0 if result[0] == 1 else 1
            now = datetime.utcnow().isoformat()
            
            cursor.execute("""
                UPDATE game_monitors 
                SET enabled = ?, updated_at = ?
                WHERE guild_id = ? AND game_id = ?
            """, (new_state, now, guild_id, game_id))
            
            conn.commit()
            self._close_connection(conn)
            return bool(new_state)
        except Exception as e:
            print(f"Error toggling monitor: {e}")
            return None
    
    def get_monitor(self, guild_id: int, game_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a specific game monitor
        
        Args:
            guild_id: Discord guild/server ID
            game_id: Roblox game/universe ID
            
        Returns:
            Monitor data or None if not found
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, guild_id, game_id, channel_id, enabled, created_at, updated_at
                FROM game_monitors 
                WHERE guild_id = ? AND game_id = ?
            """, (guild_id, game_id))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return {
                    "id": result[0],
                    "guild_id": result[1],
                    "game_id": result[2],
                    "channel_id": result[3],
                    "enabled": bool(result[4]),
                    "created_at": result[5],
                    "updated_at": result[6]
                }
            return None
        except Exception as e:
            print(f"Error getting monitor: {e}")
            return None
    
    def get_all_monitors(self, enabled_only: bool = True) -> List[Dict[str, Any]]:
        """
        Get all game monitors
        
        Args:
            enabled_only: Only return enabled monitors
            
        Returns:
            List of monitor data
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if enabled_only:
                cursor.execute("""
                    SELECT id, guild_id, game_id, channel_id, enabled, created_at, updated_at
                    FROM game_monitors 
                    WHERE enabled = 1
                """)
            else:
                cursor.execute("""
                    SELECT id, guild_id, game_id, channel_id, enabled, created_at, updated_at
                    FROM game_monitors
                """)
            
            results = cursor.fetchall()
            conn.close()
            
            monitors = []
            for result in results:
                monitors.append({
                    "id": result[0],
                    "guild_id": result[1],
                    "game_id": result[2],
                    "channel_id": result[3],
                    "enabled": bool(result[4]),
                    "created_at": result[5],
                    "updated_at": result[6]
                })
            
            return monitors
        except Exception as e:
            print(f"Error getting monitors: {e}")
            return []
    
    def update_player_state(self, game_id: int, player_count: int) -> Optional[int]:
        """
        Update player state and return previous count
        
        Args:
            game_id: Roblox game/universe ID
            player_count: Current player count
            
        Returns:
            Previous player count or None if first time
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get previous count
            cursor.execute("""
                SELECT player_count FROM player_states 
                WHERE game_id = ?
            """, (game_id,))
            
            result = cursor.fetchone()
            previous_count = result[0] if result else None
            
            now = datetime.utcnow().isoformat()
            
            # Update or insert
            cursor.execute("""
                INSERT INTO player_states (game_id, player_count, last_checked)
                VALUES (?, ?, ?)
                ON CONFLICT(game_id) 
                DO UPDATE SET 
                    player_count = excluded.player_count,
                    last_checked = excluded.last_checked
            """, (game_id, player_count, now))
            
            conn.commit()
            conn.close()
            return previous_count
        except Exception as e:
            print(f"Error updating player state: {e}")
            return None
