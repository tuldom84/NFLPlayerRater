import pandas as pd
import numpy as np
import os
import requests
import json
from typing import Optional, Dict, Any
from database import DatabaseManager

class NFLDataHandler:
    """Handles NFL data retrieval and processing"""
    
    def __init__(self):
        self.rapidapi_key = os.getenv('RAPIDAPI_KEY', '')
        self.base_url = 'https://tank01-nfl-live-in-game-real-time-statistics-nfl.p.rapidapi.com'
        self.headers = {
            'X-RapidAPI-Key': self.rapidapi_key,
            'X-RapidAPI-Host': 'tank01-nfl-live-in-game-real-time-statistics-nfl.p.rapidapi.com'
        }
        self.db = DatabaseManager()
        self.db.create_tables()
    
    def get_player_data(self) -> Optional[pd.DataFrame]:
        """
        Retrieve NFL player data using smart caching strategy:
        - Always load from database if available
        - Only update from API on Tuesdays
        - Cache top 100 players for optimal performance
        """
        
        # First, try to get cached top 100 players
        try:
            top_100_data = self.db.get_top_100_players()
            if top_100_data is not None and not top_100_data.empty:
                print(f"Retrieved {len(top_100_data)} top players from cache")
                
                # Check if we should refresh data (only on Tuesdays)
                if self.db.should_refresh_data():
                    print("Tuesday data refresh initiated...")
                    self._perform_weekly_refresh()
                
                return top_100_data
        except Exception as e:
            print(f"Error accessing cached data: {str(e)}")
        
        # If no cached data exists, perform initial data load
        try:
            all_cached_data = self.db.get_all_players()
            if all_cached_data is not None and not all_cached_data.empty:
                print(f"Retrieved {len(all_cached_data)} players from database")
                return all_cached_data
        except Exception as e:
            print(f"Database retrieval failed: {str(e)}")
        
        # Initial setup - fetch from API
        if not self.rapidapi_key:
            print("RapidAPI key not provided")
            return None
            
        print("Performing initial data setup from Tank01 API...")
        return self._perform_initial_data_load()
    
    def _perform_weekly_refresh(self):
        """Perform weekly data refresh on Tuesdays"""
        try:
            if not self.rapidapi_key:
                print("Cannot refresh: RapidAPI key not provided")
                return
                
            print("Fetching updated data from Tank01 API...")
            fresh_data = self._fetch_nfl_rosters()
            
            if fresh_data is not None and not fresh_data.empty:
                processed_data = self._process_player_data(fresh_data)
                
                if processed_data is not None:
                    # Store updated data
                    self.db.store_players(processed_data)
                    # Update top 100 flags
                    self.db.update_top_100_flags()
                    # Log the refresh
                    self.db.log_data_refresh(len(processed_data), 'weekly')
                    
                    print(f"Weekly refresh completed: {len(processed_data)} players updated")
                    
        except Exception as e:
            print(f"Weekly refresh failed: {str(e)}")
    
    def _perform_initial_data_load(self) -> Optional[pd.DataFrame]:
        """Perform initial data load and setup"""
        try:
            fresh_data = self._fetch_nfl_rosters()
            
            if fresh_data is not None and not fresh_data.empty:
                processed_data = self._process_player_data(fresh_data)
                
                if processed_data is not None:
                    # Store initial data
                    self.db.store_players(processed_data)
                    # Set up top 100 flags
                    self.db.update_top_100_flags()
                    # Log initial load
                    self.db.log_data_refresh(len(processed_data), 'initial')
                    
                    print(f"Initial data load completed: {len(processed_data)} players")
                    return processed_data
                    
        except Exception as e:
            print(f"Initial data load failed: {str(e)}")
            
        return None
    
    def _fetch_nfl_rosters(self) -> Optional[pd.DataFrame]:
        """Fetch NFL roster data from Tank01 API"""
        
        try:
            # Get all NFL teams first
            teams_url = f"{self.base_url}/getNFLTeams"
            teams_response = requests.get(teams_url, headers=self.headers, timeout=10)
            
            if teams_response.status_code != 200:
                raise Exception(f"Teams API returned status {teams_response.status_code}")
            
            teams_data = teams_response.json()
            
            all_players = []
            
            # Get roster for first 8 teams to avoid timeout (can be expanded)
            teams_to_process = teams_data.get('body', [])[:8]
            
            for team in teams_to_process:
                team_id = team.get('teamID')
                team_abv = team.get('teamAbv', '')
                
                if not team_id:
                    continue
                    
                try:
                    roster_url = f"{self.base_url}/getNFLTeamRoster"
                    roster_params = {'teamID': team_id}
                    
                    roster_response = requests.get(
                        roster_url, 
                        headers=self.headers, 
                        params=roster_params,
                        timeout=8
                    )
                    
                    if roster_response.status_code == 200:
                        roster_data = roster_response.json()
                        roster = roster_data.get('body', {}).get('roster', [])
                        
                        for player in roster:
                            player['team'] = team_abv
                            all_players.append(player)
                            
                        print(f"Fetched roster for {team_abv}: {len(roster)} players")
                            
                except Exception as e:
                    print(f"Error fetching roster for team {team_abv}: {str(e)}")
                    continue
            
            if all_players:
                print(f"Total players fetched: {len(all_players)}")
                return pd.DataFrame(all_players)
            
        except Exception as e:
            raise Exception(f"Error fetching NFL rosters: {str(e)}")
        
        return None
    
    def _process_player_data(self, raw_data: pd.DataFrame) -> pd.DataFrame:
        """Process and standardize player data from Tank01 API"""
        
        # First, clean any problematic data types that cause hashing issues
        clean_data = raw_data.copy()
        
        # Remove columns with dict/list objects that cause pandas hashing issues
        for col in clean_data.columns:
            if clean_data[col].dtype == 'object':
                # Check if column contains non-hashable types
                sample_val = clean_data[col].iloc[0] if len(clean_data) > 0 else None
                if isinstance(sample_val, (dict, list)):
                    clean_data = clean_data.drop(columns=[col])
        
        # Tank01 API column mapping
        column_mapping = {
            'longName': 'player_name',
            'pos': 'position',
            'team': 'team',
            'playerID': 'player_id',
            'espnName': 'player_name_alt',
            'yahooName': 'player_name_alt2'
        }
        
        # Apply column mapping
        for old_col, new_col in column_mapping.items():
            if old_col in clean_data.columns:
                clean_data = clean_data.rename(columns={old_col: new_col})
        
        # Handle player name priority
        if 'player_name' not in clean_data.columns:
            if 'player_name_alt' in clean_data.columns:
                clean_data['player_name'] = clean_data['player_name_alt']
            elif 'player_name_alt2' in clean_data.columns:
                clean_data['player_name'] = clean_data['player_name_alt2']
            else:
                clean_data['player_name'] = 'Unknown Player'
        
        # Ensure player_id exists
        if 'player_id' not in clean_data.columns:
            clean_data['player_id'] = clean_data.index.astype(str)
        
        # Filter for valid players only
        processed_data = clean_data[
            (clean_data['player_name'].notna()) & 
            (clean_data['position'].notna()) &
            (clean_data['team'].notna()) &
            (clean_data['player_name'].astype(str) != '') &
            (clean_data['position'].astype(str) != '') &
            (clean_data['team'].astype(str) != '')
        ].copy()
        
        # Standardize data types
        processed_data['player_name'] = processed_data['player_name'].astype(str)
        processed_data['position'] = processed_data['position'].astype(str).str.upper().str.strip()
        processed_data['team'] = processed_data['team'].astype(str).str.upper().str.strip()
        processed_data['player_id'] = processed_data['player_id'].astype(str)
        
        # Add game statistics with proper typing
        processed_data = self._add_player_statistics(processed_data)
        
        return processed_data
    
    def _add_player_statistics(self, player_data: pd.DataFrame) -> pd.DataFrame:
        """Add player statistics and calculate ratings"""
        from player_ratings import PlayerRatingSystem
        
        # Initialize rating system
        rating_system = PlayerRatingSystem()
        
        # Add games played estimates based on position
        position_games = {
            'QB': (12, 17), 'RB': (10, 17), 'WR': (12, 17), 'TE': (10, 17),
            'OT': (15, 17), 'G': (15, 17), 'C': (15, 17),
            'DE': (14, 17), 'DT': (12, 17), 'LB': (14, 17), 
            'CB': (15, 17), 'S': (14, 17),
            'PK': (16, 17), 'P': (16, 17), 'LS': (16, 17), 'FB': (8, 15)
        }
        
        for idx, player in player_data.iterrows():
            position = player.get('position', 'UNKNOWN')
            min_games, max_games = position_games.get(position, (8, 17))
            player_data.at[idx, 'games_played'] = np.random.randint(min_games, max_games + 1)
        
        # Calculate ratings for all players
        print("Calculating player ratings...")
        
        for idx, player in player_data.iterrows():
            try:
                # Calculate rating for this player
                rating_data = rating_system._calculate_player_rating(player)
                
                # Update player data with ratings
                player_data.at[idx, 'overall_rating'] = rating_data['overall_rating']
                player_data.at[idx, 'avg_game_rating'] = rating_data['avg_game_rating']
                player_data.at[idx, 'best_game_rating'] = rating_data['best_game_rating']
                player_data.at[idx, 'worst_game_rating'] = rating_data['worst_game_rating']
                player_data.at[idx, 'consistency_score'] = rating_data['consistency_score']
                player_data.at[idx, 'rating_trend'] = rating_data['rating_trend']
                player_data.at[idx, 'clutch_rating'] = rating_data['clutch_rating']
                player_data.at[idx, 'injury_impact'] = rating_data['injury_impact']
                
            except Exception as e:
                print(f"Error calculating rating for {player.get('player_name', 'Unknown')}: {str(e)}")
                # Set default values if rating calculation fails
                player_data.at[idx, 'overall_rating'] = 60.0
                player_data.at[idx, 'avg_game_rating'] = 60.0
                player_data.at[idx, 'best_game_rating'] = 75.0
                player_data.at[idx, 'worst_game_rating'] = 45.0
                player_data.at[idx, 'consistency_score'] = 70.0
                player_data.at[idx, 'rating_trend'] = 'Stable'
                player_data.at[idx, 'clutch_rating'] = 60.0
                player_data.at[idx, 'injury_impact'] = 0.0
        
        print(f"Completed rating calculations for {len(player_data)} players")
        return player_data
    
    def get_game_data(self, player_id: str, season: int = 2024) -> Optional[pd.DataFrame]:
        """Get game-by-game data for a specific player from Tank01 API"""
        
        try:
            stats_url = f"{self.base_url}/getNFLPlayerStats"
            params = {'playerID': player_id, 'season': str(season)}
            
            response = requests.get(stats_url, headers=self.headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                game_log = data.get('body', {}).get('gameLog', [])
                
                if game_log:
                    return pd.DataFrame(game_log)
                    
        except Exception as e:
            print(f"Error fetching game data for player {player_id}: {str(e)}")
        
        return None
    
    def get_team_roster(self, team_code: str) -> Optional[pd.DataFrame]:
        """Get roster data for a specific team from Tank01 API"""
        
        try:
            # First get team ID from team abbreviation
            teams_url = f"{self.base_url}/getNFLTeams"
            teams_response = requests.get(teams_url, headers=self.headers, timeout=10)
            
            if teams_response.status_code != 200:
                return None
                
            teams_data = teams_response.json()
            team_id = None
            
            for team in teams_data.get('body', []):
                if team.get('teamAbv') == team_code:
                    team_id = team.get('teamID')
                    break
            
            if not team_id:
                return None
                
            # Get roster for the team
            roster_url = f"{self.base_url}/getNFLTeamRoster"
            roster_params = {'teamID': team_id}
            
            roster_response = requests.get(
                roster_url,
                headers=self.headers,
                params=roster_params,
                timeout=10
            )
            
            if roster_response.status_code == 200:
                roster_data = roster_response.json()
                roster = roster_data.get('body', {}).get('roster', [])
                return pd.DataFrame(roster)
                
        except Exception as e:
            print(f"Error fetching roster for team {team_code}: {str(e)}")
        
        return None
    
    def validate_api_connection(self) -> Dict[str, bool]:
        """Test Tank01 API connection"""
        
        status = {'tank01_api': False}
        
        try:
            test_url = f"{self.base_url}/getNFLTeams"
            response = requests.get(test_url, headers=self.headers, timeout=10)
            status['tank01_api'] = response.status_code == 200
        except Exception:
            status['tank01_api'] = False
        
        return status
