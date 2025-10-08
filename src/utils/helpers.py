"""
Helper utilities for the Market Intelligence System.
"""

import re
import hashlib
import unicodedata
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, timedelta
import pandas as pd
import numpy as np


class DataValidator:
    """Data validation utilities."""
    
    @staticmethod
    def validate_tweet_data(tweet: Dict[str, Any]) -> bool:
        """Validate tweet data structure."""
        required_fields = ['username', 'timestamp', 'content', 'engagement_metrics']
        
        for field in required_fields:
            if field not in tweet:
                return False
        
        # Validate content length
        if len(tweet.get('content', '')) < 10:
            return False
        
        # Validate timestamp format
        try:
            datetime.fromisoformat(tweet['timestamp'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return False
        
        return True
    
    @staticmethod
    def validate_hashtag(hashtag: str) -> bool:
        """Validate hashtag format."""
        if not hashtag.startswith('#'):
            return False
        if len(hashtag) < 2:
            return False
        return True


class TextProcessor:
    """Text processing utilities."""
    
    @staticmethod
    def normalize_unicode(text: str) -> str:
        """Normalize Unicode characters."""
        return unicodedata.normalize('NFKC', text)
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text content."""
        # Normalize Unicode
        text = TextProcessor.normalize_unicode(text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remove email addresses
        text = re.sub(r'\S+@\S+', '', text)
        
        return text.strip()
    
    @staticmethod
    def extract_hashtags(text: str) -> List[str]:
        """Extract hashtags from text."""
        hashtag_pattern = r'#\w+'
        hashtags = re.findall(hashtag_pattern, text)
        return [tag.lower() for tag in hashtags]
    
    @staticmethod
    def extract_mentions(text: str) -> List[str]:
        """Extract mentions from text."""
        mention_pattern = r'@\w+'
        mentions = re.findall(mention_pattern, text)
        return [mention.lower() for mention in mentions]
    
    @staticmethod
    def calculate_text_hash(text: str) -> str:
        """Calculate hash for text deduplication."""
        # Normalize text before hashing
        normalized_text = TextProcessor.clean_text(text).lower()
        return hashlib.md5(normalized_text.encode('utf-8')).hexdigest()


class TimeUtils:
    """Time-related utilities."""
    
    @staticmethod
    def parse_twitter_timestamp(timestamp_str: str) -> datetime:
        """Parse Twitter timestamp to datetime object."""
        try:
            # Handle different timestamp formats
            if 'T' in timestamp_str:
                # ISO format
                return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            else:
                # Try parsing as Unix timestamp
                return datetime.fromtimestamp(float(timestamp_str))
        except (ValueError, TypeError):
            return datetime.now()
    
    @staticmethod
    def is_within_timeframe(timestamp: datetime, timeframe: str = "24h") -> bool:
        """Check if timestamp is within specified timeframe."""
        now = datetime.now()
        
        if timeframe.endswith('h'):
            hours = int(timeframe[:-1])
            cutoff = now - timedelta(hours=hours)
        elif timeframe.endswith('d'):
            days = int(timeframe[:-1])
            cutoff = now - timedelta(days=days)
        else:
            return True
        
        return timestamp >= cutoff
    
    @staticmethod
    def get_time_buckets(timestamps: List[datetime], bucket_size: str = "1h") -> Dict[str, List[datetime]]:
        """Group timestamps into time buckets."""
        buckets = {}
        
        for timestamp in timestamps:
            if bucket_size == "1h":
                bucket_key = timestamp.strftime("%Y-%m-%d %H:00:00")
            elif bucket_size == "1d":
                bucket_key = timestamp.strftime("%Y-%m-%d")
            else:
                bucket_key = timestamp.strftime("%Y-%m-%d %H:00:00")
            
            if bucket_key not in buckets:
                buckets[bucket_key] = []
            buckets[bucket_key].append(timestamp)
        
        return buckets


class DataAggregator:
    """Data aggregation utilities."""
    
    @staticmethod
    def aggregate_engagement_metrics(tweets: List[Dict[str, Any]]) -> Dict[str, float]:
        """Aggregate engagement metrics from tweets."""
        if not tweets:
            return {}
        
        metrics = {
            'total_likes': 0,
            'total_retweets': 0,
            'total_replies': 0,
            'avg_likes': 0,
            'avg_retweets': 0,
            'avg_replies': 0,
            'total_tweets': len(tweets)
        }
        
        likes = []
        retweets = []
        replies = []
        
        for tweet in tweets:
            engagement = tweet.get('engagement_metrics', {})
            likes.append(engagement.get('likes', 0))
            retweets.append(engagement.get('retweets', 0))
            replies.append(engagement.get('replies', 0))
        
        metrics['total_likes'] = sum(likes)
        metrics['total_retweets'] = sum(retweets)
        metrics['total_replies'] = sum(replies)
        metrics['avg_likes'] = np.mean(likes) if likes else 0
        metrics['avg_retweets'] = np.mean(retweets) if retweets else 0
        metrics['avg_replies'] = np.mean(replies) if replies else 0
        
        return metrics
    
    @staticmethod
    def calculate_confidence_interval(values: List[float], confidence: float = 0.95) -> Dict[str, float]:
        """Calculate confidence interval for a list of values."""
        if not values:
            return {'mean': 0, 'lower': 0, 'upper': 0, 'std': 0}
        
        mean = np.mean(values)
        std = np.std(values)
        n = len(values)
        
        # Calculate confidence interval using t-distribution
        from scipy import stats
        alpha = 1 - confidence
        t_value = stats.t.ppf(1 - alpha/2, n - 1)
        margin_error = t_value * (std / np.sqrt(n))
        
        return {
            'mean': mean,
            'lower': mean - margin_error,
            'upper': mean + margin_error,
            'std': std,
            'n': n
        }


class MemoryOptimizer:
    """Memory optimization utilities."""
    
    @staticmethod
    def optimize_dataframe_memory(df: pd.DataFrame) -> pd.DataFrame:
        """Optimize DataFrame memory usage."""
        original_memory = df.memory_usage(deep=True).sum()
        
        for col in df.columns:
            col_type = df[col].dtype
            
            if col_type != 'object':
                c_min = df[col].min()
                c_max = df[col].max()
                
                if str(col_type)[:3] == 'int':
                    if c_min > np.iinfo(np.int8).min and c_max < np.iinfo(np.int8).max:
                        df[col] = df[col].astype(np.int8)
                    elif c_min > np.iinfo(np.int16).min and c_max < np.iinfo(np.int16).max:
                        df[col] = df[col].astype(np.int16)
                    elif c_min > np.iinfo(np.int32).min and c_max < np.iinfo(np.int32).max:
                        df[col] = df[col].astype(np.int32)
                    elif c_min > np.iinfo(np.int64).min and c_max < np.iinfo(np.int64).max:
                        df[col] = df[col].astype(np.int64)
                else:
                    if c_min > np.finfo(np.float16).min and c_max < np.finfo(np.float16).max:
                        df[col] = df[col].astype(np.float16)
                    elif c_min > np.finfo(np.float32).min and c_max < np.finfo(np.float32).max:
                        df[col] = df[col].astype(np.float32)
                    else:
                        df[col] = df[col].astype(np.float64)
        
        new_memory = df.memory_usage(deep=True).sum()
        print(f"Memory usage decreased from {original_memory / 1024**2:.2f} MB to {new_memory / 1024**2:.2f} MB")
        
        return df
    
    @staticmethod
    def sample_dataframe(df: pd.DataFrame, max_rows: int = 10000, method: str = "random") -> pd.DataFrame:
        """Sample DataFrame to reduce memory usage."""
        if len(df) <= max_rows:
            return df
        
        if method == "random":
            return df.sample(n=max_rows, random_state=42)
        elif method == "head":
            return df.head(max_rows)
        elif method == "tail":
            return df.tail(max_rows)
        else:
            return df.sample(n=max_rows, random_state=42)
