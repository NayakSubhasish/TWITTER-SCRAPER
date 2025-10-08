"""
Real Twitter scraper using Selenium with cookies for authentication.
"""

import time
import random
import json
import os
from typing import List, Dict, Any
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import undetected_chromedriver as uc
import chromedriver_autoinstaller


class RealTwitterScraper:
    """Real Twitter scraper using Selenium with cookies."""
    
    def __init__(self):
        self.driver = None
        self.cookies = self._load_cookies()
    
    def _load_cookies(self) -> Dict[str, str]:
        """Load cookies from cookies.json file."""
        cookies_file = "cookies.json"
        
        if os.path.exists(cookies_file):
            try:
                with open(cookies_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    cookies = data.get('twitter_cookies', {})
                    print(f"✅ Loaded {len(cookies)} cookies from {cookies_file}")
                    return cookies
            except Exception as e:
                print(f"⚠️  Error loading cookies from {cookies_file}: {e}")
        
        # Fallback to hardcoded cookies if file doesn't exist
        print("⚠️  Using fallback cookies (consider creating cookies.json)")
        return {
            "__cf_bm": "fhlz6uRxqIxY5o19QR4GUEZRpyTMGrSFcCtxp8TAWGA-1759937229-1.0.1.1-J6mG4bmrtEuyQ9_wW7OI3woLNW5fspAQjrbe312xit7vMqHpvNPchPMYDYDkyQsGNfFzOMywuf7RNYAL7AsBd32bI6vqV1GUrSmNkSa27P4",
            "__cuid": "a95ff92a22f04915995a6e2aef9ec31d",
            "_twitter_sess": "BAh7BiIKZmxhc2hJQzonQWN0aW9uQ29udHJvbGxlcjo6Rmxhc2g6OkZsYXNo%250ASGFzaHsABjoKQHVzZWR7AA%253D%253D--1164b91ac812d853b877e93ddb612b7471bebc74",
            "auth_token": "89489109f687c02c6da2f0449809183d2c7ee858",
            "ct0": "6b5d8d21e741ae838e96efc82c2fba78e22cc924e33208b2bc073b03d4befd3e55ba1ffcb15363d9388eefc8e5525a2f1d3d2d0604ba0182a6862fec76d05b25658923be4f1d6c301d78eacd544ffca9",
            "external_referer": "padhuUp37zjgzgv1mFWxJ12Ozwit7owX|0|8e8t2xd8A2w%3D",
            "gt": "1975945823545339945",
            "guest_id": "v1%3A175621403900972202",
            "guest_id_ads": "v1%3A175621403900972202",
            "guest_id_marketing": "v1%3A175621403900972202",
            "IDE": "AHWqTUkird-mt0pSq5D7Hb8iZguvhQYPv0eJajK6hBVm_2Dt-lY78Bho9uBbrUBx",
            "kdt": "8ccBBRfBbKZUU6oAOgPK4eJRwRdI4m2FdzsKZDVJ",
            "lang": "en",
            "personalization_id": "v1_fgmAUSD4VWZx662I0HWc3w==",
            "twid": "u%3D1975946072225673216"
        }
    
    def __enter__(self):
        self._setup_driver()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self._cleanup()
    
    def _setup_driver(self):
        """Set up Chrome driver with cookies."""
        try:
            # Auto-install matching ChromeDriver
            chromedriver_autoinstaller.install()
            
            # Use undetected Chrome driver
            options = uc.ChromeOptions()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            self.driver = uc.Chrome(options=options, version_main=None)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            print("✅ Chrome driver initialized successfully")
            
            # Navigate to Twitter and add cookies
            self.driver.get("https://x.com")
            time.sleep(3)
            
            # Add cookies
            for name, value in self.cookies.items():
                try:
                    self.driver.add_cookie({
                        'name': name,
                        'value': value,
                        'domain': '.x.com'
                    })
                except Exception as e:
                    print(f"⚠️  Could not add cookie {name}: {e}")
            
            # Refresh to apply cookies
            self.driver.refresh()
            time.sleep(5)
            
            print("✅ Cookies added successfully")
            
        except Exception as e:
            print(f"❌ Failed to setup driver: {e}")
            raise
    
    def collect_tweets(self, hashtags: List[str], max_tweets_per_hashtag: int = 10) -> List[Dict[str, Any]]:
        """Collect real tweets from Twitter."""
        all_tweets = []
        
        for hashtag in hashtags:
            print(f"🔍 Searching for {hashtag} on Twitter...")
            tweets = self._search_hashtag(hashtag, max_tweets_per_hashtag)
            all_tweets.extend(tweets)
            print(f"✅ Found {len(tweets)} tweets for {hashtag}")
            
            # Add delay between searches
            time.sleep(random.uniform(3, 6))
        
        return all_tweets
    
    def _search_hashtag(self, hashtag: str, max_tweets: int) -> List[Dict[str, Any]]:
        """Search for tweets with a specific hashtag using Twitter's search bar."""
        tweets = []
        
        try:
            # Navigate to Twitter home page first
            print(f"🏠 Navigating to Twitter home page...")
            self.driver.get("https://x.com")
            time.sleep(5)
            
            # Try to find and use the search bar
            search_success = self._use_search_bar(hashtag)
            
            if search_success:
                print(f"✅ Successfully searched for {hashtag} using search bar")
                
                # Wait for search results to load
                time.sleep(3)
                
                # Try to find tweets on the page
                tweet_elements = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="tweet"]')
                
                if tweet_elements:
                    print(f"✅ Found {len(tweet_elements)} tweet elements")
                    
                    # Scroll to load more tweets
                    self._scroll_to_load_tweets(max_tweets)
                    
                    # Extract tweet data
                    tweet_elements = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="tweet"]')
                    
                    for i, tweet_element in enumerate(tweet_elements[:max_tweets]):
                        try:
                            tweet_data = self._extract_tweet_data(tweet_element, hashtag, i)
                            if tweet_data and self._is_relevant_tweet(tweet_data, hashtag):
                                tweets.append(tweet_data)
                        except Exception as e:
                            print(f"⚠️  Error extracting tweet {i}: {e}")
                            continue
                else:
                    print(f"⚠️  No tweet elements found after search")
            else:
                print(f"⚠️  Could not use search bar, trying fallback methods...")
                tweets = self._fallback_search(hashtag, max_tweets)
            
        except Exception as e:
            print(f"❌ Error searching {hashtag}: {e}")
        
        return tweets
    
    def _scroll_to_load_tweets(self, max_tweets: int):
        """Scroll to load more tweets with infinite scroll."""
        print(f"📜 Starting infinite scroll to load up to {max_tweets} tweets...")
        
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        scrolls = 0
        max_scrolls = max_tweets // 3  # More aggressive scrolling
        no_new_content_count = 0
        
        while scrolls < max_scrolls and no_new_content_count < 5:
            # Scroll down smoothly
            self.driver.execute_script("window.scrollTo({top: document.body.scrollHeight, behavior: 'smooth'});")
            time.sleep(3)  # Wait longer for content to load
            
            # Check if new content loaded
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                no_new_content_count += 1
                print(f"⚠️  No new content loaded (attempt {no_new_content_count}/5)")
                
                # Try scrolling to specific tweet elements to trigger loading
                try:
                    tweet_elements = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="tweet"]')
                    if tweet_elements:
                        # Scroll to the last tweet to trigger loading
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", tweet_elements[-1])
                        time.sleep(2)
                except:
                    pass
            else:
                no_new_content_count = 0
                print(f"✅ New content loaded! Height: {last_height} -> {new_height}")
            
            last_height = new_height
            scrolls += 1
            
            # Count current tweets
            current_tweets = len(self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="tweet"]'))
            print(f"📊 Scroll {scrolls}: Found {current_tweets} tweets so far")
            
            if current_tweets >= max_tweets:
                print(f"🎯 Target reached: {current_tweets} tweets found")
                break
        
        final_tweets = len(self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="tweet"]'))
        print(f"🏁 Scrolling complete: {final_tweets} tweets loaded after {scrolls} scrolls")
    
    def _extract_tweet_data(self, tweet_element, hashtag: str, index: int) -> Dict[str, Any]:
        """Extract data from a tweet element."""
        try:
            # Extract username
            username_element = tweet_element.find_element(By.CSS_SELECTOR, '[data-testid="User-Name"] a')
            username = username_element.get_attribute('href').split('/')[-1]
            
            # Extract tweet content
            content_element = tweet_element.find_element(By.CSS_SELECTOR, '[data-testid="tweetText"]')
            content = content_element.text
            
            # Extract timestamp
            time_element = tweet_element.find_element(By.CSS_SELECTOR, 'time')
            timestamp = time_element.get_attribute('datetime')
            
            # Extract engagement metrics
            engagement = self._extract_engagement_metrics(tweet_element)
            
            # Extract hashtags and mentions
            hashtags = self._extract_hashtags(content)
            mentions = self._extract_mentions(content)
            
            tweet_data = {
                "username": username,
                "timestamp": timestamp or datetime.now().isoformat(),
                "content": content,
                "engagement_metrics": engagement,
                "hashtags": hashtags,
                "mentions": mentions,
                "collected_at": datetime.now().isoformat(),
                "tweet_id": f"real_tweet_{hashtag.replace('#', '')}_{index}_{int(time.time())}",
                "source": "real_twitter_scraper"
            }
            
            return tweet_data
            
        except Exception as e:
            print(f"⚠️  Error extracting tweet data: {e}")
            return None
    
    def _extract_engagement_metrics(self, tweet_element) -> Dict[str, int]:
        """Extract engagement metrics from tweet element."""
        engagement = {"likes": 0, "retweets": 0, "replies": 0, "quotes": 0}
        
        try:
            # Try to find engagement buttons and extract counts
            like_button = tweet_element.find_element(By.CSS_SELECTOR, '[data-testid="like"]')
            like_count = like_button.find_element(By.CSS_SELECTOR, '[data-testid="app-text-transition-container"]')
            engagement["likes"] = int(like_count.text) if like_count.text.isdigit() else 0
        except:
            pass
        
        try:
            retweet_button = tweet_element.find_element(By.CSS_SELECTOR, '[data-testid="retweet"]')
            retweet_count = retweet_button.find_element(By.CSS_SELECTOR, '[data-testid="app-text-transition-container"]')
            engagement["retweets"] = int(retweet_count.text) if retweet_count.text.isdigit() else 0
        except:
            pass
        
        try:
            reply_button = tweet_element.find_element(By.CSS_SELECTOR, '[data-testid="reply"]')
            reply_count = reply_button.find_element(By.CSS_SELECTOR, '[data-testid="app-text-transition-container"]')
            engagement["replies"] = int(reply_count.text) if reply_count.text.isdigit() else 0
        except:
            pass
        
        return engagement
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text."""
        import re
        hashtags = re.findall(r'#\w+', text)
        return hashtags
    
    def _extract_mentions(self, text: str) -> List[str]:
        """Extract mentions from text."""
        import re
        mentions = re.findall(r'@\w+', text)
        return mentions
    
    def _is_relevant_tweet(self, tweet_data: Dict[str, Any], hashtag: str) -> bool:
        """Check if tweet is relevant to the hashtag."""
        content = tweet_data.get('content', '').lower()
        hashtags = tweet_data.get('hashtags', [])
        
        # Check if hashtag is in content or hashtags
        hashtag_lower = hashtag.lower().replace('#', '')
        return (hashtag_lower in content or 
                any(hashtag_lower in tag.lower() for tag in hashtags) or
                any(keyword in content for keyword in ['nifty', 'sensex', 'stock', 'market', 'trading', 'investing']))
    
    def _use_search_bar(self, hashtag: str) -> bool:
        """Use Twitter's search bar to search for hashtag."""
        try:
            # Try different search bar selectors
            search_selectors = [
                '[data-testid="SearchBox_Search_Input"]',
                'input[placeholder*="Search"]',
                'input[aria-label*="Search"]',
                '[role="searchbox"]',
                'input[type="text"]'
            ]
            
            search_input = None
            for selector in search_selectors:
                try:
                    search_input = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                    )
                    print(f"✅ Found search bar with selector: {selector}")
                    break
                except TimeoutException:
                    continue
            
            if not search_input:
                print("❌ Could not find search bar")
                return False
            
            # Clear and type in search bar
            search_input.clear()
            search_input.send_keys(hashtag)
            time.sleep(1)
            
            # Press Enter to search
            search_input.send_keys("\n")
            time.sleep(2)
            
            # Check if we're on search results page
            current_url = self.driver.current_url
            if "search" in current_url or "q=" in current_url:
                print(f"✅ Successfully navigated to search results: {current_url}")
                return True
            else:
                print(f"⚠️  Search may not have worked, current URL: {current_url}")
                return False
                
        except Exception as e:
            print(f"❌ Error using search bar: {e}")
            return False
    
    def _fallback_search(self, hashtag: str, max_tweets: int) -> List[Dict[str, Any]]:
        """Fallback search methods when search bar fails."""
        tweets = []
        
        try:
            # Try direct URL approach
            search_urls = [
                f"https://x.com/search?q={hashtag}&src=typed_query&f=live",
                f"https://x.com/hashtag/{hashtag.replace('#', '')}",
            ]
            
            for search_url in search_urls:
                try:
                    print(f"🔍 Trying fallback URL: {search_url}")
                    self.driver.get(search_url)
                    time.sleep(3)
                    
                    # Try to find tweets on the page
                    tweet_elements = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="tweet"]')
                    
                    if tweet_elements:
                        print(f"✅ Found {len(tweet_elements)} tweet elements via fallback")
                        
                        for i, tweet_element in enumerate(tweet_elements[:max_tweets]):
                            try:
                                tweet_data = self._extract_tweet_data(tweet_element, hashtag, i)
                                if tweet_data and self._is_relevant_tweet(tweet_data, hashtag):
                                    tweets.append(tweet_data)
                            except Exception as e:
                                print(f"⚠️  Error extracting fallback tweet {i}: {e}")
                                continue
                        
                        if tweets:
                            break
                            
                except Exception as e:
                    print(f"⚠️  Error with fallback URL {search_url}: {e}")
                    continue
            
            # If still no tweets, try trending topics
            if not tweets:
                tweets = self._get_trending_tweets(hashtag, max_tweets)
            
        except Exception as e:
            print(f"❌ Error in fallback search: {e}")
        
        return tweets
    
    def _get_trending_tweets(self, hashtag: str, max_tweets: int) -> List[Dict[str, Any]]:
        """Get tweets from trending topics as fallback."""
        tweets = []
        
        try:
            print(f"📈 Getting trending tweets as fallback for {hashtag}")
            
            # Navigate to trending page
            self.driver.get("https://x.com/explore/tabs/trending")
            time.sleep(5)
            
            # Find tweet elements
            tweet_elements = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="tweet"]')
            
            for i, tweet_element in enumerate(tweet_elements[:max_tweets]):
                try:
                    tweet_data = self._extract_tweet_data(tweet_element, hashtag, i)
                    if tweet_data:
                        tweets.append(tweet_data)
                except Exception as e:
                    print(f"⚠️  Error extracting trending tweet {i}: {e}")
                    continue
            
            print(f"✅ Found {len(tweets)} trending tweets")
            
        except Exception as e:
            print(f"❌ Error getting trending tweets: {e}")
        
        return tweets
    
    def _cleanup(self):
        """Clean up resources."""
        if self.driver:
            try:
                self.driver.quit()
                print("✅ Driver cleanup completed")
            except:
                pass


def main():
    """Test the real Twitter scraper."""
    print("🚀 Real Twitter Scraper - Market Intelligence")
    print("=" * 60)
    
    hashtags = ["#nifty50", "#sensex"]
    
    try:
        with RealTwitterScraper() as scraper:
            tweets = scraper.collect_tweets(hashtags, max_tweets_per_hashtag=5)
            
            print(f"\n📊 Results:")
            print(f"Total tweets collected: {len(tweets)}")
            
            for i, tweet in enumerate(tweets[:3], 1):
                print(f"\n{i}. @{tweet['username']} ({tweet['timestamp'][:19]}):")
                print(f"   {tweet['content']}")
                print(f"   📊 Engagement: {tweet['engagement_metrics']}")
                print(f"   🏷️  Hashtags: {tweet['hashtags']}")
            
            if len(tweets) > 3:
                print(f"\n... and {len(tweets) - 3} more tweets")
            
            print(f"\n✅ Real Twitter data collection completed!")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        print("💡 Make sure you have Chrome installed and the cookies are valid")


if __name__ == "__main__":
    main()
