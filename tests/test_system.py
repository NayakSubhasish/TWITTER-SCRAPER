"""
Test suite for the Market Intelligence System.
"""

import unittest
import pandas as pd
import numpy as np
from datetime import datetime
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.utils.helpers import DataValidator, TextProcessor, TimeUtils
from src.data_processing.data_cleaner import DataCleaner
from src.data_processing.deduplication import DeduplicationEngine
from src.analysis.text_analyzer import TextAnalyzer
from src.analysis.signal_generator import SignalGenerator


class TestDataValidator(unittest.TestCase):
    """Test data validation functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.validator = DataValidator()
        self.sample_tweet = {
            'username': 'test_user',
            'timestamp': '2024-01-01T12:00:00Z',
            'content': 'This is a test tweet about #nifty50 market analysis',
            'engagement_metrics': {'likes': 10, 'retweets': 5, 'replies': 2}
        }
    
    def test_validate_tweet_data(self):
        """Test tweet data validation."""
        self.assertTrue(self.validator.validate_tweet_data(self.sample_tweet))
        
        # Test invalid tweet
        invalid_tweet = {'username': 'test'}
        self.assertFalse(self.validator.validate_tweet_data(invalid_tweet))
    
    def test_validate_hashtag(self):
        """Test hashtag validation."""
        self.assertTrue(self.validator.validate_hashtag('#nifty50'))
        self.assertFalse(self.validator.validate_hashtag('nifty50'))
        self.assertFalse(self.validator.validate_hashtag('#'))


class TestTextProcessor(unittest.TestCase):
    """Test text processing functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.processor = TextProcessor()
        self.sample_text = "This is a test tweet about #nifty50 and @user123 with http://example.com"
    
    def test_clean_text(self):
        """Test text cleaning."""
        cleaned = self.processor.clean_text(self.sample_text)
        self.assertNotIn('http://example.com', cleaned)
        self.assertIn('#nifty50', cleaned)
    
    def test_extract_hashtags(self):
        """Test hashtag extraction."""
        hashtags = self.processor.extract_hashtags(self.sample_text)
        self.assertIn('#nifty50', hashtags)
    
    def test_extract_mentions(self):
        """Test mention extraction."""
        mentions = self.processor.extract_mentions(self.sample_text)
        self.assertIn('@user123', mentions)
    
    def test_calculate_text_hash(self):
        """Test text hash calculation."""
        hash1 = self.processor.calculate_text_hash("Hello world")
        hash2 = self.processor.calculate_text_hash("Hello world")
        hash3 = self.processor.calculate_text_hash("Different text")
        
        self.assertEqual(hash1, hash2)
        self.assertNotEqual(hash1, hash3)


class TestDataCleaner(unittest.TestCase):
    """Test data cleaning functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.cleaner = DataCleaner()
        self.sample_tweets = [
            {
                'username': 'user1',
                'timestamp': '2024-01-01T12:00:00Z',
                'content': 'Great analysis on #nifty50! 📈',
                'engagement_metrics': {'likes': 10, 'retweets': 5, 'replies': 2},
                'hashtags': ['#nifty50'],
                'mentions': []
            },
            {
                'username': 'user2',
                'timestamp': '2024-01-01T12:01:00Z',
                'content': 'Short',
                'engagement_metrics': {'likes': 1, 'retweets': 0, 'replies': 0},
                'hashtags': [],
                'mentions': []
            }
        ]
    
    def test_clean_tweet_data(self):
        """Test tweet data cleaning."""
        cleaned_tweets = self.cleaner.clean_tweet_data(self.sample_tweets)
        
        # Should remove short tweets
        self.assertEqual(len(cleaned_tweets), 1)
        
        # Check derived features
        tweet = cleaned_tweets[0]
        self.assertIn('market_relevance_score', tweet)
        self.assertIn('engagement_score', tweet)
        self.assertIn('sentiment_indicators', tweet)


class TestDeduplicationEngine(unittest.TestCase):
    """Test deduplication functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.deduplicator = DeduplicationEngine()
        self.sample_tweets = [
            {
                'content': 'Great analysis on #nifty50!',
                'content_hash': 'hash1',
                'username': 'user1'
            },
            {
                'content': 'Great analysis on #nifty50!',
                'content_hash': 'hash1',
                'username': 'user2'
            },
            {
                'content': 'Different tweet about #sensex',
                'content_hash': 'hash2',
                'username': 'user3'
            }
        ]
    
    def test_exact_hash_deduplication(self):
        """Test exact hash deduplication."""
        unique_tweets, stats = self.deduplicator.deduplicate_tweets(
            self.sample_tweets, method='exact_hash'
        )
        
        self.assertEqual(len(unique_tweets), 2)
        self.assertEqual(stats['removed_count'], 1)


class TestTextAnalyzer(unittest.TestCase):
    """Test text analysis functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.analyzer = TextAnalyzer()
        self.sample_tweets = [
            {
                'username': 'user1',
                'timestamp': '2024-01-01T12:00:00Z',
                'content': 'Great bullish analysis on #nifty50! Buy signal strong!',
                'engagement_metrics': {'likes': 10, 'retweets': 5, 'replies': 2},
                'hashtags': ['#nifty50'],
                'mentions': []
            }
        ]
    
    def test_analyze_tweets(self):
        """Test tweet analysis."""
        analysis_results = self.analyzer.analyze_tweets(self.sample_tweets)
        
        self.assertFalse(analysis_results.empty)
        self.assertIn('combined_sentiment', analysis_results.columns)
        self.assertIn('market_relevance_score', analysis_results.columns)
        self.assertIn('financial_sentiment', analysis_results.columns)


class TestSignalGenerator(unittest.TestCase):
    """Test signal generation functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.signal_generator = SignalGenerator()
        self.sample_analysis = pd.DataFrame({
            'combined_sentiment': [0.5, -0.3, 0.8, 0.1],
            'sentiment_confidence': [0.8, 0.6, 0.9, 0.4],
            'market_relevance_score': [0.7, 0.5, 0.9, 0.3],
            'engagement_score': [0.6, 0.4, 0.8, 0.2]
        })
    
    def test_generate_signals(self):
        """Test signal generation."""
        signals = self.signal_generator.generate_signals(self.sample_analysis)
        
        self.assertFalse(signals.empty)
        self.assertIn('signal', signals.columns)
        self.assertIn('confidence', signals.columns)
        self.assertIn('signal_type', signals.columns)
    
    def test_aggregate_signals(self):
        """Test signal aggregation."""
        signals = self.signal_generator.generate_signals(self.sample_analysis)
        aggregated = self.signal_generator.aggregate_signals(signals, window='1h')
        
        self.assertFalse(aggregated.empty)
        self.assertIn('aggregated_signal', aggregated.columns)


class TestTimeUtils(unittest.TestCase):
    """Test time utility functions."""
    
    def test_parse_twitter_timestamp(self):
        """Test Twitter timestamp parsing."""
        timestamp = TimeUtils.parse_twitter_timestamp('2024-01-01T12:00:00Z')
        self.assertIsInstance(timestamp, datetime)
    
    def test_is_within_timeframe(self):
        """Test timeframe checking."""
        now = datetime.now()
        past_time = datetime(2024, 1, 1, 12, 0, 0)
        
        self.assertFalse(TimeUtils.is_within_timeframe(past_time, '1h'))
        self.assertTrue(TimeUtils.is_within_timeframe(now, '24h'))


if __name__ == '__main__':
    # Run tests
    unittest.main()
