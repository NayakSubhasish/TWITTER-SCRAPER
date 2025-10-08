"""
Interactive dashboard for real-time market intelligence visualization.
"""

import dash
from dash import dcc, html, Input, Output, callback
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import threading
import time

from ..utils.logger import logger, perf_logger
from ..utils.config import config
from .plot_generator import PlotGenerator


class MarketIntelligenceDashboard:
    """Interactive dashboard for market intelligence visualization."""
    
    def __init__(self, port: int = 8050, debug: bool = False):
        """Initialize dashboard."""
        self.port = port
        self.debug = debug
        self.app = dash.Dash(__name__)
        self.plot_generator = PlotGenerator()
        self.data_cache = {}
        self.update_interval = config.get('visualization.dashboard.auto_refresh', True)
        
        # Setup dashboard layout
        self._setup_layout()
        self._setup_callbacks()
    
    def _setup_layout(self):
        """Setup dashboard layout."""
        self.app.layout = html.Div([
            # Header
            html.Div([
                html.H1("Market Intelligence Dashboard", className="header-title"),
                html.Div([
                    html.Span("Last Updated: ", className="update-label"),
                    html.Span(id="last-updated", className="update-time")
                ], className="update-info")
            ], className="header"),
            
            # Control Panel
            html.Div([
                html.Div([
                    html.Label("Time Range:"),
                    dcc.Dropdown(
                        id="time-range-dropdown",
                        options=[
                            {"label": "Last Hour", "value": "1h"},
                            {"label": "Last 6 Hours", "value": "6h"},
                            {"label": "Last 24 Hours", "value": "24h"},
                            {"label": "Last Week", "value": "7d"}
                        ],
                        value="24h",
                        className="control-dropdown"
                    )
                ], className="control-item"),
                
                html.Div([
                    html.Label("Signal Type:"),
                    dcc.Dropdown(
                        id="signal-type-dropdown",
                        options=[
                            {"label": "All Signals", "value": "all"},
                            {"label": "Bullish", "value": "bullish"},
                            {"label": "Bearish", "value": "bearish"},
                            {"label": "Neutral", "value": "neutral"}
                        ],
                        value="all",
                        className="control-dropdown"
                    )
                ], className="control-item"),
                
                html.Div([
                    html.Label("Auto Refresh:"),
                    dcc.Checklist(
                        id="auto-refresh-checkbox",
                        options=[{"label": "Enable", "value": "enable"}],
                        value=["enable"] if self.update_interval else [],
                        className="control-checkbox"
                    )
                ], className="control-item")
            ], className="control-panel"),
            
            # Main Content
            html.Div([
                # Row 1: Key Metrics
                html.Div([
                    html.Div([
                        html.H3("Total Tweets", className="metric-title"),
                        html.H2(id="total-tweets", className="metric-value")
                    ], className="metric-card"),
                    
                    html.Div([
                        html.H3("Sentiment Score", className="metric-title"),
                        html.H2(id="sentiment-score", className="metric-value")
                    ], className="metric-card"),
                    
                    html.Div([
                        html.H3("Signal Strength", className="metric-title"),
                        html.H2(id="signal-strength", className="metric-value")
                    ], className="metric-card"),
                    
                    html.Div([
                        html.H3("Market Relevance", className="metric-title"),
                        html.H2(id="market-relevance", className="metric-value")
                    ], className="metric-card")
                ], className="metrics-row"),
                
                # Row 2: Main Charts
                html.Div([
                    html.Div([
                        dcc.Graph(id="sentiment-timeline", className="main-chart")
                    ], className="chart-container"),
                    
                    html.Div([
                        dcc.Graph(id="signal-distribution", className="main-chart")
                    ], className="chart-container")
                ], className="charts-row"),
                
                # Row 3: Analysis Charts
                html.Div([
                    html.Div([
                        dcc.Graph(id="market-heatmap", className="analysis-chart")
                    ], className="chart-container"),
                    
                    html.Div([
                        dcc.Graph(id="engagement-analysis", className="analysis-chart")
                    ], className="chart-container")
                ], className="analysis-row"),
                
                # Row 4: Trading Signals
                html.Div([
                    html.Div([
                        dcc.Graph(id="trading-signals", className="trading-chart")
                    ], className="chart-container-full")
                ], className="trading-row")
            ], className="main-content"),
            
            # Auto-refresh interval
            dcc.Interval(
                id="interval-component",
                interval=300*1000,  # 5 minutes
                n_intervals=0
            ),
            
            # Store for data
            dcc.Store(id="data-store")
        ], className="dashboard-container")
    
    def _setup_callbacks(self):
        """Setup dashboard callbacks."""
        
        @self.app.callback(
            [Output("data-store", "data"),
             Output("last-updated", "children")],
            [Input("interval-component", "n_intervals"),
             Input("time-range-dropdown", "value"),
             Input("signal-type-dropdown", "value")]
        )
        def update_data(n_intervals, time_range, signal_type):
            """Update data based on filters."""
            try:
                # Load data based on filters
                data = self._load_filtered_data(time_range, signal_type)
                
                # Update cache
                self.data_cache = data
                
                # Update timestamp
                last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                return data, last_updated
                
            except Exception as e:
                logger.error(f"Error updating data: {e}")
                return {}, datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        @self.app.callback(
            [Output("total-tweets", "children"),
             Output("sentiment-score", "children"),
             Output("signal-strength", "children"),
             Output("market-relevance", "children")],
            [Input("data-store", "data")]
        )
        def update_metrics(data):
            """Update key metrics."""
            if not data or 'analysis_df' not in data:
                return "0", "0.00", "0.00", "0.00"
            
            analysis_df = pd.DataFrame(data['analysis_df'])
            
            # Calculate metrics
            total_tweets = len(analysis_df)
            
            sentiment_score = analysis_df['combined_sentiment'].mean() if 'combined_sentiment' in analysis_df.columns else 0
            sentiment_score = f"{sentiment_score:.2f}"
            
            signal_strength = analysis_df['signal_strength'].mean() if 'signal_strength' in analysis_df.columns else 0
            signal_strength = f"{signal_strength:.2f}"
            
            market_relevance = analysis_df['market_relevance_score'].mean() if 'market_relevance_score' in analysis_df.columns else 0
            market_relevance = f"{market_relevance:.2f}"
            
            return str(total_tweets), sentiment_score, signal_strength, market_relevance
        
        @self.app.callback(
            Output("sentiment-timeline", "figure"),
            [Input("data-store", "data")]
        )
        def update_sentiment_timeline(data):
            """Update sentiment timeline chart."""
            if not data or 'analysis_df' not in data:
                return go.Figure()
            
            analysis_df = pd.DataFrame(data['analysis_df'])
            return self.plot_generator.create_sentiment_timeline(analysis_df)
        
        @self.app.callback(
            Output("signal-distribution", "figure"),
            [Input("data-store", "data")]
        )
        def update_signal_distribution(data):
            """Update signal distribution chart."""
            if not data or 'signals_df' not in data:
                return go.Figure()
            
            signals_df = pd.DataFrame(data['signals_df'])
            return self.plot_generator.create_signal_distribution(signals_df)
        
        @self.app.callback(
            Output("market-heatmap", "figure"),
            [Input("data-store", "data")]
        )
        def update_market_heatmap(data):
            """Update market heatmap."""
            if not data or 'analysis_df' not in data:
                return go.Figure()
            
            analysis_df = pd.DataFrame(data['analysis_df'])
            return self.plot_generator.create_market_analysis_heatmap(analysis_df)
        
        @self.app.callback(
            Output("engagement-analysis", "figure"),
            [Input("data-store", "data")]
        )
        def update_engagement_analysis(data):
            """Update engagement analysis chart."""
            if not data or 'analysis_df' not in data:
                return go.Figure()
            
            analysis_df = pd.DataFrame(data['analysis_df'])
            return self.plot_generator.create_engagement_analysis(analysis_df)
        
        @self.app.callback(
            Output("trading-signals", "figure"),
            [Input("data-store", "data")]
        )
        def update_trading_signals(data):
            """Update trading signals chart."""
            if not data or 'signals_df' not in data:
                return go.Figure()
            
            signals_df = pd.DataFrame(data['signals_df'])
            return self.plot_generator.create_trading_signals_plot(signals_df)
    
    def _load_filtered_data(self, time_range: str, signal_type: str) -> Dict[str, Any]:
        """Load and filter data based on parameters."""
        # This would typically load from your data storage
        # For now, return empty data structure
        return {
            'analysis_df': [],
            'signals_df': [],
            'time_range': time_range,
            'signal_type': signal_type
        }
    
    def update_data_source(self, analysis_df: pd.DataFrame, signals_df: pd.DataFrame):
        """Update data source for dashboard."""
        self.data_cache = {
            'analysis_df': analysis_df.to_dict('records'),
            'signals_df': signals_df.to_dict('records')
        }
    
    def run(self, host: str = '127.0.0.1'):
        """Run the dashboard."""
        logger.info(f"Starting dashboard on {host}:{self.port}")
        
        # Add CSS styling
        self._add_css_styling()
        
        # Run the app
        self.app.run_server(host=host, port=self.port, debug=self.debug)
    
    def _add_css_styling(self):
        """Add CSS styling to dashboard."""
        self.app.index_string = '''
        <!DOCTYPE html>
        <html>
            <head>
                {%metas%}
                <title>{%title%}</title>
                {%favicon%}
                {%css%}
                <style>
                    .dashboard-container {
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        margin: 0;
                        padding: 20px;
                        background-color: #f5f5f5;
                    }
                    
                    .header {
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        color: white;
                        padding: 20px;
                        border-radius: 10px;
                        margin-bottom: 20px;
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                    }
                    
                    .header-title {
                        margin: 0;
                        font-size: 2.5em;
                        font-weight: 300;
                    }
                    
                    .update-info {
                        font-size: 0.9em;
                        opacity: 0.8;
                    }
                    
                    .control-panel {
                        background: white;
                        padding: 20px;
                        border-radius: 10px;
                        margin-bottom: 20px;
                        display: flex;
                        gap: 20px;
                        align-items: center;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    }
                    
                    .control-item {
                        display: flex;
                        flex-direction: column;
                        gap: 5px;
                    }
                    
                    .control-dropdown {
                        min-width: 150px;
                    }
                    
                    .metrics-row {
                        display: grid;
                        grid-template-columns: repeat(4, 1fr);
                        gap: 20px;
                        margin-bottom: 20px;
                    }
                    
                    .metric-card {
                        background: white;
                        padding: 20px;
                        border-radius: 10px;
                        text-align: center;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    }
                    
                    .metric-title {
                        margin: 0 0 10px 0;
                        color: #666;
                        font-size: 0.9em;
                        text-transform: uppercase;
                        letter-spacing: 1px;
                    }
                    
                    .metric-value {
                        margin: 0;
                        color: #333;
                        font-size: 2em;
                        font-weight: bold;
                    }
                    
                    .charts-row, .analysis-row {
                        display: grid;
                        grid-template-columns: 1fr 1fr;
                        gap: 20px;
                        margin-bottom: 20px;
                    }
                    
                    .trading-row {
                        margin-bottom: 20px;
                    }
                    
                    .chart-container, .chart-container-full {
                        background: white;
                        padding: 20px;
                        border-radius: 10px;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    }
                    
                    .main-chart, .analysis-chart, .trading-chart {
                        height: 400px;
                    }
                    
                    .trading-chart {
                        height: 500px;
                    }
                </style>
            </head>
            <body>
                {%app_entry%}
                <footer>
                    {%config%}
                    {%scripts%}
                    {%renderer%}
                </footer>
            </body>
        </html>
        '''
    
    def stop(self):
        """Stop the dashboard."""
        logger.info("Stopping dashboard")
        # In a production environment, you would implement proper shutdown logic


