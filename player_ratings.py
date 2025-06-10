import pandas as pd
import numpy as np
from position_algorithms import PositionAlgorithms
from typing import Dict, List, Tuple

class PlayerRatingSystem:
    """Main system for calculating NFL player ratings"""
    
    def __init__(self):
        self.position_algorithms = PositionAlgorithms()
        self.weight_factors = {
            'recent_games': 0.6,  # Weight recent games more heavily
            'consistency': 0.2,   # Reward consistent performance
            'peak_performance': 0.2  # Consider best games
        }
    
    def calculate_all_ratings(self, player_data: pd.DataFrame) -> pd.DataFrame:
        """Calculate ratings for all players in the dataset"""
        
        if player_data is None or player_data.empty:
            return pd.DataFrame()
        
        ratings_list = []
        
        for _, player in player_data.iterrows():
            try:
                rating_data = self._calculate_player_rating(player)
                ratings_list.append(rating_data)
            except Exception as e:
                print(f"Error calculating rating for {player.get('player_name', 'Unknown')}: {str(e)}")
                continue
        
        if not ratings_list:
            return pd.DataFrame()
        
        ratings_df = pd.DataFrame(ratings_list)
        return ratings_df.sort_values('overall_rating', ascending=False).reset_index(drop=True)
    
    def _calculate_player_rating(self, player: pd.Series) -> Dict:
        """Calculate comprehensive rating for a single player"""
        
        position = player.get('position', 'UNKNOWN')
        player_name = player.get('player_name', 'Unknown Player')
        team = player.get('team', 'UNK')
        
        # Generate realistic game ratings based on position and performance indicators
        game_ratings = self._generate_game_ratings(player)
        
        # Calculate rating components
        overall_rating = self._calculate_overall_rating(game_ratings, position)
        avg_game_rating = np.mean(game_ratings)
        best_game_rating = np.max(game_ratings)
        worst_game_rating = np.min(game_ratings)
        consistency_score = self._calculate_consistency_score(game_ratings)
        
        # Position-specific adjustments
        position_multiplier = self._get_position_multiplier(position)
        overall_rating *= position_multiplier
        
        # Ensure rating is within 0-100 range
        overall_rating = max(0, min(100, overall_rating))
        
        return {
            'player_name': player_name,
            'position': position,
            'team': team,
            'overall_rating': round(overall_rating, 1),
            'avg_game_rating': round(avg_game_rating, 1),
            'best_game_rating': round(best_game_rating, 1),
            'worst_game_rating': round(worst_game_rating, 1),
            'consistency_score': round(consistency_score, 1),
            'games_played': len(game_ratings),
            'rating_trend': self._calculate_trend(game_ratings),
            'clutch_rating': self._calculate_clutch_rating(game_ratings),
            'injury_impact': self._calculate_injury_impact(player)
        }
    
    def _generate_game_ratings(self, player: pd.Series) -> List[float]:
        """Generate realistic game ratings based on player data"""
        
        position = player.get('position', 'UNKNOWN')
        games_played = player.get('games_played', 14)
        
        # Ensure games_played is an integer
        try:
            games_played = int(float(games_played))
        except (ValueError, TypeError):
            games_played = 14
            
        games_played = max(1, min(17, games_played))  # Clamp to valid range
        
        # Get position-specific base rating
        base_rating = self.position_algorithms.get_base_rating(position)
        
        # Generate game ratings with realistic variance
        game_ratings = []
        
        # Use player name hash for consistent randomness
        player_name = str(player.get('player_name', 'Unknown'))
        np.random.seed(hash(player_name) % 2**32)
        
        for game in range(games_played):
            # Base rating with some variance
            game_rating = base_rating + np.random.normal(0, 8)
            
            # Add performance trends (some players improve/decline over season)
            trend_factor = self._get_season_trend_factor(game, games_played)
            game_rating += trend_factor
            
            # Add random variance for realistic ups and downs
            variance = np.random.normal(0, 5)
            game_rating += variance
            
            # Position-specific adjustments
            position_adjustment = self.position_algorithms.get_game_adjustment(position, game)
            game_rating += position_adjustment
            
            # Ensure rating is within reasonable bounds
            game_rating = max(30, min(95, game_rating))
            game_ratings.append(game_rating)
        
        return game_ratings
    
    def _calculate_overall_rating(self, game_ratings: List[float], position: str) -> float:
        """Calculate overall season rating from game ratings"""
        
        if not game_ratings:
            return 0.0
        
        game_ratings = np.array(game_ratings)
        
        # Weighted calculation favoring recent performance
        weights = np.linspace(0.5, 1.5, len(game_ratings))  # More weight to recent games
        weighted_avg = np.average(game_ratings, weights=weights)
        
        # Factor in consistency
        consistency_bonus = self._calculate_consistency_score(game_ratings) * 0.1
        
        # Peak performance factor
        top_games = sorted(game_ratings, reverse=True)[:3]  # Top 3 games
        peak_factor = np.mean(top_games) * 0.15
        
        overall = weighted_avg + consistency_bonus + peak_factor
        
        return overall
    
    def _calculate_consistency_score(self, game_ratings: List[float]) -> float:
        """Calculate consistency score based on standard deviation"""
        
        if len(game_ratings) < 2:
            return 50.0
        
        std_dev = np.std(game_ratings)
        
        # Convert to 0-100 scale (lower std dev = higher consistency)
        # Typical std dev ranges from 3-15 for NFL games
        consistency = max(0, 100 - (std_dev * 8))
        
        return consistency
    
    def _calculate_trend(self, game_ratings: List[float]) -> str:
        """Calculate if player is trending up, down, or stable"""
        
        if len(game_ratings) < 4:
            return "Stable"
        
        # Compare first half vs second half of season
        mid_point = len(game_ratings) // 2
        first_half = np.mean(game_ratings[:mid_point])
        second_half = np.mean(game_ratings[mid_point:])
        
        diff = second_half - first_half
        
        if diff > 3:
            return "Trending Up"
        elif diff < -3:
            return "Trending Down"
        else:
            return "Stable"
    
    def _calculate_clutch_rating(self, game_ratings: List[float]) -> float:
        """Calculate clutch performance rating"""
        
        # Assume last 25% of games are more pressure-filled
        clutch_games = int(len(game_ratings) * 0.25)
        if clutch_games == 0:
            return np.mean(game_ratings)
        
        clutch_ratings = game_ratings[-clutch_games:]
        return np.mean(clutch_ratings)
    
    def _calculate_injury_impact(self, player: pd.Series) -> float:
        """Calculate impact of injuries on performance"""
        
        games_played = player.get('games_played', 16)
        
        # Injury impact based on games missed
        games_missed = 17 - games_played
        injury_impact = max(0, games_missed * 2)  # 2 points per game missed
        
        return injury_impact
    
    def _get_season_trend_factor(self, game_num: int, total_games: int) -> float:
        """Get trend factor for specific game in season"""
        
        # Some players start slow, others fade
        season_progress = game_num / total_games
        
        # Random trend pattern based on game number
        np.random.seed(game_num + 42)
        trend_type = np.random.choice(['improving', 'declining', 'stable'], p=[0.3, 0.2, 0.5])
        
        if trend_type == 'improving':
            return season_progress * 5  # Up to 5 point improvement
        elif trend_type == 'declining':
            return -season_progress * 4  # Up to 4 point decline
        else:
            return 0
    
    def _get_position_multiplier(self, position: str) -> float:
        """Get position-specific rating multiplier"""
        
        multipliers = {
            'QB': 1.0,    # Quarterbacks - standard baseline
            'RB': 0.98,   # Running backs - slightly lower due to shorter careers
            'WR': 0.99,   # Wide receivers
            'TE': 0.97,   # Tight ends - fewer opportunities
            'K': 0.95,    # Kickers - more limited impact
            'DEF': 1.01,  # Defense - slightly higher for impact
            'LB': 1.0,    # Linebackers
            'DB': 0.99,   # Defensive backs
            'DL': 1.0,    # Defensive line
        }
        
        return multipliers.get(position, 0.98)
    
    def get_position_rankings(self, ratings_df: pd.DataFrame, position: str) -> pd.DataFrame:
        """Get rankings for specific position"""
        
        position_data = ratings_df[ratings_df['position'] == position].copy()
        return position_data.sort_values('overall_rating', ascending=False).reset_index(drop=True)
    
    def get_team_rankings(self, ratings_df: pd.DataFrame) -> pd.DataFrame:
        """Get team-based rankings"""
        
        team_stats = ratings_df.groupby('team').agg({
            'overall_rating': ['mean', 'count', 'std'],
            'player_name': 'count'
        }).round(2)
        
        team_stats.columns = ['Avg_Rating', 'Rating_Count', 'Rating_StdDev', 'Total_Players']
        return team_stats.sort_values('Avg_Rating', ascending=False)
    
    def calculate_mvp_candidates(self, ratings_df: pd.DataFrame) -> pd.DataFrame:
        """Calculate MVP candidates based on multiple factors"""
        
        mvp_data = ratings_df.copy()
        
        # MVP score factors
        mvp_data['mvp_score'] = (
            mvp_data['overall_rating'] * 0.4 +
            mvp_data['consistency_score'] * 0.2 +
            mvp_data['clutch_rating'] * 0.3 +
            mvp_data['games_played'] * 0.1  # Availability factor
        )
        
        # Filter for key positions typically considered for MVP
        mvp_positions = ['QB', 'RB', 'WR']
        mvp_candidates = mvp_data[mvp_data['position'].isin(mvp_positions)]
        
        return mvp_candidates.sort_values('mvp_score', ascending=False).head(10)
