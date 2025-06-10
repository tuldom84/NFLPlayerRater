import numpy as np
from typing import Dict, List, Tuple

class PositionAlgorithms:
    """Position-specific algorithms for NFL player ratings"""
    
    def __init__(self):
        self.position_weights = self._initialize_position_weights()
        self.base_ratings = self._initialize_base_ratings()
    
    def _initialize_position_weights(self) -> Dict[str, Dict[str, float]]:
        """Initialize position-specific stat weights"""
        
        return {
            'QB': {
                'passing_yards': 0.25,
                'completion_pct': 0.20,
                'touchdowns': 0.20,
                'interceptions': -0.15,
                'passer_rating': 0.15,
                'rushing_yards': 0.05,
                'fumbles': -0.10,
                'clutch_performance': 0.20
            },
            'RB': {
                'rushing_yards': 0.30,
                'yards_per_carry': 0.25,
                'rushing_tds': 0.20,
                'receiving_yards': 0.10,
                'receiving_tds': 0.05,
                'fumbles': -0.15,
                'broken_tackles': 0.15,
                'red_zone_efficiency': 0.10
            },
            'WR': {
                'receiving_yards': 0.30,
                'receptions': 0.20,
                'receiving_tds': 0.25,
                'yards_per_reception': 0.15,
                'catch_percentage': 0.15,
                'drops': -0.10,
                'yards_after_catch': 0.10,
                'red_zone_targets': 0.05
            },
            'TE': {
                'receiving_yards': 0.25,
                'receptions': 0.20,
                'receiving_tds': 0.20,
                'blocking_grade': 0.15,
                'catch_percentage': 0.10,
                'yards_per_reception': 0.10,
                'red_zone_efficiency': 0.10,
                'versatility': 0.10
            },
            'K': {
                'field_goal_pct': 0.40,
                'extra_point_pct': 0.20,
                'long_range_pct': 0.25,
                'clutch_kicks': 0.15,
                'distance_accuracy': 0.10
            },
            'DEF': {
                'tackles': 0.20,
                'sacks': 0.20,
                'interceptions': 0.15,
                'pass_breakups': 0.15,
                'forced_fumbles': 0.10,
                'fumble_recoveries': 0.05,
                'defensive_tds': 0.10,
                'tackle_efficiency': 0.15
            },
            'LB': {
                'tackles': 0.25,
                'sacks': 0.15,
                'interceptions': 0.10,
                'pass_breakups': 0.15,
                'forced_fumbles': 0.10,
                'run_stop_rate': 0.20,
                'coverage_grade': 0.15,
                'blitz_effectiveness': 0.10
            },
            'DB': {
                'interceptions': 0.25,
                'pass_breakups': 0.20,
                'tackles': 0.15,
                'coverage_grade': 0.20,
                'completion_pct_allowed': -0.15,
                'yards_per_target': -0.10,
                'touchdown_allowed': -0.10,
                'forced_fumbles': 0.05
            },
            'DL': {
                'sacks': 0.30,
                'tackles': 0.20,
                'tackles_for_loss': 0.15,
                'qb_pressures': 0.15,
                'run_stop_rate': 0.15,
                'forced_fumbles': 0.10,
                'pass_rush_grade': 0.15
            }
        }
    
    def _initialize_base_ratings(self) -> Dict[str, float]:
        """Initialize base rating ranges by position"""
        
        return {
            'QB': 72.0,   # Quarterbacks have wide range
            'RB': 68.0,   # Running backs
            'WR': 70.0,   # Wide receivers
            'TE': 66.0,   # Tight ends (fewer opportunities)
            'K': 65.0,    # Kickers (specialized role)
            'DEF': 69.0,  # General defense
            'LB': 68.0,   # Linebackers
            'DB': 67.0,   # Defensive backs
            'DL': 69.0,   # Defensive line
            'UNKNOWN': 60.0  # Default for unknown positions
        }
    
    def get_base_rating(self, position: str) -> float:
        """Get base rating for position"""
        return self.base_ratings.get(position, self.base_ratings['UNKNOWN'])
    
    def calculate_quarterback_rating(self, stats: Dict) -> float:
        """Calculate QB-specific rating"""
        
        base_score = 70.0
        weights = self.position_weights['QB']
        
        # Passing efficiency components
        completion_pct = stats.get('completion_pct', 65)
        passing_yards = stats.get('passing_yards', 250)
        touchdowns = stats.get('passing_tds', 1.5)
        interceptions = stats.get('interceptions', 0.8)
        
        # Calculate passer rating approximation
        passer_rating = self._calculate_passer_rating(completion_pct, passing_yards, touchdowns, interceptions)
        
        # Apply weights
        score = base_score
        score += (passer_rating - 85) * 0.3  # Passer rating impact
        score += (completion_pct - 65) * 0.4  # Completion percentage
        score += (passing_yards - 250) * 0.05  # Yards impact
        score += touchdowns * 8  # TD bonus
        score -= interceptions * 12  # INT penalty
        
        # Mobility factor for modern QBs
        rushing_yards = stats.get('rushing_yards', 10)
        score += rushing_yards * 0.1
        
        return max(0, min(100, score))
    
    def calculate_running_back_rating(self, stats: Dict) -> float:
        """Calculate RB-specific rating"""
        
        base_score = 65.0
        
        rushing_yards = stats.get('rushing_yards', 80)
        carries = stats.get('carries', 18)
        rushing_tds = stats.get('rushing_tds', 0.6)
        fumbles = stats.get('fumbles', 0.1)
        
        # Yards per carry calculation
        ypc = rushing_yards / max(carries, 1)
        
        score = base_score
        score += (rushing_yards - 80) * 0.15
        score += (ypc - 4.0) * 10
        score += rushing_tds * 12
        score -= fumbles * 15
        
        # Receiving component
        receiving_yards = stats.get('receiving_yards', 20)
        receptions = stats.get('receptions', 2)
        score += receiving_yards * 0.1
        score += receptions * 2
        
        return max(0, min(100, score))
    
    def calculate_receiver_rating(self, stats: Dict) -> float:
        """Calculate WR/TE-specific rating"""
        
        base_score = 67.0
        
        receiving_yards = stats.get('receiving_yards', 60)
        receptions = stats.get('receptions', 4)
        targets = stats.get('targets', 7)
        receiving_tds = stats.get('receiving_tds', 0.4)
        drops = stats.get('drops', 0.2)
        
        # Catch percentage
        catch_pct = (receptions / max(targets, 1)) * 100
        
        score = base_score
        score += (receiving_yards - 60) * 0.2
        score += receptions * 2
        score += receiving_tds * 15
        score += (catch_pct - 65) * 0.3
        score -= drops * 8
        
        # Yards after catch bonus
        yac = stats.get('yards_after_catch', 15)
        score += yac * 0.1
        
        return max(0, min(100, score))
    
    def calculate_kicker_rating(self, stats: Dict) -> float:
        """Calculate K-specific rating"""
        
        base_score = 70.0
        
        fg_made = stats.get('fg_made', 1.5)
        fg_attempts = stats.get('fg_attempts', 2)
        xp_made = stats.get('xp_made', 2)
        xp_attempts = stats.get('xp_attempts', 2)
        
        # Field goal percentage
        fg_pct = (fg_made / max(fg_attempts, 1)) * 100 if fg_attempts > 0 else 80
        xp_pct = (xp_made / max(xp_attempts, 1)) * 100 if xp_attempts > 0 else 95
        
        score = base_score
        score += (fg_pct - 80) * 0.5
        score += (xp_pct - 95) * 0.3
        
        # Distance factors
        long_fg = stats.get('longest_fg', 45)
        if long_fg >= 50:
            score += 5
        elif long_fg >= 55:
            score += 10
        
        return max(0, min(100, score))
    
    def calculate_defense_rating(self, stats: Dict) -> float:
        """Calculate defensive player rating"""
        
        base_score = 66.0
        
        tackles = stats.get('tackles', 6)
        assists = stats.get('tackle_assists', 2)
        sacks = stats.get('sacks', 0.3)
        interceptions = stats.get('interceptions', 0.1)
        pass_breakups = stats.get('pass_breakups', 0.4)
        forced_fumbles = stats.get('forced_fumbles', 0.1)
        
        total_tackles = tackles + (assists * 0.5)
        
        score = base_score
        score += total_tackles * 1.5
        score += sacks * 8
        score += interceptions * 15
        score += pass_breakups * 5
        score += forced_fumbles * 10
        
        # Missed tackle penalty
        missed_tackles = stats.get('missed_tackles', 1)
        score -= missed_tackles * 3
        
        return max(0, min(100, score))
    
    def get_game_adjustment(self, position: str, game_number: int) -> float:
        """Get position-specific game adjustments"""
        
        adjustments = {
            'QB': self._qb_game_adjustment(game_number),
            'RB': self._rb_game_adjustment(game_number),
            'WR': self._wr_game_adjustment(game_number),
            'TE': self._te_game_adjustment(game_number),
            'K': self._k_game_adjustment(game_number),
            'DEF': self._def_game_adjustment(game_number),
            'LB': self._def_game_adjustment(game_number),
            'DB': self._def_game_adjustment(game_number),
            'DL': self._def_game_adjustment(game_number)
        }
        
        return adjustments.get(position, 0.0)
    
    def _qb_game_adjustment(self, game_number: int) -> float:
        """QB-specific game adjustments"""
        # QBs often start season slower, improve mid-season
        if game_number <= 4:
            return -2.0  # Early season adjustment period
        elif game_number <= 12:
            return 1.0   # Peak performance period
        else:
            return -0.5  # Late season fatigue
    
    def _rb_game_adjustment(self, game_number: int) -> float:
        """RB-specific game adjustments"""
        # RBs face wear and tear as season progresses
        if game_number <= 8:
            return 0.5   # Fresh legs
        elif game_number <= 14:
            return 0.0   # Steady state
        else:
            return -2.0  # Wear and tear
    
    def _wr_game_adjustment(self, game_number: int) -> float:
        """WR-specific game adjustments"""
        # WRs depend on QB chemistry development
        if game_number <= 6:
            return -1.0  # Building chemistry
        else:
            return 1.0   # Chemistry established
    
    def _te_game_adjustment(self, game_number: int) -> float:
        """TE-specific game adjustments"""
        # TEs often used more in second half of season
        if game_number <= 8:
            return -0.5
        else:
            return 1.0
    
    def _k_game_adjustment(self, game_number: int) -> float:
        """Kicker-specific game adjustments"""
        # Weather becomes factor later in season
        if game_number >= 12:
            return -1.0  # Cold weather impact
        return 0.0
    
    def _def_game_adjustment(self, game_number: int) -> float:
        """Defense-specific game adjustments"""
        # Defense can improve with experience
        if game_number <= 4:
            return -1.0  # Learning system
        elif game_number <= 12:
            return 1.0   # System mastered
        else:
            return 0.0   # Steady state
    
    def _calculate_passer_rating(self, comp_pct: float, yards: float, tds: float, ints: float) -> float:
        """Calculate simplified passer rating"""
        
        # Simplified NFL passer rating calculation
        a = max(0, min(2.375, (comp_pct - 30) / 20))
        b = max(0, min(2.375, (yards - 150) / 40))
        c = max(0, min(2.375, tds / 0.05))
        d = max(0, min(2.375, 2.375 - (ints / 0.04)))
        
        rating = ((a + b + c + d) / 6) * 100
        return max(0, min(158.3, rating))
    
    def get_position_specific_stats(self, position: str) -> List[str]:
        """Get list of relevant stats for position"""
        
        stat_categories = {
            'QB': ['passing_yards', 'completion_pct', 'passing_tds', 'interceptions', 'passer_rating', 'rushing_yards'],
            'RB': ['rushing_yards', 'yards_per_carry', 'rushing_tds', 'receiving_yards', 'fumbles'],
            'WR': ['receiving_yards', 'receptions', 'receiving_tds', 'catch_percentage', 'yards_after_catch'],
            'TE': ['receiving_yards', 'receptions', 'receiving_tds', 'blocking_grade', 'catch_percentage'],
            'K': ['field_goal_pct', 'extra_point_pct', 'longest_fg', 'fg_made', 'xp_made'],
            'DEF': ['tackles', 'sacks', 'interceptions', 'pass_breakups', 'forced_fumbles'],
            'LB': ['tackles', 'sacks', 'interceptions', 'pass_breakups', 'coverage_grade'],
            'DB': ['interceptions', 'pass_breakups', 'tackles', 'coverage_grade', 'completion_pct_allowed'],
            'DL': ['sacks', 'tackles', 'tackles_for_loss', 'qb_pressures', 'run_stop_rate']
        }
        
        return stat_categories.get(position, ['tackles', 'assists'])