class StreamingDashboard(MarketIntelligenceDashboard):
    """Streaming dashboard for real-time updates."""
    
    def __init__(self, port: int = 8050, debug: bool = False):
        """Initialize streaming dashboard."""
        super().__init__(port, debug)
        self.streaming_active = False
        self.streaming_thread = None
    
    def start_streaming(self, data_callback):
        """Start streaming data updates."""
        self.streaming_active = True
        self.data_callback = data_callback
        
        # Start streaming thread
        self.streaming_thread = threading.Thread(target=self._streaming_loop)
        self.streaming_thread.daemon = True
        self.streaming_thread.start()
        
        logger.info("Streaming dashboard started")
    
    def stop_streaming(self):
        """Stop streaming data updates."""
        self.streaming_active = False
        if self.streaming_thread:
            self.streaming_thread.join()
        
        logger.info("Streaming dashboard stopped")
    
    def _streaming_loop(self):
        """Streaming data update loop."""
        while self.streaming_active:
            try:
                # Get new data from callback
                new_data = self.data_callback()
                
                if new_data:
                    # Update dashboard data
                    self.update_data_source(
                        new_data.get('analysis_df', pd.DataFrame()),
                        new_data.get('signals_df', pd.DataFrame())
                    )
                
                # Wait before next update
                time.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in streaming loop: {e}")
                time.sleep(60)  # Wait longer on error
