"""
Memory-efficient plotting module for large datasets.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import List, Dict, Any, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

from ..utils.logger import logger, perf_logger
from ..utils.helpers import MemoryOptimizer
from ..utils.config import config


class PlotGenerator:
    """Memory-efficient plot generator for large datasets."""
    
    def __init__(self, max_data_points: int = 10000):
        """Initialize plot generator."""
        self.max_data_points = max_data_points
        self.sampling_method = config.get('visualization.plots.sampling_method', 'random')
        self.plot_style = 'seaborn-v0_8'
        
        # Set plotting style
        plt.style.use(self.plot_style)
        sns.set_palette("husl")
    
    def create_sentiment_timeline(self, analysis_df: pd.DataFrame, 
                                 title: str = "Sentiment Timeline") -> go.Figure:
        """Create sentiment timeline plot."""
        perf_logger.start_timer("sentiment_timeline_plot")
        
        if analysis_df.empty:
            return go.Figure()
        
        # Sample data if too large
        plot_df = self._sample_dataframe(analysis_df)
        
        # Prepare data
        if 'timestamp' in plot_df.columns:
            plot_df['timestamp'] = pd.to_datetime(plot_df['timestamp'])
            plot_df = plot_df.sort_values('timestamp')
        
        # Create figure
        fig = go.Figure()
        
        # Add sentiment line
        if 'combined_sentiment' in plot_df.columns:
            fig.add_trace(go.Scatter(
                x=plot_df['timestamp'],
                y=plot_df['combined_sentiment'],
                mode='lines+markers',
                name='Sentiment',
                line=dict(color='blue', width=2),
                marker=dict(size=4)
            ))
        
        # Add confidence bands
        if 'sentiment_confidence' in plot_df.columns:
            confidence = plot_df['sentiment_confidence']
            sentiment = plot_df['combined_sentiment']
            
            # Upper and lower bounds
            upper_bound = sentiment + confidence
            lower_bound = sentiment - confidence
            
            fig.add_trace(go.Scatter(
                x=plot_df['timestamp'],
                y=upper_bound,
                mode='lines',
                line=dict(width=0),
                showlegend=False,
                hoverinfo='skip'
            ))
            
            fig.add_trace(go.Scatter(
                x=plot_df['timestamp'],
                y=lower_bound,
                mode='lines',
                line=dict(width=0),
                fill='tonexty',
                fillcolor='rgba(0,100,80,0.2)',
                name='Confidence Band',
                hoverinfo='skip'
            ))
        
        # Update layout
        fig.update_layout(
            title=title,
            xaxis_title='Time',
            yaxis_title='Sentiment Score',
            hovermode='x unified',
            template='plotly_white'
        )
        
        perf_logger.end_timer("sentiment_timeline_plot")
        return fig
    
    def create_signal_distribution(self, signals_df: pd.DataFrame, 
                                  title: str = "Signal Distribution") -> go.Figure:
        """Create signal distribution plot."""
        perf_logger.start_timer("signal_distribution_plot")
        
        if signals_df.empty:
            return go.Figure()
        
        # Sample data if too large
        plot_df = self._sample_dataframe(signals_df)
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Signal Distribution', 'Signal Types', 'Confidence Distribution', 'Time Series'),
            specs=[[{"secondary_y": False}, {"type": "pie"}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Signal distribution histogram
        if 'signal' in plot_df.columns:
            fig.add_trace(
                go.Histogram(x=plot_df['signal'], nbinsx=30, name='Signal Distribution'),
                row=1, col=1
            )
        
        # Signal types pie chart
        if 'signal_type' in plot_df.columns:
            signal_counts = plot_df['signal_type'].value_counts()
            fig.add_trace(
                go.Pie(labels=signal_counts.index, values=signal_counts.values, name='Signal Types'),
                row=1, col=2
            )
        
        # Confidence distribution
        if 'confidence' in plot_df.columns:
            fig.add_trace(
                go.Histogram(x=plot_df['confidence'], nbinsx=20, name='Confidence Distribution'),
                row=2, col=1
            )
        
        # Time series
        if 'timestamp' in plot_df.columns and 'signal' in plot_df.columns:
            plot_df['timestamp'] = pd.to_datetime(plot_df['timestamp'])
            fig.add_trace(
                go.Scatter(x=plot_df['timestamp'], y=plot_df['signal'], 
                          mode='lines', name='Signal Time Series'),
                row=2, col=2
            )
        
        # Update layout
        fig.update_layout(
            title=title,
            height=800,
            showlegend=False,
            template='plotly_white'
        )
        
        perf_logger.end_timer("signal_distribution_plot")
        return fig
    
    def create_market_analysis_heatmap(self, analysis_df: pd.DataFrame, 
                                      title: str = "Market Analysis Heatmap") -> go.Figure:
        """Create market analysis heatmap."""
        perf_logger.start_timer("market_heatmap_plot")
        
        if analysis_df.empty:
            return go.Figure()
        
        # Sample data if too large
        plot_df = self._sample_dataframe(analysis_df)
        
        # Prepare correlation matrix - focus on key features only
        numeric_columns = plot_df.select_dtypes(include=[np.number]).columns
        
        # Filter to only important features to make heatmap readable
        important_features = []
        for col in numeric_columns:
            if any(keyword in col.lower() for keyword in [
                'sentiment', 'engagement', 'market', 'trading', 'buy', 'sell', 'hold',
                'vader', 'textblob', 'word_count', 'hashtag_count', 'mention_count'
            ]):
                important_features.append(col)
        
        # If we have too many features, take top 20 most important
        if len(important_features) > 20:
            # Calculate variance to find most important features
            feature_variance = plot_df[important_features].var().sort_values(ascending=False)
            important_features = feature_variance.head(20).index.tolist()
        
        if len(important_features) < 2:
            # Fallback to first 15 numeric columns
            important_features = numeric_columns[:15].tolist()
        
        correlation_matrix = plot_df[important_features].corr()
        
        # Create heatmap with better formatting
        fig = go.Figure(data=go.Heatmap(
            z=correlation_matrix.values,
            x=correlation_matrix.columns,
            y=correlation_matrix.columns,
            colorscale='RdBu',
            zmid=0,
            zmin=-1,
            zmax=1,
            text=correlation_matrix.round(2).values,
            texttemplate="%{text}",
            textfont={"size": 12, "color": "black"},
            hoverongaps=False,
            hovertemplate='<b>%{y}</b> vs <b>%{x}</b><br>Correlation: %{z:.3f}<extra></extra>'
        ))
        
        # Update layout with better formatting
        fig.update_layout(
            title={
                'text': title,
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16}
            },
            xaxis_title='Features',
            yaxis_title='Features',
            template='plotly_white',
            width=800,
            height=600,
            font=dict(size=10),
            xaxis=dict(
                tickangle=45,
                tickfont=dict(size=9)
            ),
            yaxis=dict(
                tickfont=dict(size=9)
            )
        )
        
        perf_logger.end_timer("market_heatmap_plot")
        return fig
    
    def create_engagement_analysis(self, analysis_df: pd.DataFrame, 
                                  title: str = "Engagement Analysis") -> go.Figure:
        """Create engagement analysis plot."""
        perf_logger.start_timer("engagement_analysis_plot")
        
        if analysis_df.empty:
            return go.Figure()
        
        # Sample data if too large
        plot_df = self._sample_dataframe(analysis_df)
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Sentiment vs Engagement', 'Market Relevance', 'Time-based Engagement', 'Engagement Distribution'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Sentiment vs Engagement scatter
        if 'combined_sentiment' in plot_df.columns and 'engagement_score' in plot_df.columns:
            fig.add_trace(
                go.Scatter(x=plot_df['combined_sentiment'], y=plot_df['engagement_score'],
                          mode='markers', name='Sentiment vs Engagement',
                          marker=dict(size=6, opacity=0.6)),
                row=1, col=1
            )
        
        # Market relevance bar chart
        if 'market_relevance_score' in plot_df.columns:
            relevance_bins = pd.cut(plot_df['market_relevance_score'], bins=5)
            relevance_counts = relevance_bins.value_counts().sort_index()
            
            fig.add_trace(
                go.Bar(x=[str(x) for x in relevance_counts.index], 
                      y=relevance_counts.values, name='Market Relevance'),
                row=1, col=2
            )
        
        # Time-based engagement
        if 'timestamp' in plot_df.columns and 'engagement_score' in plot_df.columns:
            plot_df['timestamp'] = pd.to_datetime(plot_df['timestamp'])
            plot_df['hour'] = plot_df['timestamp'].dt.hour
            
            hourly_engagement = plot_df.groupby('hour')['engagement_score'].mean()
            
            fig.add_trace(
                go.Bar(x=hourly_engagement.index, y=hourly_engagement.values, 
                      name='Hourly Engagement'),
                row=2, col=1
            )
        
        # Engagement distribution
        if 'engagement_score' in plot_df.columns:
            fig.add_trace(
                go.Histogram(x=plot_df['engagement_score'], nbinsx=20, name='Engagement Distribution'),
                row=2, col=2
            )
        
        # Update layout
        fig.update_layout(
            title=title,
            height=800,
            showlegend=False,
            template='plotly_white'
        )
        
        perf_logger.end_timer("engagement_analysis_plot")
        return fig
    
    def create_trading_signals_plot(self, signals_df: pd.DataFrame, 
                                   title: str = "Trading Signals") -> go.Figure:
        """Create trading signals visualization."""
        perf_logger.start_timer("trading_signals_plot")
        
        if signals_df.empty:
            return go.Figure()
        
        # Sample data if too large
        plot_df = self._sample_dataframe(signals_df)
        
        # Create figure
        fig = go.Figure()
        
        # Sort by timestamp to avoid overlapping lines
        if 'timestamp' in plot_df.columns:
            plot_df = plot_df.sort_values('timestamp')
        
        # Add main signal line (clean, single line)
        if 'signal' in plot_df.columns:
            fig.add_trace(go.Scatter(
                x=plot_df['timestamp'],
                y=plot_df['signal'],
                mode='lines',
                name='Trading Signal',
                line=dict(color='#1f77b4', width=3),
                hovertemplate='<b>Time:</b> %{x}<br><b>Signal:</b> %{y:.3f}<extra></extra>'
            ))
        
        # Add confidence intervals (only if we have enough data points)
        if ('confidence_lower' in plot_df.columns and 'confidence_upper' in plot_df.columns and 
            len(plot_df) > 1):
            fig.add_trace(go.Scatter(
                x=plot_df['timestamp'],
                y=plot_df['confidence_upper'],
                mode='lines',
                line=dict(width=0),
                showlegend=False,
                hoverinfo='skip'
            ))
            
            fig.add_trace(go.Scatter(
                x=plot_df['timestamp'],
                y=plot_df['confidence_lower'],
                mode='lines',
                line=dict(width=0),
                fill='tonexty',
                fillcolor='rgba(31, 119, 180, 0.2)',
                name='Confidence Interval',
                hoverinfo='skip'
            ))
        
        # Add signal type markers (simplified to avoid clutter)
        if 'signal_type' in plot_df.columns and len(plot_df) <= 50:  # Only for small datasets
            signal_types = plot_df['signal_type'].unique()
            colors = ['#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']
            
            for i, signal_type in enumerate(signal_types):
                type_data = plot_df[plot_df['signal_type'] == signal_type]
                if len(type_data) > 0:
                    fig.add_trace(go.Scatter(
                        x=type_data['timestamp'],
                        y=type_data['signal'],
                        mode='markers',
                        name=f'{signal_type} Signal',
                        marker=dict(
                            color=colors[i % len(colors)], 
                            size=8,
                            symbol='diamond'
                        ),
                        showlegend=True,
                        hovertemplate=f'<b>{signal_type} Signal</b><br><b>Time:</b> %{{x}}<br><b>Value:</b> %{{y:.3f}}<extra></extra>'
                    ))
        
        # Add zero line
        fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
        
        # Update layout with better formatting
        fig.update_layout(
            title={
                'text': title,
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16}
            },
            xaxis_title='Time',
            yaxis_title='Signal Strength',
            hovermode='x unified',
            template='plotly_white',
            width=800,
            height=400,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        perf_logger.end_timer("trading_signals_plot")
        return fig
    
    def create_performance_dashboard(self, data_dict: Dict[str, pd.DataFrame], 
                                    title: str = "Performance Dashboard") -> go.Figure:
        """Create comprehensive performance dashboard."""
        perf_logger.start_timer("performance_dashboard")
        
        # Create subplots
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=('Data Collection Stats', 'Processing Performance', 
                          'Signal Quality', 'Memory Usage', 'Error Rates', 'System Health'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Data collection stats
        if 'collection_stats' in data_dict:
            stats_df = data_dict['collection_stats']
            fig.add_trace(
                go.Bar(x=stats_df.index, y=stats_df.values, name='Collection Stats'),
                row=1, col=1
            )
        
        # Processing performance
        if 'processing_performance' in data_dict:
            perf_df = data_dict['processing_performance']
            fig.add_trace(
                go.Scatter(x=perf_df.index, y=perf_df.values, mode='lines+markers', 
                          name='Processing Performance'),
                row=1, col=2
            )
        
        # Signal quality
        if 'signal_quality' in data_dict:
            quality_df = data_dict['signal_quality']
            fig.add_trace(
                go.Histogram(x=quality_df.values, nbinsx=20, name='Signal Quality'),
                row=2, col=1
            )
        
        # Memory usage
        if 'memory_usage' in data_dict:
            memory_df = data_dict['memory_usage']
            fig.add_trace(
                go.Scatter(x=memory_df.index, y=memory_df.values, mode='lines', 
                          name='Memory Usage'),
                row=2, col=2
            )
        
        # Error rates
        if 'error_rates' in data_dict:
            error_df = data_dict['error_rates']
            fig.add_trace(
                go.Bar(x=error_df.index, y=error_df.values, name='Error Rates'),
                row=3, col=1
            )
        
        # System health
        if 'system_health' in data_dict:
            health_df = data_dict['system_health']
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number+delta",
                    value=health_df.iloc[-1] if len(health_df) > 0 else 0,
                    domain={'x': [0, 1], 'y': [0, 1]},
                    title={'text': "System Health"},
                    gauge={'axis': {'range': [None, 100]},
                          'bar': {'color': "darkblue"},
                          'steps': [{'range': [0, 50], 'color': "lightgray"},
                                   {'range': [50, 80], 'color': "yellow"},
                                   {'range': [80, 100], 'color': "green"}]}
                ),
                row=3, col=2
            )
        
        # Update layout
        fig.update_layout(
            title=title,
            height=1200,
            showlegend=False,
            template='plotly_white'
        )
        
        perf_logger.end_timer("performance_dashboard")
        return fig
    
    def _sample_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Sample dataframe to reduce memory usage."""
        if len(df) <= self.max_data_points:
            return df
        
        if self.sampling_method == 'random':
            return df.sample(n=self.max_data_points, random_state=42)
        elif self.sampling_method == 'head':
            return df.head(self.max_data_points)
        elif self.sampling_method == 'tail':
            return df.tail(self.max_data_points)
        elif self.sampling_method == 'systematic':
            step = len(df) // self.max_data_points
            return df.iloc[::step].head(self.max_data_points)
        else:
            return df.sample(n=self.max_data_points, random_state=42)
    
    def save_plot(self, fig: go.Figure, filename: str, format: str = 'html'):
        """Save plot to file."""
        if format == 'html':
            fig.write_html(filename)
        elif format == 'png':
            fig.write_image(filename)
        elif format == 'pdf':
            fig.write_image(filename)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Plot saved to {filename}")
    
    def create_static_plots(self, analysis_df: pd.DataFrame, signals_df: pd.DataFrame, 
                           output_dir: str = "plots"):
        """Create static matplotlib plots."""
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        # Set style
        plt.style.use('seaborn-v0_8')
        
        # Sentiment distribution
        if 'combined_sentiment' in analysis_df.columns:
            plt.figure(figsize=(10, 6))
            plt.hist(analysis_df['combined_sentiment'], bins=30, alpha=0.7, color='skyblue')
            plt.title('Sentiment Distribution')
            plt.xlabel('Sentiment Score')
            plt.ylabel('Frequency')
            plt.savefig(f"{output_dir}/sentiment_distribution.png", dpi=300, bbox_inches='tight')
            plt.close()
        
        # Signal timeline
        if 'timestamp' in signals_df.columns and 'signal' in signals_df.columns:
            plt.figure(figsize=(12, 6))
            signals_df['timestamp'] = pd.to_datetime(signals_df['timestamp'])
            plt.plot(signals_df['timestamp'], signals_df['signal'], linewidth=1)
            plt.title('Trading Signals Timeline')
            plt.xlabel('Time')
            plt.ylabel('Signal Strength')
            plt.xticks(rotation=45)
            plt.savefig(f"{output_dir}/signal_timeline.png", dpi=300, bbox_inches='tight')
            plt.close()
        
        logger.info(f"Static plots saved to {output_dir}")
    
    def generate_plot_report(self, plots_created: List[str]) -> str:
        """Generate plot creation report."""
        report = []
        report.append("=== Plot Generation Report ===")
        report.append(f"Total plots created: {len(plots_created)}")
        
        for i, plot_name in enumerate(plots_created, 1):
            report.append(f"{i}. {plot_name}")
        
        return "\n".join(report)
