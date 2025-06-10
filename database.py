import os
import pandas as pd
from sqlalchemy import create_engine, text, Column, Integer, String, Float, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from typing import Optional, List, Dict
import json

Base = declarative_base()

class NFLPlayer(Base):
    __tablename__ = 'nfl_players'
    
    id = Column(Integer, primary_key=True)
    player_id = Column(String, unique=True, index=True)
    player_name = Column(String, nullable=False)
    position = Column(String, nullable=False)
    team = Column(String, nullable=False)
    games_played = Column(Integer, default=0)
    overall_rating = Column(Float)
    avg_game_rating = Column(Float)
    best_game_rating = Column(Float)
    worst_game_rating = Column(Float)
    consistency_score = Column(Float)
    rating_trend = Column(String)
    clutch_rating = Column(Float)
    injury_impact = Column(Float)
    season = Column(Integer, default=2024)
    last_updated = Column(DateTime)
    is_top_100 = Column(Boolean, default=False)

class DataRefreshLog(Base):
    __tablename__ = 'data_refresh_log'
    
    id = Column(Integer, primary_key=True)
    refresh_date = Column(DateTime, nullable=False)
    players_updated = Column(Integer, default=0)
    refresh_type = Column(String, default='weekly')  # 'weekly', 'manual', 'initial'

class NFLGameStats(Base):
    __tablename__ = 'nfl_game_stats'
    
    id = Column(Integer, primary_key=True)
    player_id = Column(String, nullable=False, index=True)
    game_number = Column(Integer, nullable=False)
    game_rating = Column(Float)
    statistics = Column(String)  # JSON string of game stats
    season = Column(Integer, default=2024)

