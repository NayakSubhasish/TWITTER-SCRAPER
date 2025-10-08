"""
Signal generation module for converting text analysis into trading signals.
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest

from ..utils.logger import logger, perf_logger
from ..utils.helpers import DataAggregator, TimeUtils


class SignalGenerator:
    """Generate trading signals from text analysis."""
    
    def __init__(self, confidence_threshold: float = 0.7):
        """Initialize signal generator."""
        self.confidence_threshold = confidence_threshold
        self.scaler = StandardScaler()
        self.signal_history = []
        
        # Signal weights
        self.signal_weights = {
            'sentiment': 0.4,
            'volume': 0.3,
            'momentum': 0.2,
            'volatility': 0.1
        }
    
    def generate_signals(self, analysis_df: pd.DataFrame) -> pd.DataFrame:
        """Generate trading signals from analysis data."""
        perf_logger.start_timer("signal_generation")
        
        if analysis_df.empty:
            return pd.DataFrame()
        
        # Extract individual signal components
        sentiment_signals = self._generate_sentiment_signals(analysis_df)
        volume_signals = self._generate_volume_signals(analysis_df)
        momentum_signals = self._generate_momentum_signals(analysis_df)
        volatility_signals = self._generate_volatility_signals(analysis_df)
        
        # Combine signals
        combined_signals = self._combine_signals(
            sentiment_signals, volume_signals, momentum_signals, volatility_signals
        )
        
        # Add confidence intervals
        signals_with_confidence = self._add_confidence_intervals(combined_signals)
        
        # Add signal metadata
        final_signals = self._add_signal_metadata(signals_with_confidence, analysis_df)
        
        logger.info(f"Generated {len(final_signals)} trading signals")
        perf_logger.end_timer("signal_generation")
        
        return final_signals
    
    def _generate_sentiment_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate sentiment-based signals."""
        signals = pd.Series(0.0, index=df.index)
        
        # Use combined sentiment if available
        if 'combined_sentiment' in df.columns:
            sentiment = df['combined_sentiment']
        elif 'vader_compound' in df.columns:
            sentiment = df['vader_compound']
        else:
            return signals
        
        # Normalize sentiment to -1 to 1
        sentiment_normalized = np.clip(sentiment, -1, 1)
        
        # Generate signals based on sentiment strength
        signals = sentiment_normalized * df.get('sentiment_confidence', 1.0)
        
        return signals
    
    def _generate_volume_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate volume-based signals."""
        signals = pd.Series(0.0, index=df.index)
        
        # Calculate engagement volume
        engagement_columns = ['vader_positive', 'vader_negative', 'vader_neutral']
        if all(col in df.columns for col in engagement_columns):
            # Use sentiment distribution as volume proxy
            total_engagement = df[engagement_columns].sum(axis=1)
            signals = total_engagement / total_engagement.max() if total_engagement.max() > 0 else signals
        
        # Use market relevance as volume indicator
        if 'market_relevance_score' in df.columns:
            market_relevance = df['market_relevance_score']
            signals = signals + market_relevance * 0.5
        
        return np.clip(signals, 0, 1)
    
    def _generate_momentum_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate momentum-based signals."""
        signals = pd.Series(0.0, index=df.index)
        
        # Calculate momentum from sentiment changes
        if 'combined_sentiment' in df.columns:
            sentiment = df['combined_sentiment']
            
            # Calculate rolling momentum
            window = min(10, len(sentiment))
            if window > 1:
                momentum = sentiment.rolling(window=window).mean() - sentiment.rolling(window=window).mean().shift(1)
                signals = momentum.fillna(0)
        
        return np.clip(signals, -1, 1)
    
    def _generate_volatility_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate volatility-based signals."""
        signals = pd.Series(0.0, index=df.index)
        
        # Calculate volatility from sentiment
        if 'combined_sentiment' in df.columns:
            sentiment = df['combined_sentiment']
            
            # Calculate rolling volatility
            window = min(10, len(sentiment))
            if window > 1:
                volatility = sentiment.rolling(window=window).std()
                signals = volatility.fillna(0)
        
        return np.clip(signals, 0, 1)
    
    def _combine_signals(self, sentiment_signals: pd.Series, volume_signals: pd.Series,
                        momentum_signals: pd.Series, volatility_signals: pd.Series) -> pd.Series:
        """Combine different signal types."""
        # Weighted combination
        combined = (
            self.signal_weights['sentiment'] * sentiment_signals +
            self.signal_weights['volume'] * volume_signals +
            self.signal_weights['momentum'] * momentum_signals +
            self.signal_weights['volatility'] * volatility_signals
        )
        
        return combined
    
    def _add_confidence_intervals(self, signals: pd.Series) -> pd.DataFrame:
        """Add confidence intervals to signals."""
        signal_df = pd.DataFrame({'signal': signals})
        
        # Calculate confidence based on signal strength and consistency
        signal_strength = np.abs(signals)
        signal_consistency = 1.0 - signal_strength.std() / (signal_strength.mean() + 1e-8)
        
        # Calculate confidence score
        confidence = signal_strength * signal_consistency
        
        # Calculate confidence intervals
        signal_mean = signals.mean()
        signal_std = signals.std()
        
        # 95% confidence interval
        confidence_interval = 1.96 * signal_std / np.sqrt(len(signals))
        
        signal_df['confidence'] = confidence
        signal_df['confidence_lower'] = signal_mean - confidence_interval
        signal_df['confidence_upper'] = signal_mean + confidence_interval
        signal_df['signal_strength'] = signal_strength
        signal_df['signal_consistency'] = signal_consistency
        
        return signal_df
    
    def _add_signal_metadata(self, signal_df: pd.DataFrame, analysis_df: pd.DataFrame) -> pd.DataFrame:
        """Add metadata to signals."""
        # Add timestamp and basic info
        if 'timestamp' in analysis_df.columns:
            signal_df['timestamp'] = analysis_df['timestamp']
        else:
            signal_df['timestamp'] = datetime.now().isoformat()
        
        # Add signal classification
        signal_df['signal_type'] = signal_df['signal'].apply(self._classify_signal)
        signal_df['signal_direction'] = signal_df['signal'].apply(self._get_signal_direction)
        signal_df['signal_magnitude'] = signal_df['signal'].apply(self._get_signal_magnitude)
        
        # Add market context
        if 'market_relevance_score' in analysis_df.columns:
            signal_df['market_relevance'] = analysis_df['market_relevance_score']
        
        # Add sentiment context
        if 'combined_sentiment' in analysis_df.columns:
            signal_df['sentiment_score'] = analysis_df['combined_sentiment']
        
        return signal_df
    
    def _classify_signal(self, signal_value: float) -> str:
        """Classify signal type."""
        if abs(signal_value) < 0.1:
            return 'neutral'
        elif signal_value > 0.3:
            return 'strong_bullish'
        elif signal_value > 0.1:
            return 'bullish'
        elif signal_value < -0.3:
            return 'strong_bearish'
        elif signal_value < -0.1:
            return 'bearish'
        else:
            return 'weak'
    
    def _get_signal_direction(self, signal_value: float) -> str:
        """Get signal direction."""
        if signal_value > 0:
            return 'bullish'
        elif signal_value < 0:
            return 'bearish'
        else:
            return 'neutral'
    
    def _get_signal_magnitude(self, signal_value: float) -> str:
        """Get signal magnitude."""
        abs_value = abs(signal_value)
        if abs_value > 0.5:
            return 'high'
        elif abs_value > 0.2:
            return 'medium'
        else:
            return 'low'
    
    def aggregate_signals(self, signals_df: pd.DataFrame, window: str = '1h') -> pd.DataFrame:
        """Aggregate signals over time windows."""
        perf_logger.start_timer("signal_aggregation")
        
        if signals_df.empty or 'timestamp' not in signals_df.columns:
            return pd.DataFrame()
        
        # Convert timestamp to datetime
        signals_df['timestamp'] = pd.to_datetime(signals_df['timestamp'])
        
        # Set timestamp as index
        signals_df = signals_df.set_index('timestamp')
        
        # Resample and aggregate
        aggregated = signals_df.resample(window).agg({
            'signal': ['mean', 'std', 'count'],
            'confidence': 'mean',
            'signal_strength': 'mean',
            'signal_consistency': 'mean',
            'market_relevance': 'mean',
            'sentiment_score': 'mean'
        })
        
        # Flatten column names
        aggregated.columns = ['_'.join(col).strip() for col in aggregated.columns]
        
        # Calculate aggregated signal metrics
        aggregated['aggregated_signal'] = aggregated['signal_mean']
        aggregated['signal_volatility'] = aggregated['signal_std']
        aggregated['signal_count'] = aggregated['signal_count']
        
        # Calculate confidence intervals for aggregated signals
        aggregated['confidence_lower'] = aggregated['signal_mean'] - 1.96 * aggregated['signal_std']
        aggregated['confidence_upper'] = aggregated['signal_mean'] + 1.96 * aggregated['signal_std']
        
        # Add signal classification
        aggregated['signal_type'] = aggregated['aggregated_signal'].apply(self._classify_signal)
        aggregated['signal_direction'] = aggregated['aggregated_signal'].apply(self._get_signal_direction)
        
        # Reset index
        aggregated = aggregated.reset_index()
        
        logger.info(f"Aggregated {len(signals_df)} signals into {len(aggregated)} time windows")
        perf_logger.end_timer("signal_aggregation")
        
        return aggregated
    
    def detect_anomalies(self, signals_df: pd.DataFrame) -> pd.DataFrame:
        """Detect anomalous signals."""
        if signals_df.empty or 'signal' not in signals_df.columns:
            return pd.DataFrame()
        
        # Use Isolation Forest for anomaly detection
        iso_forest = IsolationForest(contamination=0.1, random_state=42)
        
        # Prepare features for anomaly detection
        features = ['signal', 'confidence', 'signal_strength']
        available_features = [f for f in features if f in signals_df.columns]
        
        if not available_features:
            return signals_df
        
        X = signals_df[available_features].fillna(0)
        
        # Fit and predict
        anomaly_labels = iso_forest.fit_predict(X)
        anomaly_scores = iso_forest.decision_function(X)
        
        # Add anomaly information
        signals_df['is_anomaly'] = anomaly_labels == -1
        signals_df['anomaly_score'] = anomaly_scores
        
        return signals_df
    
    def calculate_signal_correlation(self, signals_df: pd.DataFrame, 
                                   market_data: Optional[pd.DataFrame] = None) -> Dict[str, float]:
        """Calculate correlation between signals and market data."""
        correlations = {}
        
        if signals_df.empty:
            return correlations
        
        # Internal correlations
        numeric_columns = signals_df.select_dtypes(include=[np.number]).columns
        
        for col1 in numeric_columns:
            for col2 in numeric_columns:
                if col1 != col2:
                    corr = signals_df[col1].corr(signals_df[col2])
                    if not np.isnan(corr):
                        correlations[f"{col1}_vs_{col2}"] = corr
        
        # Market correlations (if market data provided)
        if market_data is not None and 'signal' in signals_df.columns:
            # Align timestamps and calculate correlation
            try:
                # This would require proper timestamp alignment in a real implementation
                pass
            except Exception as e:
                logger.warning(f"Error calculating market correlation: {e}")
        
        return correlations
    
    def generate_signal_report(self, signals_df: pd.DataFrame) -> str:
        """Generate signal analysis report."""
        report = []
        report.append("=== Trading Signal Report ===")
        report.append(f"Total signals generated: {len(signals_df)}")
        
        if signals_df.empty:
            return "\n".join(report)
        
        # Signal distribution
        if 'signal_type' in signals_df.columns:
            signal_distribution = signals_df['signal_type'].value_counts()
            report.append(f"\nSignal Distribution:")
            for signal_type, count in signal_distribution.items():
                percentage = count / len(signals_df) * 100
                report.append(f"  {signal_type}: {count} ({percentage:.1f}%)")
        
        # Signal statistics
        if 'signal' in signals_df.columns:
            signal_stats = signals_df['signal'].describe()
            report.append(f"\nSignal Statistics:")
            report.append(f"  Mean: {signal_stats['mean']:.3f}")
            report.append(f"  Std: {signal_stats['std']:.3f}")
            report.append(f"  Min: {signal_stats['min']:.3f}")
            report.append(f"  Max: {signal_stats['max']:.3f}")
        
        # Confidence statistics
        if 'confidence' in signals_df.columns:
            confidence_stats = signals_df['confidence'].describe()
            report.append(f"\nConfidence Statistics:")
            report.append(f"  Mean: {confidence_stats['mean']:.3f}")
            report.append(f"  Std: {confidence_stats['std']:.3f}")
        
        # Anomaly detection
        if 'is_anomaly' in signals_df.columns:
            anomaly_count = signals_df['is_anomaly'].sum()
            report.append(f"\nAnomaly Detection:")
            report.append(f"  Anomalous signals: {anomaly_count} ({anomaly_count/len(signals_df)*100:.1f}%)")
        
        return "\n".join(report)
