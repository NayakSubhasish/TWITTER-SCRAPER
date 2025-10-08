"""
Twitter/X data scraper using Selenium for market intelligence collection.
"""

import time
import random
import json
from typing import List, Dict, Any, Optional, Generator
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
import undetected_chromedriver as uc
from fake_useragent import UserAgent
import chromedriver_autoinstaller

from ..utils.config import config
from ..utils.logger import logger, perf_logger
from ..utils.helpers import DataValidator, TextProcessor, TimeUtils


class TwitterScraper:
    """Twitter/X scraper for collecting market intelligence data."""
    
    def __init__(self):
        """Initialize the Twitter scraper."""
        self.config = config
        self.driver = None
        self.collected_tweets = []
        self.rate_limits = self.config.get_rate_limits()
        self.browser_config = self.config.get_browser_config()
        self.ua = UserAgent()
        
    def _setup_driver(self) -> webdriver.Chrome:
        """Set up Chrome driver with anti-detection measures."""
        try:
            # Auto-install matching ChromeDriver
            chromedriver_autoinstaller.install()
            
            # Use undetected Chrome driver to avoid detection
            options = uc.ChromeOptions()
            
            # Basic options
            if self.browser_config.get('headless', True):
                options.add_argument('--headless')
            
            options.add_argument(f'--window-size={self.browser_config.get("window_size", [1920, 1080])[0]},{self.browser_config.get("window_size", [1920, 1080])[1]}')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            # Remove experimental options that may cause compatibility issues
            # options.add_experimental_option("excludeSwitches", ["enable-automation"])
            # options.add_experimental_option('useAutomationExtension', False)
            
            # Random user agent
            if self.config.get('data_collection.anti_bot.rotate_user_agents', True):
                user_agent = self.ua.random
                options.add_argument(f'--user-agent={user_agent}')
            
            # Additional stealth options
            options.add_argument('--disable-extensions')
            options.add_argument('--disable-plugins')
            options.add_argument('--disable-images')
            options.add_argument('--disable-web-security')
            options.add_argument('--allow-running-insecure-content')
            options.add_argument('--disable-features=VizDisplayCompositor')
            # Remove disable-javascript as it can cause issues
            # options.add_argument('--disable-javascript')
            
            # Create driver with version auto-detection
            self.driver = uc.Chrome(options=options, version_main=None)
            
            # Execute script to remove webdriver property
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Chrome driver initialized successfully")
            return self.driver
            
        except Exception as e:
            logger.error(f"Failed to initialize Chrome driver: {e}")
            # Try fallback with different options
            try:
                logger.info("Attempting fallback Chrome driver setup...")
                options = uc.ChromeOptions()
                options.add_argument('--headless')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                
                self.driver = uc.Chrome(options=options, version_main=None)
                logger.info("Fallback Chrome driver initialized successfully")
                return self.driver
                
            except Exception as fallback_error:
                logger.error(f"Fallback Chrome driver also failed: {fallback_error}")
                raise Exception(f"Chrome driver initialization failed. Please ensure Chrome browser is installed and up to date. Original error: {e}")
    
    def _random_delay(self, min_delay: float = 1.0, max_delay: float = 3.0):
        """Add random delay to avoid detection."""
        if self.config.get('data_collection.anti_bot.random_delays', True):
            delay = random.uniform(min_delay, max_delay)
            time.sleep(delay)
    
    def _scroll_page(self, scrolls: int = 3):
        """Scroll page to load more content."""
        try:
            for i in range(scrolls):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                self._random_delay(2, 4)
                
                # Check for "Show more" button and click it
                try:
                    show_more_button = self.driver.find_element(By.XPATH, "//span[contains(text(), 'Show more')]")
                    if show_more_button.is_displayed():
                        self.driver.execute_script("arguments[0].click();", show_more_button)
                        self._random_delay(1, 2)
                except NoSuchElementException:
                    pass
                    
        except Exception as e:
            logger.warning(f"Error during scrolling: {e}")
    
    def _extract_tweet_data(self, tweet_element) -> Optional[Dict[str, Any]]:
        """Extract data from a single tweet element."""
        try:
            # Extract username
            username_element = tweet_element.find_element(By.XPATH, ".//div[@data-testid='User-Name']//a")
            username = username_element.get_attribute('href').split('/')[-1]
            
            # Extract timestamp
            time_element = tweet_element.find_element(By.XPATH, ".//time")
            timestamp_str = time_element.get_attribute('datetime')
            timestamp = TimeUtils.parse_twitter_timestamp(timestamp_str)
            
            # Extract content
            content_element = tweet_element.find_element(By.XPATH, ".//div[@data-testid='tweetText']")
            content = content_element.text
            
            # Extract engagement metrics
            engagement_metrics = self._extract_engagement_metrics(tweet_element)
            
            # Extract hashtags and mentions
            hashtags = TextProcessor.extract_hashtags(content)
            mentions = TextProcessor.extract_mentions(content)
            
            # Create tweet data
            tweet_data = {
                'username': username,
                'timestamp': timestamp.isoformat(),
                'content': content,
                'engagement_metrics': engagement_metrics,
                'hashtags': hashtags,
                'mentions': mentions,
                'collected_at': datetime.now().isoformat(),
                'content_hash': TextProcessor.calculate_text_hash(content)
            }
            
            # Validate tweet data
            if DataValidator.validate_tweet_data(tweet_data):
                return tweet_data
            else:
                logger.warning(f"Invalid tweet data for user: {username}")
                return None
                
        except Exception as e:
            logger.warning(f"Error extracting tweet data: {e}")
            return None
    
    def _extract_engagement_metrics(self, tweet_element) -> Dict[str, int]:
        """Extract engagement metrics from tweet element."""
        metrics = {'likes': 0, 'retweets': 0, 'replies': 0, 'views': 0}
        
        try:
            # Likes
            likes_element = tweet_element.find_element(By.XPATH, ".//div[@data-testid='like']//span")
            likes_text = likes_element.text
            metrics['likes'] = self._parse_engagement_number(likes_text)
            
            # Retweets
            retweet_element = tweet_element.find_element(By.XPATH, ".//div[@data-testid='retweet']//span")
            retweet_text = retweet_element.text
            metrics['retweets'] = self._parse_engagement_number(retweet_text)
            
            # Replies
            reply_element = tweet_element.find_element(By.XPATH, ".//div[@data-testid='reply']//span")
            reply_text = reply_element.text
            metrics['replies'] = self._parse_engagement_number(reply_text)
            
        except NoSuchElementException:
            logger.debug("Some engagement metrics not found")
        except Exception as e:
            logger.warning(f"Error extracting engagement metrics: {e}")
        
        return metrics
    
    def _parse_engagement_number(self, text: str) -> int:
        """Parse engagement number from text (e.g., '1.2K' -> 1200)."""
        if not text or text == '':
            return 0
        
        text = text.replace(',', '').upper()
        
        if 'K' in text:
            return int(float(text.replace('K', '')) * 1000)
        elif 'M' in text:
            return int(float(text.replace('M', '')) * 1000000)
        elif 'B' in text:
            return int(float(text.replace('B', '')) * 1000000000)
        else:
            try:
                return int(text)
            except ValueError:
                return 0
    
    def _search_hashtag(self, hashtag: str, max_tweets: int = 500) -> List[Dict[str, Any]]:
        """Search for tweets with specific hashtag."""
        tweets = []
        
        try:
            # Construct search URL
            search_url = f"https://twitter.com/search?q={hashtag}&src=hashtag_click&f=live"
            logger.info(f"Searching for hashtag: {hashtag}")
            
            self.driver.get(search_url)
            self._random_delay(3, 5)
            
            # Wait for tweets to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//article[@data-testid='tweet']"))
            )
            
            # Scroll and collect tweets
            scroll_count = 0
            max_scrolls = 20
            
            while len(tweets) < max_tweets and scroll_count < max_scrolls:
                # Find tweet elements
                tweet_elements = self.driver.find_elements(By.XPATH, "//article[@data-testid='tweet']")
                
                for tweet_element in tweet_elements:
                    if len(tweets) >= max_tweets:
                        break
                    
                    tweet_data = self._extract_tweet_data(tweet_element)
                    if tweet_data:
                        # Check if tweet is within time window
                        tweet_time = datetime.fromisoformat(tweet_data['timestamp'])
                        if TimeUtils.is_within_timeframe(tweet_time, "24h"):
                            tweets.append(tweet_data)
                            logger.debug(f"Collected tweet from {tweet_data['username']}")
                
                # Scroll for more tweets
                self._scroll_page(2)
                scroll_count += 1
                
                # Rate limiting
                self._random_delay(
                    self.rate_limits.get('delay_between_requests', 2),
                    self.rate_limits.get('delay_between_requests', 2) + 1
                )
            
            logger.info(f"Collected {len(tweets)} tweets for hashtag {hashtag}")
            
        except TimeoutException:
            logger.warning(f"Timeout while searching for hashtag: {hashtag}")
        except Exception as e:
            logger.error(f"Error searching hashtag {hashtag}: {e}")
        
        return tweets
    
    def collect_tweets(self, hashtags: Optional[List[str]] = None, max_tweets_per_hashtag: int = 500) -> List[Dict[str, Any]]:
        """Collect tweets for specified hashtags."""
        if hashtags is None:
            hashtags = self.config.get_hashtags()
        
        all_tweets = []
        perf_logger.start_timer("tweet_collection")
        
        try:
            # Setup driver
            self._setup_driver()
            
            for hashtag in hashtags:
                logger.info(f"Starting collection for hashtag: {hashtag}")
                
                try:
                    tweets = self._search_hashtag(hashtag, max_tweets_per_hashtag)
                    all_tweets.extend(tweets)
                    
                    # Rate limiting between hashtags
                    self._random_delay(5, 10)
                    
                except Exception as e:
                    logger.error(f"Error collecting tweets for {hashtag}: {e}")
                    continue
            
            # Remove duplicates based on content hash
            unique_tweets = self._remove_duplicates(all_tweets)
            
            logger.info(f"Total tweets collected: {len(unique_tweets)}")
            perf_logger.end_timer("tweet_collection")
            
            return unique_tweets
            
        except Exception as e:
            logger.error(f"Error during tweet collection: {e}")
            return []
        finally:
            self._cleanup()
    
    def _remove_duplicates(self, tweets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate tweets based on content hash."""
        seen_hashes = set()
        unique_tweets = []
        
        for tweet in tweets:
            content_hash = tweet.get('content_hash')
            if content_hash not in seen_hashes:
                seen_hashes.add(content_hash)
                unique_tweets.append(tweet)
        
        logger.info(f"Removed {len(tweets) - len(unique_tweets)} duplicate tweets")
        return unique_tweets
    
    def _cleanup(self):
        """Clean up resources."""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Driver cleanup completed")
            except Exception as e:
                logger.warning(f"Error during driver cleanup: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self._cleanup()


class StreamingTwitterScraper(TwitterScraper):
    """Streaming version of Twitter scraper for real-time data collection."""
    
    def __init__(self):
        """Initialize streaming scraper."""
        super().__init__()
        self.is_streaming = False
    
    def start_streaming(self, hashtags: Optional[List[str]] = None, callback=None):
        """Start streaming tweets."""
        if hashtags is None:
            hashtags = self.config.get_hashtags()
        
        self.is_streaming = True
        logger.info("Starting streaming tweet collection")
        
        try:
            self._setup_driver()
            
            while self.is_streaming:
                for hashtag in hashtags:
                    if not self.is_streaming:
                        break
                    
                    tweets = self._search_hashtag(hashtag, 50)  # Smaller batches for streaming
                    
                    if callback and tweets:
                        callback(tweets)
                    
                    self._random_delay(30, 60)  # Longer delays for streaming
                
        except Exception as e:
            logger.error(f"Error in streaming: {e}")
        finally:
            self._cleanup()
    
    def stop_streaming(self):
        """Stop streaming tweets."""
        self.is_streaming = False
        logger.info("Stopping streaming tweet collection")
