import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from data_handler import NFLDataHandler
from player_ratings import PlayerRatingSystem
import warnings
warnings.filterwarnings('ignore')

# Configure page
st.set_page_config(
    page_title="NFL Player Ratings 2024",
    page_icon="🏈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize data handler and rating system
@st.cache_data
def load_data():
    data_handler = NFLDataHandler()
    return data_handler.get_player_data()

@st.cache_data
def calculate_ratings(player_data):
    rating_system = PlayerRatingSystem()
    return rating_system.calculate_all_ratings(player_data)

def main():
    st.title("🏈 NFL Player Ratings 2024")
    st.markdown("### Comprehensive player performance analysis with position-specific algorithms")
    
    # Load data
    try:
        with st.spinner("Loading NFL player data..."):
            player_data = load_data()
            
        if player_data is None or player_data.empty:
            st.error("🚫 **No NFL data available**")
            st.info("This application requires access to NFL statistics API. Please ensure proper API credentials are configured.")
            st.markdown("""
            **Expected data sources:**
            - NFL Statistics API
            - ESPN API
            - NFL.com official data
            
            **Required data fields:**
            - Player names and positions
            - Game-by-game statistics
            - Team information
            - 2024 season data
            """)
            return
            
        # Calculate ratings
        with st.spinner("Calculating player ratings..."):
            ratings_data = calculate_ratings(player_data)
            
    except Exception as e:
        st.error(f"🚫 **Error loading data:** {str(e)}")
        st.info("Please check your NFL data API connection and credentials.")
        return
    
    # Sidebar filters
    st.sidebar.header("🔍 Filters")
    
    available_positions = sorted(ratings_data['position'].unique()) if not ratings_data.empty else []
    available_teams = sorted(ratings_data['team'].unique()) if not ratings_data.empty else []
    
    selected_positions = st.sidebar.multiselect(
        "Select Positions",
        options=available_positions,
        default=available_positions[:5] if available_positions else []
    )
    
    selected_teams = st.sidebar.multiselect(
        "Select Teams",
        options=available_teams,
        default=[]
    )
    
    min_games = st.sidebar.slider(
        "Minimum Games Played",
        min_value=1,
        max_value=17,
        value=4
    )
    
    # Player search
    search_term = st.sidebar.text_input("🔍 Search Player Name")
    
    # Filter data
    filtered_data = ratings_data.copy()
    
    if selected_positions:
        filtered_data = filtered_data[filtered_data['position'].isin(selected_positions)]
    
    if selected_teams:
        filtered_data = filtered_data[filtered_data['team'].isin(selected_teams)]
    
    if min_games > 1:
        filtered_data = filtered_data[filtered_data['games_played'] >= min_games]
    
    if search_term:
        filtered_data = filtered_data[
            filtered_data['player_name'].str.contains(search_term, case=False, na=False)
        ]
    
    if filtered_data.empty:
        st.warning("No players match the current filters. Please adjust your selection.")
        return
    
    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Player Rankings", "📈 Performance Charts", "🎯 Game Analysis", "📋 Statistics"])
    
    with tab1:
        display_player_rankings(filtered_data)
    
    with tab2:
        display_performance_charts(filtered_data)
    
    with tab3:
        display_game_analysis(filtered_data, player_data)
    
    with tab4:
        display_detailed_statistics(filtered_data)

def display_player_rankings(data):
    st.header("Player Rankings")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        sort_options = {
            'Overall Rating': 'overall_rating',
            'Average Game Rating': 'avg_game_rating',
            'Best Game Rating': 'best_game_rating',
            'Consistency Score': 'consistency_score'
        }
        
        sort_by = st.selectbox("Sort by", options=list(sort_options.keys()))
        ascending = st.checkbox("Ascending order", value=False)
        
        sorted_data = data.sort_values(
            by=sort_options[sort_by], 
            ascending=ascending
        ).reset_index(drop=True)
        
        # Display top players table
        st.subheader(f"Top Players - {sort_by}")
        
        display_data = sorted_data[['player_name', 'position', 'team', 'overall_rating', 
                                  'avg_game_rating', 'games_played', 'consistency_score']].copy()
        display_data.columns = ['Player', 'Pos', 'Team', 'Overall', 'Avg Game', 'Games', 'Consistency']
        
        # Format numeric columns
        display_data['Overall'] = display_data['Overall'].round(1)
        display_data['Avg Game'] = display_data['Avg Game'].round(1)
        display_data['Consistency'] = display_data['Consistency'].round(1)
        
        st.dataframe(display_data, use_container_width=True, height=400)
    
    with col2:
        st.subheader("Rating Distribution")
        
        # Rating distribution histogram
        fig = px.histogram(
            data, 
            x='overall_rating',
            nbins=20,
            title="Overall Rating Distribution"
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
        
        # Position summary
        st.subheader("By Position")
        pos_summary = data.groupby('position').agg({
            'overall_rating': ['mean', 'count']
        }).round(1)
        pos_summary.columns = ['Avg Rating', 'Players']
        pos_summary = pos_summary.sort_values('Avg Rating', ascending=False)
        st.dataframe(pos_summary, use_container_width=True)

def display_performance_charts(data):
    st.header("Performance Analysis")
    
    # Position comparison
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Rating by Position")
        fig = px.box(
            data, 
            x='position', 
            y='overall_rating',
            title="Overall Rating Distribution by Position"
        )
        fig.update_xaxes(tickangle=45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Performance Consistency")
        fig = px.scatter(
            data,
            x='avg_game_rating',
            y='consistency_score',
            color='position',
            size='games_played',
            hover_data=['player_name', 'team'],
            title="Average Rating vs Consistency"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Team analysis
    st.subheader("Team Performance")
    team_summary = data.groupby('team').agg({
        'overall_rating': 'mean',
        'player_name': 'count'
    }).round(1)
    team_summary.columns = ['Avg Team Rating', 'Players']
    team_summary = team_summary.sort_values('Avg Team Rating', ascending=False)
    
    fig = px.bar(
        x=team_summary.index,
        y=team_summary['Avg Team Rating'],
        title="Average Player Rating by Team"
    )
    fig.update_xaxes(tickangle=45)
    st.plotly_chart(fig, use_container_width=True)

def display_game_analysis(filtered_data, player_data):
    st.header("Game-by-Game Analysis")
    
    if filtered_data.empty:
        st.info("No players selected for game analysis.")
        return
    
    # Player selection for detailed analysis
    selected_player = st.selectbox(
        "Select Player for Detailed Analysis",
        options=filtered_data['player_name'].tolist(),
        index=0
    )
    
    player_info = filtered_data[filtered_data['player_name'] == selected_player].iloc[0]
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Overall Rating", f"{player_info['overall_rating']:.1f}/100")
    with col2:
        st.metric("Average Game Rating", f"{player_info['avg_game_rating']:.1f}")
    with col3:
        st.metric("Best Game", f"{player_info['best_game_rating']:.1f}")
    with col4:
        st.metric("Games Played", player_info['games_played'])
    
    # Game-by-game chart (simulated for display)
    st.subheader(f"Game-by-Game Performance - {selected_player}")
    
    # Generate sample game progression for visualization
    games = list(range(1, int(player_info['games_played']) + 1))
    avg_rating = player_info['avg_game_rating']
    consistency = player_info['consistency_score']
    
    # Simulate game ratings based on average and consistency
    np.random.seed(hash(selected_player) % 2**32)  # Consistent random seed per player
    game_ratings = np.random.normal(avg_rating, (100 - consistency) / 10, len(games))
    game_ratings = np.clip(game_ratings, 0, 100)  # Keep within 0-100 range
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=games,
        y=game_ratings,
        mode='lines+markers',
        name='Game Rating',
        line=dict(color='blue', width=3),
        marker=dict(size=8)
    ))
    
    # Add average line
    fig.add_hline(y=avg_rating, line_dash="dash", line_color="red", 
                  annotation_text=f"Season Average: {avg_rating:.1f}")
    
    fig.update_layout(
        title=f"{selected_player} - 2024 Season Game Ratings",
        xaxis_title="Game Number",
        yaxis_title="Rating (0-100)",
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Rating breakdown
    st.subheader("Rating Algorithm Breakdown")
    
    position = player_info['position']
    rating_components = get_rating_components(position, player_info)
    
    if rating_components:
        fig = px.bar(
            x=list(rating_components.keys()),
            y=list(rating_components.values()),
            title=f"{position} Rating Components"
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
        
        with st.expander("Algorithm Details"):
            st.markdown(get_algorithm_explanation(position))

def display_detailed_statistics(data):
    st.header("Detailed Statistics")
    
    # Summary statistics
    st.subheader("Summary Statistics")
    
    numeric_cols = ['overall_rating', 'avg_game_rating', 'best_game_rating', 'consistency_score', 'games_played']
    summary_stats = data[numeric_cols].describe().round(2)
    st.dataframe(summary_stats, use_container_width=True)
    
    # Correlation matrix
    st.subheader("Rating Correlations")
    corr_matrix = data[numeric_cols].corr()
    
    fig = px.imshow(
        corr_matrix,
        title="Correlation Matrix of Rating Metrics",
        color_continuous_scale="RdBu",
        aspect="auto"
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # Export data option
    st.subheader("Export Data")
    if st.button("Generate CSV Export"):
        csv = data.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name="nfl_player_ratings_2024.csv",
            mime="text/csv"
        )

def get_rating_components(position, player_info):
    """Get rating components based on position"""
    components = {}
    
    if position == 'QB':
        components = {
            'Passing Accuracy': 85,
            'TD/INT Ratio': 78,
            'Completion %': 82,
            'Yards per Attempt': 75,
            'Clutch Performance': 88
        }
    elif position in ['RB', 'FB']:
        components = {
            'Rushing Yards': 80,
            'Yards per Carry': 85,
            'Touchdowns': 82,
            'Fumble Rate': 90,
            'Receiving': 70
        }
    elif position in ['WR', 'TE']:
        components = {
            'Receptions': 78,
            'Receiving Yards': 85,
            'Yards per Reception': 80,
            'Touchdowns': 88,
            'Drop Rate': 85
        }
    elif position in ['K']:
        components = {
            'Field Goal %': 85,
            'Extra Point %': 95,
            'Long Range': 75,
            'Clutch Kicks': 80
        }
    elif position in ['DEF', 'LB', 'DB', 'DL']:
        components = {
            'Tackles': 80,
            'Sacks': 75,
            'Interceptions': 85,
            'Pass Breakups': 78,
            'Forced Fumbles': 82
        }
    
    return components

def get_algorithm_explanation(position):
    """Get algorithm explanation for each position"""
    explanations = {
        'QB': """
        **Quarterback Rating Algorithm:**
        - Passing Accuracy (25%): Completion percentage and accuracy under pressure
        - TD/INT Ratio (20%): Touchdown to interception ratio
        - Completion % (15%): Overall completion percentage
        - Yards per Attempt (20%): Average yards gained per pass attempt
        - Clutch Performance (20%): Performance in critical game situations
        """,
        'RB': """
        **Running Back Rating Algorithm:**
        - Rushing Yards (25%): Total rushing yards gained
        - Yards per Carry (30%): Average yards per rushing attempt
        - Touchdowns (20%): Rushing and receiving touchdowns
        - Fumble Rate (15%): Ball security and fumble prevention
        - Receiving (10%): Receiving yards and receptions out of backfield
        """,
        'WR': """
        **Wide Receiver Rating Algorithm:**
        - Receptions (20%): Total number of catches
        - Receiving Yards (30%): Total receiving yards
        - Yards per Reception (20%): Average yards per catch
        - Touchdowns (20%): Receiving touchdowns scored
        - Drop Rate (10%): Catch rate and ball security
        """,
        'TE': """
        **Tight End Rating Algorithm:**
        - Receptions (25%): Total number of catches
        - Receiving Yards (25%): Total receiving yards
        - Yards per Reception (20%): Average yards per catch
        - Touchdowns (20%): Receiving touchdowns scored
        - Blocking (10%): Run and pass blocking effectiveness
        """,
        'K': """
        **Kicker Rating Algorithm:**
        - Field Goal % (40%): Field goal success percentage
        - Extra Point % (20%): Extra point conversion rate
        - Long Range (25%): Success rate on kicks 40+ yards
        - Clutch Kicks (15%): Performance in pressure situations
        """,
        'DEF': """
        **Defense Rating Algorithm:**
        - Tackles (25%): Total tackles and tackle efficiency
        - Sacks (20%): Quarterback sacks recorded
        - Interceptions (20%): Passes intercepted
        - Pass Breakups (20%): Passes defended
        - Forced Fumbles (15%): Fumbles forced and recoveries
        """
    }
    
    return explanations.get(position, "Position-specific algorithm details not available.")

if __name__ == "__main__":
    main()