class DatabaseManager:
    """Manages PostgreSQL database operations for NFL data"""
    
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable not set")
            
        self.engine = create_engine(self.database_url)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
    def create_tables(self):
        """Create all database tables"""
        Base.metadata.create_all(bind=self.engine)
        
    def clear_all_data(self):
        """Clear all data from tables"""
        with self.engine.connect() as conn:
            conn.execute(text("TRUNCATE nfl_players, nfl_game_stats RESTART IDENTITY CASCADE"))
            conn.commit()
            
    def store_players(self, players_df: pd.DataFrame) -> bool:
        """Store player data in database"""
        try:
            # Clean the data before storing
            clean_df = self._clean_player_data(players_df)
            
            # Store to database
            clean_df.to_sql('nfl_players', self.engine, if_exists='replace', index=False)
            return True
            
        except Exception as e:
            print(f"Error storing players: {str(e)}")
            return False
            
    def store_game_stats(self, player_id: str, game_stats: List[Dict]) -> bool:
        """Store game statistics for a player"""
        try:
            with self.SessionLocal() as session:
                # Clear existing stats for this player
                session.execute(
                    text("DELETE FROM nfl_game_stats WHERE player_id = :player_id"),
                    {"player_id": player_id}
                )
                
                # Insert new stats
                for game_num, stats in enumerate(game_stats, 1):
                    game_stat = NFLGameStats(
                        player_id=player_id,
                        game_number=game_num,
                        game_rating=stats.get('rating', 0),
                        statistics=json.dumps(stats),
                        season=2024
                    )
                    session.add(game_stat)
                    
                session.commit()
                return True
                
        except Exception as e:
            print(f"Error storing game stats for {player_id}: {str(e)}")
            return False
            
    def get_top_100_players(self) -> Optional[pd.DataFrame]:
        """Retrieve top 100 cached players from database"""
        try:
            query = """
            SELECT * FROM nfl_players 
            WHERE is_top_100 = true 
            ORDER BY overall_rating DESC 
            LIMIT 100
            """
            df = pd.read_sql(query, self.engine)
            return df if not df.empty else None
            
        except Exception as e:
            print(f"Error retrieving top 100 players: {str(e)}")
            return None
            
    def get_all_players(self) -> Optional[pd.DataFrame]:
        """Retrieve all players from database"""
        try:
            query = "SELECT * FROM nfl_players ORDER BY overall_rating DESC"
            df = pd.read_sql(query, self.engine)
            return df if not df.empty else None
            
        except Exception as e:
            print(f"Error retrieving players: {str(e)}")
            return None
            
    def get_player_game_stats(self, player_id: str) -> Optional[pd.DataFrame]:
        """Get game statistics for a specific player"""
        try:
            query = """
            SELECT game_number, game_rating, statistics 
            FROM nfl_game_stats 
            WHERE player_id = %s 
            ORDER BY game_number
            """
            df = pd.read_sql(query, self.engine, params=[player_id])
            return df if not df.empty else None
            
        except Exception as e:
            print(f"Error retrieving game stats for {player_id}: {str(e)}")
            return None
            
    def get_players_by_position(self, position: str) -> Optional[pd.DataFrame]:
        """Get players filtered by position"""
        try:
            query = "SELECT * FROM nfl_players WHERE position = %s ORDER BY overall_rating DESC"
            df = pd.read_sql(query, self.engine, params=[position])
            return df if not df.empty else None
            
        except Exception as e:
            print(f"Error retrieving players by position {position}: {str(e)}")
            return None
            
    def get_players_by_team(self, team: str) -> Optional[pd.DataFrame]:
        """Get players filtered by team"""
        try:
            query = "SELECT * FROM nfl_players WHERE team = %s ORDER BY overall_rating DESC"
            df = pd.read_sql(query, self.engine, params=[team])
            return df if not df.empty else None
            
        except Exception as e:
            print(f"Error retrieving players by team {team}: {str(e)}")
            return None
            
    def player_exists(self, player_id: str) -> bool:
        """Check if player exists in database"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text("SELECT COUNT(*) FROM nfl_players WHERE player_id = :player_id"),
                    {"player_id": player_id}
                )
                count = result.scalar()
                return count > 0
                
        except Exception as e:
            print(f"Error checking player existence: {str(e)}")
            return False
            
    def get_database_stats(self) -> Dict:
        """Get database statistics"""
        try:
            with self.engine.connect() as conn:
                player_count = conn.execute(text("SELECT COUNT(*) FROM nfl_players")).scalar()
                game_stats_count = conn.execute(text("SELECT COUNT(*) FROM nfl_game_stats")).scalar()
                
                return {
                    'total_players': player_count,
                    'total_game_stats': game_stats_count,
                    'status': 'connected'
                }
                
        except Exception as e:
            return {
                'total_players': 0,
                'total_game_stats': 0,
                'status': f'error: {str(e)}'
            }
            
    def should_refresh_data(self) -> bool:
        """Check if data should be refreshed (only on Tuesdays)"""
        from datetime import datetime, timedelta
        
        # Check if today is Tuesday (weekday 1)
        today = datetime.now()
        if today.weekday() != 1:  # Not Tuesday
            return False
            
        try:
            # Check if we've already refreshed this week
            with self.engine.connect() as conn:
                result = conn.execute(
                    text("""
                        SELECT MAX(refresh_date) 
                        FROM data_refresh_log 
                        WHERE refresh_date >= %s
                    """),
                    [today - timedelta(days=7)]
                )
                last_refresh = result.scalar()
                
                # If no refresh in the last 7 days, we should refresh
                return last_refresh is None
                
        except Exception as e:
            print(f"Error checking refresh status: {str(e)}")
            return True  # Default to refresh if we can't check
            
    def log_data_refresh(self, players_count: int, refresh_type: str = 'weekly'):
        """Log a data refresh operation"""
        from datetime import datetime
        
        try:
            with self.engine.connect() as conn:
                conn.execute(
                    text("""
                        INSERT INTO data_refresh_log (refresh_date, players_updated, refresh_type)
                        VALUES (%s, %s, %s)
                    """),
                    [datetime.now(), players_count, refresh_type]
                )
                conn.commit()
                
        except Exception as e:
            print(f"Error logging refresh: {str(e)}")
            
    def update_top_100_flags(self):
        """Update the is_top_100 flag for the top 100 players"""
        try:
            with self.engine.connect() as conn:
                # First, clear all top 100 flags
                conn.execute(text("UPDATE nfl_players SET is_top_100 = false"))
                
                # Then set top 100 based on overall rating
                conn.execute(text("""
                    UPDATE nfl_players 
                    SET is_top_100 = true 
                    WHERE id IN (
                        SELECT id FROM nfl_players 
                        ORDER BY overall_rating DESC 
                        LIMIT 100
                    )
                """))
                conn.commit()
                
        except Exception as e:
            print(f"Error updating top 100 flags: {str(e)}")
            
    def _clean_player_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean player data for database storage"""
        clean_df = df.copy()
        
        # Ensure required columns exist
        required_columns = [
            'player_id', 'player_name', 'position', 'team', 'games_played',
            'overall_rating', 'avg_game_rating', 'best_game_rating', 
            'worst_game_rating', 'consistency_score', 'rating_trend',
            'clutch_rating', 'injury_impact'
        ]
        
        for col in required_columns:
            if col not in clean_df.columns:
                if 'rating' in col or 'score' in col:
                    clean_df[col] = 0.0
                elif col == 'games_played':
                    clean_df[col] = 0
                elif col == 'rating_trend':
                    clean_df[col] = 'Stable'
                else:
                    clean_df[col] = ''
                    
        # Convert data types
        numeric_columns = [
            'games_played', 'overall_rating', 'avg_game_rating', 
            'best_game_rating', 'worst_game_rating', 'consistency_score',
            'clutch_rating', 'injury_impact'
        ]
        
        for col in numeric_columns:
            clean_df[col] = pd.to_numeric(clean_df[col], errors='coerce').fillna(0)
            
        # Clean string columns
        string_columns = ['player_name', 'position', 'team', 'rating_trend']
        for col in string_columns:
            clean_df[col] = clean_df[col].astype(str).str.strip()
            
        # Remove any problematic data types (like dict objects)
        for col in clean_df.columns:
            if clean_df[col].dtype == 'object':
                # Convert any non-string objects to strings
                clean_df[col] = clean_df[col].apply(
                    lambda x: str(x) if not isinstance(x, (dict, list)) else ''
                )
                
        return clean_df