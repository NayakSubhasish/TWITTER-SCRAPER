"""
Sample data generator for testing and demonstration purposes.
"""

import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any


def generate_sample_tweets(count: int = 100) -> List[Dict[str, Any]]:
    """Generate sample tweet data for testing."""
    
    # Sample usernames
    usernames = [
        'trader_john', 'market_analyst', 'nifty_trader', 'sensex_watcher',
        'stock_guru', 'finance_expert', 'trading_pro', 'market_insider',
        'bull_market', 'bear_trader', 'swing_trader', 'day_trader'
    ]
    
    # Sample content templates
    content_templates = [
        "Great analysis on #{hashtag}! {sentiment} signal strong!",
        "Market looking {sentiment} today. #{hashtag} showing good momentum.",
        "Technical analysis suggests {sentiment} trend for #{hashtag}",
        "Fundamental analysis indicates {sentiment} outlook for #{hashtag}",
        "Volume analysis shows {sentiment} sentiment in #{hashtag}",
        "Price action confirms {sentiment} bias for #{hashtag}",
        "Support/resistance levels favor {sentiment} move in #{hashtag}",
        "Market sentiment turning {sentiment} for #{hashtag}",
        "Institutional flow suggests {sentiment} trend in #{hashtag}",
        "Options data indicates {sentiment} positioning in #{hashtag}"
    ]
    
    # Market hashtags
    hashtags = ['nifty50', 'sensex', 'banknifty', 'stockmarket', 'trading', 'investing']
    
    # Sentiment words
    sentiment_words = {
        'positive': ['bullish', 'positive', 'strong', 'good', 'excellent', 'amazing'],
        'negative': ['bearish', 'negative', 'weak', 'bad', 'terrible', 'awful'],
        'neutral': ['neutral', 'mixed', 'uncertain', 'waiting', 'watching']
    }
    
    tweets = []
    
    for i in range(count):
        # Random timestamp within last 24 hours
        timestamp = datetime.now() - timedelta(
            hours=random.randint(0, 24),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59)
        )
        
        # Random username
        username = random.choice(usernames)
        
        # Random hashtag
        hashtag = random.choice(hashtags)
        
        # Random sentiment
        sentiment_type = random.choice(['positive', 'negative', 'neutral'])
        sentiment = random.choice(sentiment_words[sentiment_type])
        
        # Generate content
        content = random.choice(content_templates).format(
            hashtag=hashtag,
            sentiment=sentiment
        )
        
        # Generate engagement metrics
        base_engagement = random.randint(1, 100)
        engagement_metrics = {
            'likes': random.randint(0, base_engagement),
            'retweets': random.randint(0, base_engagement // 2),
            'replies': random.randint(0, base_engagement // 4),
            'views': random.randint(base_engagement, base_engagement * 10)
        }
        
        # Extract hashtags and mentions
        tweet_hashtags = [f'#{hashtag}']
        mentions = []
        
        # Add random mentions
        if random.random() < 0.3:
            mentions.append(f'@{random.choice(usernames)}')
        
        # Create tweet
        tweet = {
            'username': username,
            'timestamp': timestamp.isoformat(),
            'content': content,
            'engagement_metrics': engagement_metrics,
            'hashtags': tweet_hashtags,
            'mentions': mentions,
            'collected_at': datetime.now().isoformat(),
            'content_hash': f'hash_{i}'
        }
        
        tweets.append(tweet)
    
    return tweets


def generate_sample_analysis_data(count: int = 100) -> List[Dict[str, Any]]:
    """Generate sample analysis data."""
    
    analysis_data = []
    
    for i in range(count):
        # Generate random sentiment scores
        sentiment_score = random.uniform(-1, 1)
        confidence = random.uniform(0.3, 1.0)
        
        # Generate market relevance
        market_relevance = random.uniform(0, 1)
        
        # Generate engagement score
        engagement_score = random.uniform(0, 1)
        
        # Generate linguistic features
        word_count = random.randint(5, 50)
        char_count = random.randint(20, 280)
        
        analysis = {
            'tweet_id': i,
            'username': f'user_{i}',
            'timestamp': (datetime.now() - timedelta(hours=random.randint(0, 24))).isoformat(),
            'content': f'Sample tweet content {i}',
            'vader_positive': random.uniform(0, 1),
            'vader_negative': random.uniform(0, 1),
            'vader_neutral': random.uniform(0, 1),
            'vader_compound': sentiment_score,
            'textblob_polarity': sentiment_score,
            'textblob_subjectivity': random.uniform(0, 1),
            'financial_sentiment': sentiment_score,
            'combined_sentiment': sentiment_score,
            'sentiment_confidence': confidence,
            'market_relevance_score': market_relevance,
            'engagement_score': engagement_score,
            'word_count': word_count,
            'char_count': char_count,
            'avg_word_length': char_count / word_count,
            'exclamation_count': random.randint(0, 3),
            'question_count': random.randint(0, 2),
            'hashtag_count': random.randint(0, 5),
            'mention_count': random.randint(0, 3),
            'uppercase_ratio': random.uniform(0, 0.5),
            'has_numbers': random.choice([0, 1]),
            'has_urls': random.choice([0, 1]),
            'emotional_words': random.randint(0, 3)
        }
        
        analysis_data.append(analysis)
    
    return analysis_data


def generate_sample_signals(count: int = 100) -> List[Dict[str, Any]]:
    """Generate sample signal data."""
    
    signals = []
    
    for i in range(count):
        # Generate random signal
        signal_value = random.uniform(-1, 1)
        
        # Determine signal type based on value
        if signal_value > 0.3:
            signal_type = 'strong_bullish'
        elif signal_value > 0.1:
            signal_type = 'bullish'
        elif signal_value < -0.3:
            signal_type = 'strong_bearish'
        elif signal_value < -0.1:
            signal_type = 'bearish'
        else:
            signal_type = 'neutral'
        
        # Generate confidence
        confidence = random.uniform(0.5, 1.0)
        
        signal = {
            'timestamp': (datetime.now() - timedelta(hours=random.randint(0, 24))).isoformat(),
            'signal': signal_value,
            'confidence': confidence,
            'confidence_lower': signal_value - confidence * 0.1,
            'confidence_upper': signal_value + confidence * 0.1,
            'signal_strength': abs(signal_value),
            'signal_consistency': random.uniform(0.6, 1.0),
            'signal_type': signal_type,
            'signal_direction': 'bullish' if signal_value > 0 else 'bearish' if signal_value < 0 else 'neutral',
            'signal_magnitude': 'high' if abs(signal_value) > 0.5 else 'medium' if abs(signal_value) > 0.2 else 'low',
            'market_relevance': random.uniform(0, 1),
            'sentiment_score': signal_value
        }
        
        signals.append(signal)
    
    return signals


def save_sample_data():
    """Save sample data to files."""
    
    # Generate sample data
    tweets = generate_sample_tweets(200)
    analysis_data = generate_sample_analysis_data(200)
    signals = generate_sample_signals(200)
    
    # Save to files
    with open('data/sample_tweets.json', 'w') as f:
        json.dump(tweets, f, indent=2, default=str)
    
    with open('data/sample_analysis.json', 'w') as f:
        json.dump(analysis_data, f, indent=2, default=str)
    
    with open('data/sample_signals.json', 'w') as f:
        json.dump(signals, f, indent=2, default=str)
    
    print("Sample data generated and saved:")
    print(f"- {len(tweets)} sample tweets")
    print(f"- {len(analysis_data)} sample analysis records")
    print(f"- {len(signals)} sample signals")


if __name__ == "__main__":
    save_sample_data()
