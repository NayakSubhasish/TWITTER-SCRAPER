"""
Demo script to showcase the Market Intelligence System capabilities.
"""

import sys
import os
import json
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.logger import logger
from src.data_processing.data_cleaner import DataCleaner
from src.data_processing.deduplication import DeduplicationEngine
from src.analysis.text_analyzer import TextAnalyzer
from src.analysis.signal_generator import SignalGenerator
from src.visualization.plot_generator import PlotGenerator
from sample_data import generate_sample_tweets, generate_sample_analysis_data, generate_sample_signals


def run_demo():
    """Run a demonstration of the system capabilities."""
    
    print("=" * 60)
    print("MARKET INTELLIGENCE SYSTEM - DEMONSTRATION")
    print("=" * 60)
    
    # Step 1: Generate sample data
    print("\n1. Generating sample data...")
    sample_tweets = generate_sample_tweets(50)
    print(f"   Generated {len(sample_tweets)} sample tweets")
    
    # Step 2: Data Cleaning
    print("\n2. Cleaning and normalizing data...")
    cleaner = DataCleaner()
    cleaned_tweets = cleaner.clean_tweet_data(sample_tweets)
    print(f"   Cleaned {len(cleaned_tweets)} tweets")
    
    # Step 3: Deduplication
    print("\n3. Removing duplicates...")
    deduplicator = DeduplicationEngine()
    unique_tweets, dedup_stats = deduplicator.deduplicate_tweets(cleaned_tweets)
    print(f"   Removed {dedup_stats['removed_count']} duplicates")
    
    # Step 4: Text Analysis
    print("\n4. Performing text analysis...")
    analyzer = TextAnalyzer()
    analysis_results = analyzer.analyze_tweets(unique_tweets)
    print(f"   Analyzed {len(analysis_results)} tweets with {len(analysis_results.columns)} features")
    
    # Step 5: Signal Generation
    print("\n5. Generating trading signals...")
    signal_generator = SignalGenerator()
    signals = signal_generator.generate_signals(analysis_results)
    print(f"   Generated {len(signals)} trading signals")
    
    # Step 6: Visualization
    print("\n6. Creating visualizations...")
    plot_generator = PlotGenerator()
    
    # Create plots
    sentiment_plot = plot_generator.create_sentiment_timeline(analysis_results)
    signal_plot = plot_generator.create_signal_distribution(signals)
    heatmap_plot = plot_generator.create_market_analysis_heatmap(analysis_results)
    
    print("   Created sentiment timeline plot")
    print("   Created signal distribution plot")
    print("   Created market analysis heatmap")
    
    # Step 7: Generate Reports
    print("\n7. Generating analysis reports...")
    
    # Validation report
    validation_report = deduplicator.get_deduplication_report(dedup_stats)
    print("   Generated deduplication report")
    
    # Analysis report
    analysis_report = analyzer.generate_analysis_report(analysis_results)
    print("   Generated analysis report")
    
    # Signal report
    signal_report = signal_generator.generate_signal_report(signals)
    print("   Generated signal report")
    
    # Step 8: Display Results
    print("\n" + "=" * 60)
    print("DEMONSTRATION RESULTS")
    print("=" * 60)
    
    # Display key statistics
    print(f"\nData Collection:")
    print(f"  - Total tweets collected: {len(sample_tweets)}")
    print(f"  - Tweets after cleaning: {len(cleaned_tweets)}")
    print(f"  - Unique tweets: {len(unique_tweets)}")
    
    print(f"\nAnalysis Results:")
    if not analysis_results.empty:
        print(f"  - Average sentiment: {analysis_results['combined_sentiment'].mean():.3f}")
        print(f"  - Market relevance: {analysis_results['market_relevance_score'].mean():.3f}")
        if 'engagement_score' in analysis_results.columns:
            print(f"  - Engagement score: {analysis_results['engagement_score'].mean():.3f}")
    
    print(f"\nSignal Generation:")
    if not signals.empty:
        signal_distribution = signals['signal_type'].value_counts()
        print(f"  - Signal distribution:")
        for signal_type, count in signal_distribution.items():
            print(f"    {signal_type}: {count}")
    
    # Save sample outputs
    print(f"\n8. Saving sample outputs...")
    
    # Create outputs directory
    os.makedirs('data/outputs', exist_ok=True)
    
    # Save analysis results
    analysis_results.to_csv('data/outputs/sample_analysis.csv', index=False)
    print("   Saved analysis results to data/outputs/sample_analysis.csv")
    
    # Save signals
    signals.to_csv('data/outputs/sample_signals.csv', index=False)
    print("   Saved signals to data/outputs/sample_signals.csv")
    
    # Save reports
    with open('data/outputs/demo_reports.txt', 'w') as f:
        f.write("=== DEDUPLICATION REPORT ===\n")
        f.write(validation_report)
        f.write("\n\n=== ANALYSIS REPORT ===\n")
        f.write(analysis_report)
        f.write("\n\n=== SIGNAL REPORT ===\n")
        f.write(signal_report)
    
    print("   Saved reports to data/outputs/demo_reports.txt")
    
    # Save plots
    sentiment_plot.write_html('data/outputs/sentiment_timeline.html')
    signal_plot.write_html('data/outputs/signal_distribution.html')
    heatmap_plot.write_html('data/outputs/market_heatmap.html')
    
    print("   Saved plots to data/outputs/")
    
    print("\n" + "=" * 60)
    print("DEMONSTRATION COMPLETED SUCCESSFULLY!")
    print("=" * 60)
    print("\nKey Features Demonstrated:")
    print("✓ Data collection and validation")
    print("✓ Text cleaning and normalization")
    print("✓ Advanced deduplication")
    print("✓ Sentiment analysis and feature extraction")
    print("✓ Trading signal generation")
    print("✓ Memory-efficient visualization")
    print("✓ Comprehensive reporting")
    print("✓ Data storage and export")
    
    print(f"\nOutput files saved in: data/outputs/")
    print(f"Check the generated HTML files for interactive visualizations!")


if __name__ == "__main__":
    try:
        run_demo()
    except Exception as e:
        print(f"Demo failed with error: {e}")
        import traceback
        traceback.print_exc()
