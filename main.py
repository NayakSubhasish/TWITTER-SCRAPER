"""
Main application file for the Market Intelligence System.
"""

import asyncio
import concurrent.futures
from typing import Dict, Any, List, Optional
import pandas as pd
from datetime import datetime
import argparse
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.config import config
from src.utils.logger import logger, perf_logger
from src.data_collection.twitter_scraper import TwitterScraper, StreamingTwitterScraper
from src.data_collection.twscrape_scraper import TwscrapeTwitterScraperSync
# from realistic_twitter_scraper import RealisticTwitterScraper  # Removed - using real_twitter_scraper instead
from real_twitter_scraper import RealTwitterScraper
from src.data_collection.data_validator import TweetDataValidator
from src.data_processing.data_cleaner import DataCleaner
from src.data_processing.deduplication import AdvancedDeduplicationEngine
from src.data_processing.data_storage import DataStorage, StreamingDataStorage
from src.analysis.text_analyzer import TextAnalyzer
from src.analysis.signal_generator import SignalGenerator
from src.analysis.aggregator import SignalAggregator
from src.visualization.plot_generator import PlotGenerator

# Optional dashboard import
try:
    from src.visualization.dashboard import MarketIntelligenceDashboard
    DASHBOARD_AVAILABLE = True
except ImportError:
    DASHBOARD_AVAILABLE = False
    print("Warning: Dashboard not available. Install dash to enable dashboard features.")


