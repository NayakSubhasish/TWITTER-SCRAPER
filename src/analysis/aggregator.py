"""
Signal aggregation module for combining multiple signals into composite trading signals.
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split

from ..utils.logger import logger, perf_logger
from ..utils.helpers import DataAggregator, TimeUtils


class SignalAggregator:
    """Aggregate multiple signals into composite trading signals."""
    
    def __init__(self, confidence_threshold: float = 0.7):
        """Initialize signal aggregator."""
        self.confidence_threshold = confidence_threshold
        self.scaler = StandardScaler()
        self.aggregation_weights = {}
        self.signal_history = []
        
        # Default aggregation methods
        self.aggregation_methods = {
            'weighted_average': self._weighted_average_aggregation,
            'ensemble': self._ensemble_aggregation,
            'bayesian': self._bayesian_aggregation,
            'adaptive': self._adaptive_aggregation
        }
    
    def aggregate_signals(self, signals_list: List[pd.DataFrame], 
                         method: str = 'weighted_average',
                         time_window: str = '1h') -> pd.DataFrame:
        """Aggregate multiple signal datasets."""
        perf_logger.start_timer("signal_aggregation")
        
        if not signals_list:
            return pd.DataFrame()
        
        # Validate and prepare signals
        prepared_signals = self._prepare_signals(signals_list)
        
        if not prepared_signals:
            return pd.DataFrame()
        
        # Choose aggregation method
        if method not in self.aggregation_methods:
            raise ValueError(f"Unknown aggregation method: {method}")
        
        # Apply aggregation
        aggregated_signals = self.aggregation_methods[method](prepared_signals, time_window)
        
        # Add confidence intervals
        final_signals = self._add_confidence_intervals(aggregated_signals)
        
        # Add metadata
        final_signals = self._add_aggregation_metadata(final_signals, method)
        
        logger.info(f"Aggregated {len(signals_list)} signal datasets using {method} method")
        perf_logger.end_timer("signal_aggregation")
        
        return final_signals
    
    def _prepare_signals(self, signals_list: List[pd.DataFrame]) -> List[pd.DataFrame]:
        """Prepare signals for aggregation."""
        prepared_signals = []
        
        for i, signals_df in enumerate(signals_list):
            if signals_df.empty:
                continue
            
            # Ensure required columns exist
            if 'timestamp' not in signals_df.columns:
                signals_df['timestamp'] = datetime.now().isoformat()
            
            if 'signal' not in signals_df.columns:
                logger.warning(f"Signal dataset {i} missing 'signal' column")
                continue
            
            # Convert timestamp to datetime
            signals_df['timestamp'] = pd.to_datetime(signals_df['timestamp'])
            
            # Add signal source identifier
            signals_df['signal_source'] = f'source_{i}'
            
            prepared_signals.append(signals_df)
        
        return prepared_signals
    
    def _weighted_average_aggregation(self, signals_list: List[pd.DataFrame], 
                                    time_window: str) -> pd.DataFrame:
        """Weighted average aggregation method."""
        # Combine all signals
        combined_signals = pd.concat(signals_list, ignore_index=True)
        
        # Set timestamp as index
        combined_signals = combined_signals.set_index('timestamp')
        
        # Resample to time window
        resampled = combined_signals.resample(time_window).agg({
            'signal': ['mean', 'std', 'count'],
            'confidence': 'mean',
            'signal_strength': 'mean'
        })
        
        # Flatten column names
        resampled.columns = ['_'.join(col).strip() for col in resampled.columns]
        
        # Calculate weighted average
        resampled['aggregated_signal'] = resampled['signal_mean']
        resampled['signal_volatility'] = resampled['signal_std']
        resampled['signal_count'] = resampled['signal_count']
        
        return resampled.reset_index()
    
    def _ensemble_aggregation(self, signals_list: List[pd.DataFrame], 
                            time_window: str) -> pd.DataFrame:
        """Ensemble aggregation method using machine learning."""
        # Combine signals
        combined_signals = pd.concat(signals_list, ignore_index=True)
        
        # Prepare features for ensemble
        features = self._extract_ensemble_features(combined_signals)
        
        # Train ensemble model
        ensemble_model = self._train_ensemble_model(features)
        
        # Generate ensemble predictions
        ensemble_signals = self._generate_ensemble_predictions(features, ensemble_model)
        
        # Resample to time window
        ensemble_signals = ensemble_signals.set_index('timestamp')
        resampled = ensemble_signals.resample(time_window).agg({
            'ensemble_signal': ['mean', 'std', 'count'],
            'ensemble_confidence': 'mean'
        })
        
        resampled.columns = ['_'.join(col).strip() for col in resampled.columns]
        resampled['aggregated_signal'] = resampled['ensemble_signal_mean']
        
        return resampled.reset_index()
    
    def _bayesian_aggregation(self, signals_list: List[pd.DataFrame], 
                            time_window: str) -> pd.DataFrame:
        """Bayesian aggregation method."""
        # Combine signals
        combined_signals = pd.concat(signals_list, ignore_index=True)
        
        # Calculate Bayesian weights
        bayesian_weights = self._calculate_bayesian_weights(combined_signals)
        
        # Apply Bayesian aggregation
        bayesian_signals = self._apply_bayesian_aggregation(combined_signals, bayesian_weights)
        
        # Resample to time window
        bayesian_signals = bayesian_signals.set_index('timestamp')
        resampled = bayesian_signals.resample(time_window).agg({
            'bayesian_signal': ['mean', 'std', 'count'],
            'bayesian_confidence': 'mean'
        })
        
        resampled.columns = ['_'.join(col).strip() for col in resampled.columns]
        resampled['aggregated_signal'] = resampled['bayesian_signal_mean']
        
        return resampled.reset_index()
    
    def _adaptive_aggregation(self, signals_list: List[pd.DataFrame], 
                            time_window: str) -> pd.DataFrame:
        """Adaptive aggregation method that adjusts weights based on performance."""
        # Combine signals
        combined_signals = pd.concat(signals_list, ignore_index=True)
        
        # Calculate adaptive weights
        adaptive_weights = self._calculate_adaptive_weights(combined_signals)
        
        # Apply adaptive aggregation
        adaptive_signals = self._apply_adaptive_aggregation(combined_signals, adaptive_weights)
        
        # Resample to time window
        adaptive_signals = adaptive_signals.set_index('timestamp')
        resampled = adaptive_signals.resample(time_window).agg({
            'adaptive_signal': ['mean', 'std', 'count'],
            'adaptive_confidence': 'mean'
        })
        
        resampled.columns = ['_'.join(col).strip() for col in resampled.columns]
        resampled['aggregated_signal'] = resampled['adaptive_signal_mean']
        
        return resampled.reset_index()
    
    def _extract_ensemble_features(self, signals_df: pd.DataFrame) -> pd.DataFrame:
        """Extract features for ensemble model."""
        features = signals_df.copy()
        
        # Add time-based features
        features['hour'] = features['timestamp'].dt.hour
        features['day_of_week'] = features['timestamp'].dt.dayofweek
        features['is_weekend'] = features['day_of_week'].isin([5, 6])
        
        # Add signal interaction features
        if 'confidence' in features.columns:
            features['signal_confidence_interaction'] = features['signal'] * features['confidence']
        
        if 'signal_strength' in features.columns:
            features['signal_strength_interaction'] = features['signal'] * features['signal_strength']
        
        return features
    
    def _train_ensemble_model(self, features_df: pd.DataFrame) -> RandomForestRegressor:
        """Train ensemble model for signal aggregation."""
        # Prepare features and target
        feature_columns = [col for col in features_df.columns 
                         if col not in ['timestamp', 'signal', 'signal_source']]
        
        X = features_df[feature_columns].fillna(0)
        y = features_df['signal'].fillna(0)
        
        # Train model
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X, y)
        
        return model
    
    def _generate_ensemble_predictions(self, features_df: pd.DataFrame, 
                                     model: RandomForestRegressor) -> pd.DataFrame:
        """Generate ensemble predictions."""
        feature_columns = [col for col in features_df.columns 
                         if col not in ['timestamp', 'signal', 'signal_source']]
        
        X = features_df[feature_columns].fillna(0)
        
        # Generate predictions
        predictions = model.predict(X)
        confidence = model.predict_proba(X) if hasattr(model, 'predict_proba') else np.ones(len(predictions))
        
        # Create result DataFrame
        result = features_df[['timestamp']].copy()
        result['ensemble_signal'] = predictions
        result['ensemble_confidence'] = confidence.max(axis=1) if confidence.ndim > 1 else confidence
        
        return result
    
    def _calculate_bayesian_weights(self, signals_df: pd.DataFrame) -> Dict[str, float]:
        """Calculate Bayesian weights for signal sources."""
        weights = {}
        
        # Group by signal source
        for source in signals_df['signal_source'].unique():
            source_signals = signals_df[signals_df['signal_source'] == source]
            
            # Calculate source reliability metrics
            signal_consistency = 1.0 - source_signals['signal'].std() / (abs(source_signals['signal'].mean()) + 1e-8)
            confidence_avg = source_signals['confidence'].mean() if 'confidence' in source_signals.columns else 0.5
            
            # Bayesian weight based on reliability
            weight = signal_consistency * confidence_avg
            weights[source] = weight
        
        # Normalize weights
        total_weight = sum(weights.values())
        if total_weight > 0:
            weights = {k: v/total_weight for k, v in weights.items()}
        
        return weights
    
    def _apply_bayesian_aggregation(self, signals_df: pd.DataFrame, 
                                  weights: Dict[str, float]) -> pd.DataFrame:
        """Apply Bayesian aggregation."""
        result = signals_df.copy()
        
        # Calculate weighted signal
        result['bayesian_signal'] = result.apply(
            lambda row: row['signal'] * weights.get(row['signal_source'], 0.1), axis=1
        )
        
        # Calculate Bayesian confidence
        result['bayesian_confidence'] = result.apply(
            lambda row: row.get('confidence', 0.5) * weights.get(row['signal_source'], 0.1), axis=1
        )
        
        return result
    
    def _calculate_adaptive_weights(self, signals_df: pd.DataFrame) -> Dict[str, float]:
        """Calculate adaptive weights based on recent performance."""
        weights = {}
        
        # Group by signal source
        for source in signals_df['signal_source'].unique():
            source_signals = signals_df[signals_df['signal_source'] == source]
            
            # Calculate recent performance metrics
            recent_signals = source_signals.tail(50)  # Last 50 signals
            
            # Performance based on signal consistency and confidence
            consistency = 1.0 - recent_signals['signal'].std() / (abs(recent_signals['signal'].mean()) + 1e-8)
            avg_confidence = recent_signals['confidence'].mean() if 'confidence' in recent_signals.columns else 0.5
            
            # Adaptive weight
            weight = consistency * avg_confidence
            weights[source] = weight
        
        # Normalize weights
        total_weight = sum(weights.values())
        if total_weight > 0:
            weights = {k: v/total_weight for k, v in weights.items()}
        
        return weights
    
    def _apply_adaptive_aggregation(self, signals_df: pd.DataFrame, 
                                  weights: Dict[str, float]) -> pd.DataFrame:
        """Apply adaptive aggregation."""
        result = signals_df.copy()
        
        # Calculate adaptive signal
        result['adaptive_signal'] = result.apply(
            lambda row: row['signal'] * weights.get(row['signal_source'], 0.1), axis=1
        )
        
        # Calculate adaptive confidence
        result['adaptive_confidence'] = result.apply(
            lambda row: row.get('confidence', 0.5) * weights.get(row['signal_source'], 0.1), axis=1
        )
        
        return result
    
    def _add_confidence_intervals(self, aggregated_df: pd.DataFrame) -> pd.DataFrame:
        """Add confidence intervals to aggregated signals."""
        if 'aggregated_signal' not in aggregated_df.columns:
            return aggregated_df
        
        # Calculate confidence intervals
        signal_mean = aggregated_df['aggregated_signal'].mean()
        signal_std = aggregated_df['aggregated_signal'].std()
        
        # 95% confidence interval
        confidence_interval = 1.96 * signal_std / np.sqrt(len(aggregated_df))
        
        aggregated_df['confidence_lower'] = signal_mean - confidence_interval
        aggregated_df['confidence_upper'] = signal_mean + confidence_interval
        
        # Calculate signal confidence
        if 'signal_volatility' in aggregated_df.columns:
            aggregated_df['signal_confidence'] = 1.0 / (1.0 + aggregated_df['signal_volatility'])
        else:
            aggregated_df['signal_confidence'] = 0.5
        
        return aggregated_df
    
    def _add_aggregation_metadata(self, aggregated_df: pd.DataFrame, method: str) -> pd.DataFrame:
        """Add aggregation metadata."""
        aggregated_df['aggregation_method'] = method
        aggregated_df['aggregation_timestamp'] = datetime.now().isoformat()
        
        # Add signal classification
        if 'aggregated_signal' in aggregated_df.columns:
            aggregated_df['signal_type'] = aggregated_df['aggregated_signal'].apply(self._classify_signal)
            aggregated_df['signal_direction'] = aggregated_df['aggregated_signal'].apply(self._get_signal_direction)
            aggregated_df['signal_magnitude'] = aggregated_df['aggregated_signal'].apply(self._get_signal_magnitude)
        
        return aggregated_df
    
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
    
    def calculate_aggregation_metrics(self, aggregated_df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate aggregation performance metrics."""
        metrics = {}
        
        if aggregated_df.empty:
            return metrics
        
        # Signal statistics
        if 'aggregated_signal' in aggregated_df.columns:
            signal_stats = aggregated_df['aggregated_signal'].describe()
            metrics['signal_statistics'] = signal_stats.to_dict()
        
        # Confidence statistics
        if 'signal_confidence' in aggregated_df.columns:
            confidence_stats = aggregated_df['signal_confidence'].describe()
            metrics['confidence_statistics'] = confidence_stats.to_dict()
        
        # Signal distribution
        if 'signal_type' in aggregated_df.columns:
            signal_distribution = aggregated_df['signal_type'].value_counts().to_dict()
            metrics['signal_distribution'] = signal_distribution
        
        # Volatility metrics
        if 'signal_volatility' in aggregated_df.columns:
            volatility_stats = aggregated_df['signal_volatility'].describe()
            metrics['volatility_statistics'] = volatility_stats.to_dict()
        
        return metrics
    
    def generate_aggregation_report(self, aggregated_df: pd.DataFrame) -> str:
        """Generate aggregation report."""
        report = []
        report.append("=== Signal Aggregation Report ===")
        report.append(f"Total aggregated signals: {len(aggregated_df)}")
        
        if aggregated_df.empty:
            return "\n".join(report)
        
        # Aggregation method
        if 'aggregation_method' in aggregated_df.columns:
            method = aggregated_df['aggregation_method'].iloc[0]
            report.append(f"Aggregation method: {method}")
        
        # Signal statistics
        if 'aggregated_signal' in aggregated_df.columns:
            signal_stats = aggregated_df['aggregated_signal'].describe()
            report.append(f"\nAggregated Signal Statistics:")
            report.append(f"  Mean: {signal_stats['mean']:.3f}")
            report.append(f"  Std: {signal_stats['std']:.3f}")
            report.append(f"  Min: {signal_stats['min']:.3f}")
            report.append(f"  Max: {signal_stats['max']:.3f}")
        
        # Signal distribution
        if 'signal_type' in aggregated_df.columns:
            signal_distribution = aggregated_df['signal_type'].value_counts()
            report.append(f"\nSignal Distribution:")
            for signal_type, count in signal_distribution.items():
                percentage = count / len(aggregated_df) * 100
                report.append(f"  {signal_type}: {count} ({percentage:.1f}%)")
        
        # Confidence statistics
        if 'signal_confidence' in aggregated_df.columns:
            confidence_stats = aggregated_df['signal_confidence'].describe()
            report.append(f"\nConfidence Statistics:")
            report.append(f"  Mean: {confidence_stats['mean']:.3f}")
            report.append(f"  Std: {confidence_stats['std']:.3f}")
        
        return "\n".join(report)
