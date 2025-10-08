"""
Data cleaning and normalization module for Twitter data.
"""

import re
import unicodedata
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime

from ..utils.logger import logger, perf_logger
from ..utils.helpers import TextProcessor, TimeUtils


class DataCleaner:
    """Data cleaning and normalization for Twitter data."""
    
    def __init__(self):
        """Initialize data cleaner with cleaning rules."""
        self.cleaning_rules = {
            'min_tweet_length': 10,
            'max_tweet_length': 1000,
            'remove_duplicates': True,
            'normalize_unicode': True,
            'remove_special_chars': False,
            'handle_emojis': True,
            'normalize_whitespace': True
        }
        
        # Indian market specific terms
        self.market_terms = {
            'indices': ['nifty', 'sensex', 'banknifty', 'nifty50', 'nifty 50'],
            'stocks': ['reliance', 'tcs', 'hdfc', 'infosys', 'hcl', 'wipro'],
            'sectors': ['banking', 'it', 'pharma', 'auto', 'fmcg', 'energy'],
            'trading_terms': ['buy', 'sell', 'hold', 'bullish', 'bearish', 'intraday', 'swing']
        }
    
    def clean_tweet_data(self, tweets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Clean and normalize tweet data."""
        perf_logger.start_timer("data_cleaning")
        
        cleaned_tweets = []
        
        for tweet in tweets:
            try:
                cleaned_tweet = self._clean_single_tweet(tweet)
                if cleaned_tweet:
                    cleaned_tweets.append(cleaned_tweet)
            except Exception as e:
                logger.warning(f"Error cleaning tweet: {e}")
                continue
        
        logger.info(f"Cleaned {len(cleaned_tweets)} out of {len(tweets)} tweets")
        perf_logger.end_timer("data_cleaning")
        
        return cleaned_tweets
    
    def _clean_single_tweet(self, tweet: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Clean a single tweet."""
        cleaned_tweet = tweet.copy()
        
        # Clean content
        content = tweet.get('content', '')
        cleaned_content = self._clean_text_content(content)
        
        if not cleaned_content or len(cleaned_content) < self.cleaning_rules['min_tweet_length']:
            return None
        
        cleaned_tweet['content'] = cleaned_content
        cleaned_tweet['content_length'] = len(cleaned_content)
        
        # Clean and normalize timestamp
        timestamp = tweet.get('timestamp', '')
        cleaned_tweet['timestamp'] = self._clean_timestamp(timestamp)
        
        # Clean engagement metrics
        engagement_metrics = tweet.get('engagement_metrics', {})
        cleaned_tweet['engagement_metrics'] = self._clean_engagement_metrics(engagement_metrics)
        
        # Clean hashtags
        hashtags = tweet.get('hashtags', [])
        cleaned_tweet['hashtags'] = self._clean_hashtags(hashtags)
        
        # Clean mentions
        mentions = tweet.get('mentions', [])
        cleaned_tweet['mentions'] = self._clean_mentions(mentions)
        
        # Add derived features
        cleaned_tweet.update(self._add_derived_features(cleaned_tweet))
        
        # Recalculate content hash
        cleaned_tweet['content_hash'] = TextProcessor.calculate_text_hash(cleaned_content)
        
        return cleaned_tweet
    
    def _clean_text_content(self, content: str) -> str:
        """Clean and normalize text content."""
        if not isinstance(content, str):
            return ""
        
        # Normalize Unicode
        if self.cleaning_rules['normalize_unicode']:
            content = unicodedata.normalize('NFKC', content)
        
        # Remove URLs
        content = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', content)
        
        # Remove email addresses
        content = re.sub(r'\S+@\S+', '', content)
        
        # Handle emojis
        if self.cleaning_rules['handle_emojis']:
            content = self._process_emojis(content)
        
        # Normalize whitespace
        if self.cleaning_rules['normalize_whitespace']:
            content = re.sub(r'\s+', ' ', content)
        
        # Remove special characters if specified
        if self.cleaning_rules['remove_special_chars']:
            content = re.sub(r'[^\w\s#@]', '', content)
        
        return content.strip()
    
    def _process_emojis(self, text: str) -> str:
        """Process emojis in text."""
        # Keep market-related emojis, remove others
        market_emojis = {
            '📈': ' bullish',
            '📉': ' bearish',
            '💰': ' profit',
            '💸': ' loss',
            '🚀': ' pump',
            '📊': ' chart',
            '💎': ' diamond hands',
            '🔥': ' hot',
            '⚡': ' quick'
        }
        
        for emoji, replacement in market_emojis.items():
            text = text.replace(emoji, replacement)
        
        # Remove other emojis
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags (iOS)
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "]+", flags=re.UNICODE)
        
        text = emoji_pattern.sub('', text)
        
        return text
    
    def _clean_timestamp(self, timestamp: str) -> str:
        """Clean and normalize timestamp."""
        try:
            if isinstance(timestamp, str):
                # Parse and reformat timestamp
                dt = TimeUtils.parse_twitter_timestamp(timestamp)
                return dt.isoformat()
            else:
                return datetime.now().isoformat()
        except Exception:
            return datetime.now().isoformat()
    
    def _clean_engagement_metrics(self, metrics: Dict[str, Any]) -> Dict[str, int]:
        """Clean and normalize engagement metrics."""
        cleaned_metrics = {}
        
        for key in ['likes', 'retweets', 'replies', 'views']:
            value = metrics.get(key, 0)
            
            # Convert to integer
            if isinstance(value, str):
                # Handle string numbers like "1.2K"
                value = self._parse_engagement_string(value)
            elif isinstance(value, (int, float)):
                value = int(value)
            else:
                value = 0
            
            # Ensure non-negative
            cleaned_metrics[key] = max(0, value)
        
        return cleaned_metrics
    
    def _parse_engagement_string(self, value: str) -> int:
        """Parse engagement string to integer."""
        if not value:
            return 0
        
        value = value.replace(',', '').upper()
        
        try:
            if 'K' in value:
                return int(float(value.replace('K', '')) * 1000)
            elif 'M' in value:
                return int(float(value.replace('M', '')) * 1000000)
            elif 'B' in value:
                return int(float(value.replace('B', '')) * 1000000000)
            else:
                return int(value)
        except ValueError:
            return 0
    
    def _clean_hashtags(self, hashtags: List[str]) -> List[str]:
        """Clean and normalize hashtags."""
        cleaned_hashtags = []
        
        for hashtag in hashtags:
            if isinstance(hashtag, str):
                # Normalize hashtag
                hashtag = hashtag.lower().strip()
                
                # Remove invalid characters
                hashtag = re.sub(r'[^\w#]', '', hashtag)
                
                # Ensure it starts with #
                if not hashtag.startswith('#'):
                    hashtag = '#' + hashtag
                
                # Validate length
                if len(hashtag) > 1 and len(hashtag) <= 50:
                    cleaned_hashtags.append(hashtag)
        
        return list(set(cleaned_hashtags))  # Remove duplicates
    
    def _clean_mentions(self, mentions: List[str]) -> List[str]:
        """Clean and normalize mentions."""
        cleaned_mentions = []
        
        for mention in mentions:
            if isinstance(mention, str):
                # Normalize mention
                mention = mention.lower().strip()
                
                # Remove invalid characters
                mention = re.sub(r'[^\w@]', '', mention)
                
                # Ensure it starts with @
                if not mention.startswith('@'):
                    mention = '@' + mention
                
                # Validate length
                if len(mention) > 1 and len(mention) <= 20:
                    cleaned_mentions.append(mention)
        
        return list(set(cleaned_mentions))  # Remove duplicates
    
    def _add_derived_features(self, tweet: Dict[str, Any]) -> Dict[str, Any]:
        """Add derived features to tweet data."""
        features = {}
        
        content = tweet.get('content', '').lower()
        hashtags = tweet.get('hashtags', [])
        engagement = tweet.get('engagement_metrics', {})
        
        # Market relevance score
        features['market_relevance_score'] = self._calculate_market_relevance_score(content, hashtags)
        
        # Engagement score
        features['engagement_score'] = self._calculate_engagement_score(engagement)
        
        # Sentiment indicators
        features['sentiment_indicators'] = self._extract_sentiment_indicators(content)
        
        # Time-based features
        timestamp = tweet.get('timestamp', '')
        features.update(self._extract_time_features(timestamp))
        
        # Content features
        features.update(self._extract_content_features(content))
        
        return features
    
    def _calculate_market_relevance_score(self, content: str, hashtags: List[str]) -> float:
        """Calculate market relevance score."""
        score = 0.0
        
        # Check for market terms in content
        for category, terms in self.market_terms.items():
            for term in terms:
                if term in content:
                    score += 0.1
        
        # Check for market hashtags
        market_hashtags = ['#nifty50', '#sensex', '#banknifty', '#stockmarket', '#trading']
        for hashtag in hashtags:
            if hashtag in market_hashtags:
                score += 0.2
        
        # Check for stock symbols (basic pattern)
        stock_symbols = re.findall(r'\$[A-Z]{2,5}', content)
        score += len(stock_symbols) * 0.1
        
        return min(1.0, score)
    
    def _calculate_engagement_score(self, engagement: Dict[str, int]) -> float:
        """Calculate engagement score."""
        likes = engagement.get('likes', 0)
        retweets = engagement.get('retweets', 0)
        replies = engagement.get('replies', 0)
        
        # Weighted engagement score
        score = (likes * 1.0 + retweets * 2.0 + replies * 3.0) / 100.0
        
        return min(1.0, score)
    
    def _extract_sentiment_indicators(self, content: str) -> Dict[str, int]:
        """Extract sentiment indicators from content."""
        indicators = {
            'positive_words': 0,
            'negative_words': 0,
            'neutral_words': 0
        }
        
        positive_words = ['bullish', 'buy', 'pump', 'moon', 'profit', 'gain', 'rise', 'up', 'good', 'great']
        negative_words = ['bearish', 'sell', 'dump', 'crash', 'loss', 'fall', 'down', 'bad', 'terrible']
        
        content_lower = content.lower()
        
        for word in positive_words:
            indicators['positive_words'] += content_lower.count(word)
        
        for word in negative_words:
            indicators['negative_words'] += content_lower.count(word)
        
        return indicators
    
    def _extract_time_features(self, timestamp: str) -> Dict[str, Any]:
        """Extract time-based features."""
        features = {}
        
        try:
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            
            features['hour'] = dt.hour
            features['day_of_week'] = dt.weekday()
            features['is_weekend'] = dt.weekday() >= 5
            features['is_market_hours'] = 9 <= dt.hour <= 15  # Indian market hours
            
        except Exception:
            features['hour'] = 0
            features['day_of_week'] = 0
            features['is_weekend'] = False
            features['is_market_hours'] = False
        
        return features
    
    def _extract_content_features(self, content: str) -> Dict[str, Any]:
        """Extract content-based features."""
        features = {}
        
        features['word_count'] = len(content.split())
        features['char_count'] = len(content)
        features['has_question'] = '?' in content
        features['has_exclamation'] = '!' in content
        features['has_numbers'] = bool(re.search(r'\d', content))
        features['has_uppercase'] = bool(re.search(r'[A-Z]', content))
        
        # Count specific patterns
        features['stock_mentions'] = len(re.findall(r'\$[A-Z]{2,5}', content))
        features['percentage_mentions'] = len(re.findall(r'\d+%', content))
        features['price_mentions'] = len(re.findall(r'₹\d+', content))
        
        return features
    
    def clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean a pandas DataFrame of tweets."""
        perf_logger.start_timer("dataframe_cleaning")
        
        # Convert to list of dictionaries
        tweets = df.to_dict('records')
        
        # Clean tweets
        cleaned_tweets = self.clean_tweet_data(tweets)
        
        # Convert back to DataFrame
        cleaned_df = pd.DataFrame(cleaned_tweets)
        
        # Remove duplicates if specified
        if self.cleaning_rules['remove_duplicates']:
            initial_count = len(cleaned_df)
            cleaned_df = cleaned_df.drop_duplicates(subset=['content_hash'], keep='first')
            removed_count = initial_count - len(cleaned_df)
            logger.info(f"Removed {removed_count} duplicate tweets")
        
        perf_logger.end_timer("dataframe_cleaning")
        
        return cleaned_df
    
    def get_cleaning_report(self, original_count: int, cleaned_count: int) -> str:
        """Generate cleaning report."""
        report = []
        report.append("=== Data Cleaning Report ===")
        report.append(f"Original tweets: {original_count}")
        report.append(f"Cleaned tweets: {cleaned_count}")
        report.append(f"Removed tweets: {original_count - cleaned_count}")
        report.append(f"Retention rate: {cleaned_count/original_count:.2%}")
        
        return "\n".join(report)