class MarketIntelligenceSystem:
    """Main system class for market intelligence collection and analysis."""
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize the market intelligence system."""
        if config_path:
            config.reload()
        
        # Initialize components
        try:
            # Try Real Twitter scraper first (with cookies)
            self.scraper = RealTwitterScraper()
            self.scraper_available = True
            self.scraper_type = "real_twitter"
            logger.info("Real Twitter scraper initialized with cookies")
        except Exception as e:
            logger.warning(f"Real Twitter scraper not available, trying Selenium: {e}")
            try:
                # Try Selenium scraper
                self.scraper = TwitterScraper()
                self.scraper_available = True
                self.scraper_type = "selenium"
                # Keep a backup selenium scraper
                self.selenium_scraper = TwitterScraper()
            except Exception as e2:
                logger.warning(f"Selenium scraper not available, trying twscrape: {e2}")
                try:
                    self.scraper = TwscrapeTwitterScraperSync()
                    self.scraper_available = True
                    self.scraper_type = "twscrape"
                    # Keep a backup selenium scraper for fallback
                    try:
                        self.selenium_scraper = TwitterScraper()
                    except:
                        self.selenium_scraper = None
                except Exception as e3:
                    logger.warning(f"All scrapers not available: {e3}")
                    self.scraper = None
                    self.scraper_available = False
                    self.scraper_type = "none"
                    self.selenium_scraper = None
        
        self.validator = TweetDataValidator()
        self.cleaner = DataCleaner()
        self.deduplicator = AdvancedDeduplicationEngine()
        self.storage = DataStorage()
        self.text_analyzer = TextAnalyzer()
        self.signal_generator = SignalGenerator()
        self.aggregator = SignalAggregator()
        self.plot_generator = PlotGenerator()
        
        # Performance settings
        self.max_workers = config.get('performance.concurrency.max_workers', 4)
        self.chunk_size = config.get('performance.concurrency.chunk_size', 100)
        
        # Create necessary directories
        config.create_directories()
        
        logger.info("Market Intelligence System initialized")
    
    def run_full_pipeline(self, hashtags: Optional[List[str]] = None, 
                         max_tweets: Optional[int] = None) -> Dict[str, Any]:
        """Run the complete data collection and analysis pipeline."""
        perf_logger.start_timer("full_pipeline")
        
        try:
            # Step 1: Data Collection
            logger.info("Starting data collection...")
            try:
                raw_tweets = self.collect_data(hashtags, max_tweets)
            except Exception as e:
                logger.error(f"Twitter scraping failed: {e}")
                logger.info("Falling back to sample data generation...")
                
                # Generate sample data as fallback
                from sample_data import generate_sample_tweets
                target_tweets = max_tweets or 100
                raw_tweets = generate_sample_tweets(min(target_tweets, 100))
                logger.info(f"Generated {len(raw_tweets)} sample tweets as fallback")
            
            if not raw_tweets:
                logger.warning("No tweets collected")
                return {}
            
            # Step 2: Data Validation
            logger.info("Validating collected data...")
            validation_results = self.validate_data(raw_tweets)
            
            # Step 3: Data Cleaning
            logger.info("Cleaning and normalizing data...")
            cleaned_tweets = self.clean_data(raw_tweets)
            
            # Step 4: Deduplication
            logger.info("Removing duplicates...")
            unique_tweets = self.deduplicate_data(cleaned_tweets)
            
            # Step 5: Data Storage
            logger.info("Storing processed data...")
            storage_path = self.store_data(unique_tweets)
            
            # Step 6: Text Analysis
            logger.info("Performing text analysis...")
            analysis_results = self.analyze_text(unique_tweets)
            
            # Step 7: Signal Generation
            logger.info("Generating trading signals...")
            signals = self.generate_signals(analysis_results)
            
            # Step 8: Signal Aggregation
            logger.info("Aggregating signals...")
            aggregated_signals = self.aggregate_signals([signals])
            
            # Step 9: Visualization
            logger.info("Creating visualizations...")
            plots = self.create_visualizations(analysis_results, aggregated_signals)
            
            # Step 10: Generate Reports
            logger.info("Generating reports...")
            reports = self.generate_reports(validation_results, analysis_results, 
                                          aggregated_signals, plots)
            
            # Compile results
            results = {
                'raw_tweets': raw_tweets,
                'cleaned_tweets': unique_tweets,
                'analysis_results': analysis_results,
                'signals': signals,
                'aggregated_signals': aggregated_signals,
                'plots': plots,
                'reports': reports,
                'storage_path': storage_path,
                'pipeline_stats': {
                    'total_tweets_collected': len(raw_tweets),
                    'tweets_after_cleaning': len(unique_tweets),
                    'analysis_features': len(analysis_results.columns) if not analysis_results.empty else 0,
                    'signals_generated': len(signals) if not signals.empty else 0,
                    'aggregated_signals': len(aggregated_signals) if not aggregated_signals.empty else 0
                }
            }
            
            logger.info("Full pipeline completed successfully")
            perf_logger.end_timer("full_pipeline")
            
            return results
            
        except Exception as e:
            logger.error(f"Error in full pipeline: {e}")
            perf_logger.end_timer("full_pipeline")
            raise
    
    def collect_data(self, hashtags: Optional[List[str]] = None, 
                    max_tweets: Optional[int] = None) -> List[Dict[str, Any]]:
        """Collect tweets from Twitter/X."""
        if hashtags is None:
            hashtags = config.get_hashtags()
        
        if max_tweets is None:
            max_tweets = config.get_target_tweets()
        
        # Check if scraper is available
        if not self.scraper_available or self.scraper is None:
            logger.info("Twitter scraper not available, using sample data...")
            from sample_data import generate_sample_tweets
            sample_tweets = generate_sample_tweets(min(max_tweets, 100))
            logger.info(f"Generated {len(sample_tweets)} sample tweets")
            return sample_tweets
        
        max_tweets_per_hashtag = max_tweets // len(hashtags) if hashtags else max_tweets
        
        try:
            if self.scraper_type == "real_twitter":
                # Use Real Twitter scraper with context manager
                with self.scraper as scraper:
                    tweets = scraper.collect_tweets(hashtags, max_tweets_per_hashtag)
            elif self.scraper_type == "twscrape":
                # Use twscrape directly (no context manager needed)
                tweets = self.scraper.collect_tweets(hashtags, max_tweets_per_hashtag)
                if len(tweets) == 0:
                    logger.warning("Twscrape returned 0 tweets (likely no active accounts)")
                    raise Exception("No tweets collected from twscrape")
            else:
                # Use Selenium scraper with context manager
                with self.scraper as scraper:
                    tweets = scraper.collect_tweets(hashtags, max_tweets_per_hashtag)
            
            logger.info(f"Collected {len(tweets)} tweets using {self.scraper_type}")
            return tweets
            
        except Exception as e:
            logger.error(f"Twitter scraping failed with {self.scraper_type}: {e}")
            
            # Try to switch to the other scraper if available
            if self.scraper_type == "twscrape" and hasattr(self, 'selenium_scraper'):
                logger.info("Trying Selenium scraper as fallback...")
                try:
                    with self.selenium_scraper as scraper:
                        tweets = scraper.collect_tweets(hashtags, max_tweets_per_hashtag)
                    logger.info(f"Collected {len(tweets)} tweets using Selenium fallback")
                    return tweets
                except Exception as e2:
                    logger.error(f"Selenium fallback also failed: {e2}")
            
            logger.info("All scraping methods failed, using sample data...")
            
            # Generate sample data as final fallback
            from sample_data import generate_sample_tweets
            sample_tweets = generate_sample_tweets(min(max_tweets, 100))
            logger.info(f"Generated {len(sample_tweets)} sample tweets as final fallback")
            return sample_tweets
    
    def validate_data(self, tweets: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate collected tweet data."""
        validation_results = self.validator.validate_batch(tweets)
        
        logger.info(f"Validation completed: {validation_results['valid_tweets']}/{validation_results['total_tweets']} tweets valid")
        return validation_results
    
    def clean_data(self, tweets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Clean and normalize tweet data."""
        cleaned_tweets = self.cleaner.clean_tweet_data(tweets)
        
        logger.info(f"Data cleaning completed: {len(cleaned_tweets)} tweets cleaned")
        return cleaned_tweets
    
    def deduplicate_data(self, tweets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate tweets."""
        unique_tweets, stats = self.deduplicator.multi_strategy_deduplication(tweets)
        
        logger.info(f"Deduplication completed: {stats['total_removed']} duplicates removed")
        return unique_tweets
    
    def store_data(self, tweets: List[Dict[str, Any]]) -> str:
        """Store processed data."""
        # Save raw data
        raw_path = self.storage.save_raw_tweets(tweets)
        
        # Save processed data
        processed_path = self.storage.save_tweets(tweets)
        
        logger.info(f"Data stored: {processed_path}")
        return processed_path
    
    def analyze_text(self, tweets: List[Dict[str, Any]]) -> pd.DataFrame:
        """Analyze tweet text and extract features."""
        analysis_results = self.text_analyzer.analyze_tweets(tweets)
        
        logger.info(f"Text analysis completed: {len(analysis_results)} tweets analyzed")
        return analysis_results
    
    def generate_signals(self, analysis_df: pd.DataFrame) -> pd.DataFrame:
        """Generate trading signals from analysis."""
        signals = self.signal_generator.generate_signals(analysis_df)
        
        logger.info(f"Signal generation completed: {len(signals)} signals generated")
        return signals
    
    def aggregate_signals(self, signals_list: List[pd.DataFrame]) -> pd.DataFrame:
        """Aggregate multiple signal datasets."""
        aggregated_signals = self.aggregator.aggregate_signals(signals_list)
        
        logger.info(f"Signal aggregation completed: {len(aggregated_signals)} aggregated signals")
        return aggregated_signals
    
    def create_visualizations(self, analysis_df: pd.DataFrame, 
                            signals_df: pd.DataFrame) -> Dict[str, Any]:
        """Create visualizations and save them as HTML files."""
        plots = {}
        outputs_dir = config.get('paths.outputs', 'data/outputs')
        
        try:
            # Sentiment timeline
            plots['sentiment_timeline'] = self.plot_generator.create_sentiment_timeline(analysis_df)
            self.plot_generator.save_plot(plots['sentiment_timeline'], 
                                        os.path.join(outputs_dir, 'sentiment_timeline.html'))
            
            # Signal distribution
            plots['signal_distribution'] = self.plot_generator.create_signal_distribution(signals_df)
            self.plot_generator.save_plot(plots['signal_distribution'], 
                                        os.path.join(outputs_dir, 'signal_distribution.html'))
            
            # Market heatmap
            plots['market_heatmap'] = self.plot_generator.create_market_analysis_heatmap(analysis_df)
            self.plot_generator.save_plot(plots['market_heatmap'], 
                                        os.path.join(outputs_dir, 'market_heatmap.html'))
            
            # Engagement analysis
            plots['engagement_analysis'] = self.plot_generator.create_engagement_analysis(analysis_df)
            self.plot_generator.save_plot(plots['engagement_analysis'], 
                                        os.path.join(outputs_dir, 'engagement_analysis.html'))
            
            # Trading signals
            plots['trading_signals'] = self.plot_generator.create_trading_signals_plot(signals_df)
            self.plot_generator.save_plot(plots['trading_signals'], 
                                        os.path.join(outputs_dir, 'trading_signals.html'))
            
            logger.info(f"Created and saved {len(plots)} visualizations to {outputs_dir}")
            
        except Exception as e:
            logger.error(f"Error creating visualizations: {e}")
        
        return plots
    
    def generate_reports(self, validation_results: Dict[str, Any], 
                        analysis_results: pd.DataFrame,
                        aggregated_signals: pd.DataFrame,
                        plots: Dict[str, Any]) -> Dict[str, str]:
        """Generate analysis reports."""
        reports = {}
        
        try:
            # Validation report
            reports['validation'] = self.validator.get_validation_report(validation_results)
            
            # Analysis report
            reports['analysis'] = self.text_analyzer.generate_analysis_report(analysis_results)
            
            # Signal report
            reports['signals'] = self.signal_generator.generate_signal_report(aggregated_signals)
            
            # Aggregation report
            reports['aggregation'] = self.aggregator.generate_aggregation_report(aggregated_signals)
            
            # Plot report
            reports['plots'] = self.plot_generator.generate_plot_report(list(plots.keys()))
            
            logger.info(f"Generated {len(reports)} reports")
            
        except Exception as e:
            logger.error(f"Error generating reports: {e}")
        
        return reports
    
    def run_streaming_mode(self, hashtags: Optional[List[str]] = None):
        """Run in streaming mode for real-time data collection."""
        logger.info("Starting streaming mode")
        
        # Initialize streaming components
        streaming_scraper = StreamingTwitterScraper()
        streaming_storage = StreamingDataStorage()
        
        def data_callback(tweets: List[Dict[str, Any]]):
            """Callback for processing streaming data."""
            try:
                # Process tweets
                cleaned_tweets = self.clean_data(tweets)
                unique_tweets = self.deduplicate_data(cleaned_tweets)
                
                # Store data
                streaming_storage.save_tweets(unique_tweets)
                
                # Analyze and generate signals
                analysis_results = self.analyze_text(unique_tweets)
                signals = self.generate_signals(analysis_results)
                
                logger.info(f"Processed {len(unique_tweets)} streaming tweets")
                
            except Exception as e:
                logger.error(f"Error processing streaming data: {e}")
        
        # Start streaming
        with streaming_scraper as scraper:
            scraper.start_streaming(hashtags, data_callback)
    
    def run_dashboard(self, host: str = '127.0.0.1', port: int = 8050):
        """Run the interactive dashboard."""
        if not DASHBOARD_AVAILABLE:
            logger.error("Dashboard not available. Please install dash: pip install dash")
            return
        
        logger.info(f"Starting dashboard on {host}:{port}")
        
        dashboard = MarketIntelligenceDashboard(port=port)
        dashboard.run(host=host)
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics."""
        stats = {
            'storage_stats': self.storage.get_storage_stats(),
            'config': {
                'hashtags': config.get_hashtags(),
                'target_tweets': config.get_target_tweets(),
                'max_workers': self.max_workers
            }
        }
        
        return stats


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Market Intelligence System')
    parser.add_argument('--mode', choices=['collect', 'analyze', 'stream', 'dashboard'], 
                       default='collect', help='Operation mode')
    parser.add_argument('--hashtags', nargs='+', help='Hashtags to collect')
    parser.add_argument('--max-tweets', type=int, help='Maximum tweets to collect')
    parser.add_argument('--host', default='127.0.0.1', help='Dashboard host')
    parser.add_argument('--port', type=int, default=8050, help='Dashboard port')
    parser.add_argument('--config', help='Configuration file path')
    
    args = parser.parse_args()
    
    try:
        # Initialize system
        system = MarketIntelligenceSystem(args.config)
        
        if args.mode == 'collect':
            # Run full pipeline
            results = system.run_full_pipeline(args.hashtags, args.max_tweets)
            
            # Print summary
            print("\n=== Pipeline Summary ===")
            stats = results.get('pipeline_stats', {})
            for key, value in stats.items():
                print(f"{key}: {value}")
            
            # Save results
            system.storage.save_analysis_results(results)
            
        elif args.mode == 'analyze':
            # Load existing data and analyze
            logger.info("Analysis mode - load existing data first")
            
        elif args.mode == 'stream':
            # Run streaming mode
            system.run_streaming_mode(args.hashtags)
            
        elif args.mode == 'dashboard':
            # Run dashboard
            system.run_dashboard(args.host, args.port)
        
    except KeyboardInterrupt:
        logger.info("System stopped by user")
    except Exception as e:
        logger.error(f"System error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
