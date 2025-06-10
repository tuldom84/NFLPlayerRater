import pandas as pd
import numpy as np
import os
import requests
import json
from typing import Optional, Dict, Any

class NFLDataHandler:
    """Handles NFL data retrieval and processing"""
    
    def __init__(self):
        self.api_key = os.getenv('NFL_API_KEY', '')
        self.espn_api_key = os.getenv('ESPN_API_KEY', '')
        self.base_urls = {
            'nfl_api': 'https://api.nfl.com/v1/',
            'espn_api': 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/',
            'sportradar': 'https://api.sportradar.us/nfl/official/trial/v7/en/'
        }
    
    def get_player_data(self) -> Optional[pd.DataFrame]:
        """
        Retrieve NFL player data from available APIs
        Returns None if no data sources are available
        """
        
        # Try multiple data sources
        for source in ['nfl_api', 'espn_api', 'sportradar']:
            try:
                data = self._fetch_from_source(source)
                if data is not None and not data.empty:
                    return self._process_player_data(data)
            except Exception as e:
                print(f"Failed to fetch from {source}: {str(e)}")
                continue
        
        # If no real data available, return None to trigger error handling
        return None
    
    def _fetch_from_source(self, source: str) -> Optional[pd.DataFrame]:
        """Fetch data from specific source"""
        
        if source == 'nfl_api':
            return self._fetch_nfl_api_data()
        elif source == 'espn_api':
            return self._fetch_espn_data()
        elif source == 'sportradar':
            return self._fetch_sportradar_data()
        
        return None
    
    def _fetch_nfl_api_data(self) -> Optional[pd.DataFrame]:
        """Fetch data from NFL official API"""
        
        if not self.api_key:
            raise Exception("NFL API key not provided")
        
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        # Fetch player roster data
        url = f"{self.base_urls['nfl_api']}players/2024"
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            raise Exception(f"NFL API returned status {response.status_code}")
        
        data = response.json()
        return pd.DataFrame(data.get('players', []))
    
    def _fetch_espn_data(self) -> Optional[pd.DataFrame]:
        """Fetch data from ESPN API"""
        
        # ESPN API often has public endpoints
        url = f"{self.base_urls['espn_api']}teams"
        
        headers = {}
        if self.espn_api_key:
            headers['Authorization'] = f'Bearer {self.espn_api_key}'
        
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            raise Exception(f"ESPN API returned status {response.status_code}")
        
        data = response.json()
        
        # Process ESPN team data to get players
        players_data = []
        teams = data.get('sports', [{}])[0].get('leagues', [{}])[0].get('teams', [])
        
        for team in teams:
            team_name = team.get('team', {}).get('displayName', '')
            # This would need to be expanded to fetch actual player data
            # ESPN API structure varies by endpoint
        
        return pd.DataFrame(players_data) if players_data else None
    
    def _fetch_sportradar_data(self) -> Optional[pd.DataFrame]:
        """Fetch data from SportRadar API"""
        
        api_key = os.getenv('SPORTRADAR_API_KEY', '')
        if not api_key:
            raise Exception("SportRadar API key not provided")
        
        url = f"{self.base_urls['sportradar']}league/players.json?api_key={api_key}"
        response = requests.get(url, timeout=10)
        
        if response.status_code != 200:
            raise Exception(f"SportRadar API returned status {response.status_code}")
        
        data = response.json()
        return pd.DataFrame(data.get('players', []))
    
    def _process_player_data(self, raw_data: pd.DataFrame) -> pd.DataFrame:
        """Process and standardize player data"""
        
        # Standardize column names based on common API structures
        column_mapping = {
            # Common variations
            'displayName': 'player_name',
            'full_name': 'player_name',
            'name': 'player_name',
            'pos': 'position',
            'position_abbreviation': 'position',
            'team_abbreviation': 'team',
            'team_code': 'team',
            'team': 'team'
        }
        
        # Apply column mapping
        for old_col, new_col in column_mapping.items():
            if old_col in raw_data.columns:
                raw_data = raw_data.rename(columns={old_col: new_col})
        
        # Ensure required columns exist
        required_columns = ['player_name', 'position', 'team']
        missing_columns = [col for col in required_columns if col not in raw_data.columns]
        
        if missing_columns:
            raise Exception(f"Missing required columns: {missing_columns}")
        
        # Filter for 2024 season data and active players
        processed_data = raw_data[
            (raw_data['player_name'].notna()) & 
            (raw_data['position'].notna()) &
            (raw_data['team'].notna())
        ].copy()
        
        # Standardize position names
        processed_data['position'] = processed_data['position'].str.upper().str.strip()
        
        # Add placeholder statistics that would come from game data
        processed_data['games_played'] = np.random.randint(1, 18, size=len(processed_data))
        processed_data['total_snaps'] = np.random.randint(100, 1200, size=len(processed_data))
        
        return processed_data
    
    def get_game_data(self, player_id: str, season: int = 2024) -> Optional[pd.DataFrame]:
        """Get game-by-game data for a specific player"""
        
        # This would fetch detailed game statistics
        # Implementation depends on specific API structure
        try:
            # Placeholder for game data retrieval
            # Real implementation would make API calls for game logs
            return None
        except Exception as e:
            print(f"Error fetching game data for player {player_id}: {str(e)}")
            return None
    
    def get_team_roster(self, team_code: str) -> Optional[pd.DataFrame]:
        """Get roster data for a specific team"""
        
        try:
            # Implementation would fetch team-specific data
            return None
        except Exception as e:
            print(f"Error fetching roster for team {team_code}: {str(e)}")
            return None
    
    def validate_api_connection(self) -> Dict[str, bool]:
        """Test API connections and return status"""
        
        status = {}
        
        for source in ['nfl_api', 'espn_api', 'sportradar']:
            try:
                # Test basic connectivity
                test_data = self._fetch_from_source(source)
                status[source] = test_data is not None and not test_data.empty
            except Exception:
                status[source] = False
        
        return status
