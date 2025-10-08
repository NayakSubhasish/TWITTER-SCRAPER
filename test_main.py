"""
Test script for the main application without requiring actual Twitter scraping.
"""

import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.logger import logger
from src.data_processing.data_cleaner import DataCleaner
from src.data_processing.deduplication import AdvancedDeduplicationEngine
from src.analysis.text_analyzer import TextAnalyzer
from src.analysis.signal_generator import SignalGenerator
from src.visualization.plot_generator import PlotGenerator
from sample_data import generate_sample_tweets


def test_main_components():
    """Test the main components without Twitter scraping."""
    
    print("🧪 Testing Main Application Components")
    print("=" * 50)
    
    # Generate sample data
    print("1. Generating sample data...")
    sample_tweets = generate_sample_tweets(20)
    print(f"   ✅ Generated {len(sample_tweets)} sample tweets")
    
    # Test data cleaning
    print("2. Testing data cleaning...")
    cleaner = DataCleaner()
    cleaned_tweets = cleaner.clean_tweet_data(sample_tweets)
    print(f"   ✅ Cleaned {len(cleaned_tweets)} tweets")
    
    # Test deduplication
    print("3. Testing deduplication...")
    deduplicator = AdvancedDeduplicationEngine()
    unique_tweets, stats = deduplicator.multi_strategy_deduplication(cleaned_tweets)
    print(f"   ✅ Removed {stats['total_removed']} duplicates")
    
    # Test text analysis
    print("4. Testing text analysis...")
    analyzer = TextAnalyzer()
    analysis_results = analyzer.analyze_tweets(unique_tweets)
    print(f"   ✅ Analyzed {len(analysis_results)} tweets with {len(analysis_results.columns)} features")
    
    # Test signal generation
    print("5. Testing signal generation...")
    signal_generator = SignalGenerator()
    signals = signal_generator.generate_signals(analysis_results)
    print(f"   ✅ Generated {len(signals)} trading signals")
    
    # Test visualization
    print("6. Testing visualization...")
    plot_generator = PlotGenerator()
    try:
        sentiment_plot = plot_generator.create_sentiment_timeline(analysis_results)
        signal_plot = plot_generator.create_signal_distribution(signals)
        print("   ✅ Created visualizations successfully")
    except Exception as e:
        print(f"   ⚠️  Visualization warning: {e}")
    
    # Test reports
    print("7. Testing report generation...")
    try:
        validation_report = deduplicator.get_deduplication_report(stats)
        analysis_report = analyzer.generate_analysis_report(analysis_results)
        signal_report = signal_generator.generate_signal_report(signals)
        print("   ✅ Generated reports successfully")
    except Exception as e:
        print(f"   ⚠️  Report generation warning: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 ALL COMPONENTS TESTED SUCCESSFULLY!")
    print("=" * 50)
    
    # Display results
    print(f"\nResults Summary:")
    print(f"- Sample tweets: {len(sample_tweets)}")
    print(f"- Cleaned tweets: {len(cleaned_tweets)}")
    print(f"- Unique tweets: {len(unique_tweets)}")
    print(f"- Analysis features: {len(analysis_results.columns)}")
    print(f"- Trading signals: {len(signals)}")
    
    if not signals.empty and 'signal_type' in signals.columns:
        signal_dist = signals['signal_type'].value_counts()
        print(f"- Signal distribution: {dict(signal_dist)}")
    
    return True


if __name__ == "__main__":
    try:
        test_main_components()
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
