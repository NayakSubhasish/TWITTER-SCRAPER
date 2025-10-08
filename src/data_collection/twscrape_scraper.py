"""
Twitter/X data scraper using twscrape for market intelligence collection.
This is a more reliable alternative to Selenium-based scraping.
"""

import asyncio
import time
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json

from twscrape import API
from twscrape.logger import set_log_level

from ..utils.config import config
from ..utils.logger import logger, perf_logger
from ..utils.helpers import DataValidator, TextProcessor, TimeUtils


class TwscrapeTwitterScraper:
    """Twitter scraper using twscrape library for reliable data collection."""
    
    def __init__(self):
        """Initialize the twscrape-based Twitter scraper."""
        self.config = config
        self.api = None
        self.collected_tweets = []
        self.rate_limits = self.config.get_rate_limits()
        
        # Set log level to reduce twscrape verbosity
        set_log_level("WARNING")
        
    async def __aenter__(self):
        """Async context manager entry."""
        await self._setup_api()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self._cleanup()
        
    async def _setup_api(self):
        """Set up the twscrape API."""
        try:
            # Initialize API without accounts (for public data)
            self.api = API()
            logger.info("Twscrape API initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize twscrape API: {e}")
            raise
    
    async def _cleanup(self):
        """Clean up resources."""
        if self.api:
            # Close any open connections
            pass
        logger.info("Twscrape API cleanup completed")
    
    async def _random_delay(self, min_delay: float = 1.0, max_delay: float = 3.0):
        """Add random delay to avoid rate limiting."""
        if self.config.get('data_collection.anti_bot.random_delays', True):
            delay = min_delay + (max_delay - min_delay) * (hash(str(time.time())) % 100) / 100
            await asyncio.sleep(delay)
    
    async def collect_tweets(self, hashtags: List[str], max_tweets_per_hashtag: int = 100) -> List[Dict[str, Any]]:
        """Collect tweets for given hashtags using twscrape."""
        perf_logger.start_timer("tweet_collection")
        self.collected_tweets = []
        
        try:
            for hashtag in hashtags:
                logger.info(f"Starting collection for hashtag: {hashtag}")
                await self._collect_hashtag_tweets(hashtag, max_tweets_per_hashtag)
                await self._random_delay(2, 5)  # Delay between hashtags
            
            # Remove duplicates
            unique_tweets = self._remove_duplicates(self.collected_tweets)
            logger.info(f"Removed {len(self.collected_tweets) - len(unique_tweets)} duplicate tweets")
            
            logger.info(f"Total tweets collected: {len(unique_tweets)}")
            perf_logger.end_timer("tweet_collection")
            
            return unique_tweets
            
        except Exception as e:
            logger.error(f"Error during tweet collection: {e}")
            perf_logger.end_timer("tweet_collection")
            raise
    
    async def _collect_hashtag_tweets(self, hashtag: str, max_tweets: int):
        """Collect tweets for a specific hashtag."""
        try:
            logger.info(f"Searching for hashtag: {hashtag}")
            
            # Search for tweets with the hashtag
            search_query = f"{hashtag} lang:en -is:retweet"
            tweets_collected = 0
            
            try:
                # Use twscrape search functionality
                async for tweet in self.api.search(search_query, limit=max_tweets):
                    if tweets_collected >= max_tweets:
                        break
                        
                    tweet_data = self._extract_tweet_data(tweet)
                    if tweet_data:
                        self.collected_tweets.append(tweet_data)
                        tweets_collected += 1
                        
                        # Add delay between tweets to avoid rate limiting
                        await self._random_delay(0.5, 1.5)
                        
                        if tweets_collected % 10 == 0:
                            logger.info(f"Collected {tweets_collected} tweets for {hashtag}")
                
                logger.info(f"Collected {tweets_collected} tweets for {hashtag}")
                
            except Exception as search_error:
                logger.warning(f"Search failed for {hashtag}: {search_error}")
                # Try alternative search approach
                await self._alternative_search(hashtag, max_tweets)
                
        except Exception as e:
            logger.error(f"Error collecting tweets for {hashtag}: {e}")
    
    async def _alternative_search(self, hashtag: str, max_tweets: int):
        """Alternative search method if primary search fails."""
        try:
            # Try searching without language filter
            search_query = f"{hashtag} -is:retweet"
            tweets_collected = 0
            
            async for tweet in self.api.search(search_query, limit=max_tweets):
                if tweets_collected >= max_tweets:
                    break
                    
                tweet_data = self._extract_tweet_data(tweet)
                if tweet_data:
                    self.collected_tweets.append(tweet_data)
                    tweets_collected += 1
                    await self._random_delay(0.5, 1.5)
            
            logger.info(f"Alternative search collected {tweets_collected} tweets for {hashtag}")
            
        except Exception as e:
            logger.warning(f"Alternative search also failed for {hashtag}: {e}")
    
    def _extract_tweet_data(self, tweet) -> Optional[Dict[str, Any]]:
        """Extract data from a twscrape tweet object."""
        try:
            # Extract basic tweet information
            tweet_data = {
                'username': getattr(tweet, 'user', {}).get('username', 'unknown'),
                'timestamp': tweet.date.isoformat() if hasattr(tweet, 'date') and tweet.date else datetime.now().isoformat(),
                'content': tweet.rawContent if hasattr(tweet, 'rawContent') else str(tweet),
                'engagement_metrics': {
                    'likes': getattr(tweet, 'likeCount', 0),
                    'retweets': getattr(tweet, 'retweetCount', 0),
                    'replies': getattr(tweet, 'replyCount', 0),
                    'quotes': getattr(tweet, 'quoteCount', 0)
                },
                'hashtags': self._extract_hashtags_from_content(tweet.rawContent if hasattr(tweet, 'rawContent') else str(tweet)),
                'mentions': self._extract_mentions_from_content(tweet.rawContent if hasattr(tweet, 'rawContent') else str(tweet)),
                'collected_at': datetime.now().isoformat(),
                'tweet_id': getattr(tweet, 'id', None),
                'url': f"https://twitter.com/{getattr(tweet, 'user', {}).get('username', 'unknown')}/status/{getattr(tweet, 'id', 'unknown')}",
                'is_retweet': getattr(tweet, 'isRetweet', False),
                'is_quote': getattr(tweet, 'isQuote', False),
                'language': getattr(tweet, 'lang', 'en'),
                'source': 'twscrape'
            }
            
            # Validate the extracted data
            if DataValidator.validate_tweet_data(tweet_data):
                return tweet_data
            else:
                logger.warning(f"Invalid tweet data extracted: {tweet_data.get('tweet_id', 'unknown')}")
                return None
                
        except Exception as e:
            logger.error(f"Error extracting tweet data: {e}")
            return None
    
    def _extract_hashtags_from_content(self, content: str) -> List[str]:
        """Extract hashtags from tweet content."""
        try:
            return TextProcessor.extract_hashtags(content)
        except:
            return []
    
    def _extract_mentions_from_content(self, content: str) -> List[str]:
        """Extract mentions from tweet content."""
        try:
            return TextProcessor.extract_mentions(content)
        except:
            return []
    
    def _remove_duplicates(self, tweets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate tweets based on content similarity."""
        if not tweets:
            return []
        
        unique_tweets = []
        seen_contents = set()
        
        for tweet in tweets:
            content = tweet.get('content', '').strip().lower()
            if content and content not in seen_contents:
                seen_contents.add(content)
                unique_tweets.append(tweet)
        
        return unique_tweets
    
    async def get_trending_topics(self, limit: int = 10) -> List[str]:
        """Get trending topics (if available)."""
        try:
            # This would require additional twscrape functionality
            # For now, return some common financial hashtags
            return [
                "#nifty50", "#sensex", "#banknifty", "#stockmarket", 
                "#trading", "#investing", "#intraday", "#stocks"
            ][:limit]
        except Exception as e:
            logger.error(f"Error getting trending topics: {e}")
            return []
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the collection process."""
        return {
            'total_tweets_collected': len(self.collected_tweets),
            'unique_tweets': len(set(tweet.get('tweet_id', '') for tweet in self.collected_tweets)),
            'collection_timestamp': datetime.now().isoformat(),
            'rate_limits': self.rate_limits
        }


# Synchronous wrapper for compatibility with existing code
class TwscrapeTwitterScraperSync:
    """Synchronous wrapper for the async twscrape scraper."""
    
    def __init__(self):
        """Initialize the synchronous wrapper."""
        self.async_scraper = TwscrapeTwitterScraper()
        
    def __enter__(self):
        """Context manager entry."""
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        pass
        
    def collect_tweets(self, hashtags: List[str], max_tweets_per_hashtag: int = 100) -> List[Dict[str, Any]]:
        """Collect tweets synchronously."""
        try:
            # Run the async method in a new event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                return loop.run_until_complete(
                    self._collect_tweets_async(hashtags, max_tweets_per_hashtag)
                )
            finally:
                loop.close()
                
        except Exception as e:
            logger.error(f"Error in synchronous tweet collection: {e}")
            return []
    
    async def _collect_tweets_async(self, hashtags: List[str], max_tweets_per_hashtag: int) -> List[Dict[str, Any]]:
        """Async method to collect tweets."""
        async with self.async_scraper as scraper:
            return await scraper.collect_tweets(hashtags, max_tweets_per_hashtag)
