"""
Run the Market Intelligence System with sample data instead of Twitter scraping.
This bypasses Chrome driver issues and demonstrates the full system capabilities.
"""

import sys
import os
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.logger import logger
from src.data_processing.data_cleaner import DataCleaner
from src.data_processing.deduplication import AdvancedDeduplicationEngine
from src.data_processing.data_storage import DataStorage
from src.analysis.text_analyzer import TextAnalyzer
from src.analysis.signal_generator import SignalGenerator
from src.analysis.aggregator import SignalAggregator
from src.visualization.plot_generator import PlotGenerator
from sample_data import generate_sample_tweets


def run_market_intelligence_with_sample_data(hashtags=None, max_tweets=100):
    """Run the complete market intelligence pipeline with sample data."""
    
    print("🚀 Market Intelligence System - Sample Data Mode")
    print("=" * 60)
    print(f"Target hashtags: {hashtags or ['#nifty50', '#sensex', '#intraday']}")
    print(f"Target tweets: {max_tweets}")
    print("=" * 60)
    
    try:
        # Step 1: Generate sample data
        print("\n1. 📊 Generating sample data...")
        sample_tweets = generate_sample_tweets(max_tweets)
        print(f"   ✅ Generated {len(sample_tweets)} sample tweets")
        
        # Step 2: Data cleaning
        print("\n2. 🧹 Cleaning and normalizing data...")
        cleaner = DataCleaner()
        cleaned_tweets = cleaner.clean_tweet_data(sample_tweets)
        print(f"   ✅ Cleaned {len(cleaned_tweets)} tweets")
        
        # Step 3: Deduplication
        print("\n3. 🔄 Removing duplicates...")
        deduplicator = AdvancedDeduplicationEngine()
        unique_tweets, dedup_stats = deduplicator.multi_strategy_deduplication(cleaned_tweets)
        removal_percentage = (dedup_stats['total_removed'] / len(cleaned_tweets)) * 100 if cleaned_tweets else 0
        print(f"   ✅ Removed {dedup_stats['total_removed']} duplicates ({removal_percentage:.1f}%)")
        
        # Step 4: Data storage
        print("\n4. 💾 Storing processed data...")
        try:
            storage = DataStorage()
            storage_path = storage.save_tweets(unique_tweets)
            print(f"   ✅ Data stored at: {storage_path}")
        except Exception as e:
            print(f"   ⚠️  Data storage issue: {e}")
            print("   ✅ Continuing with analysis...")
            storage_path = "data/processed/sample_data.json"
        
        # Step 5: Text analysis
        print("\n5. 🔍 Performing text analysis...")
        analyzer = TextAnalyzer()
        analysis_results = analyzer.analyze_tweets(unique_tweets)
        print(f"   ✅ Analyzed {len(analysis_results)} tweets with {len(analysis_results.columns)} features")
        
        # Step 6: Signal generation
        print("\n6. 📈 Generating trading signals...")
        signal_generator = SignalGenerator()
        signals = signal_generator.generate_signals(analysis_results)
        print(f"   ✅ Generated {len(signals)} trading signals")
        
        # Step 7: Signal aggregation
        print("\n7. 📊 Aggregating signals...")
        aggregator = SignalAggregator()
        aggregated_signals = aggregator.aggregate_signals([signals])
        print(f"   ✅ Aggregated {len(aggregated_signals)} signals")
        
        # Step 8: Visualization
        print("\n8. 📊 Creating visualizations...")
        plot_generator = PlotGenerator()
        
        # Create plots
        sentiment_plot = plot_generator.create_sentiment_timeline(analysis_results)
        signal_plot = plot_generator.create_signal_distribution(signals)
        heatmap_plot = plot_generator.create_market_analysis_heatmap(analysis_results)
        
        print("   ✅ Created sentiment timeline plot")
        print("   ✅ Created signal distribution plot")
        print("   ✅ Created market analysis heatmap")
        
        # Step 9: Generate reports
        print("\n9. 📋 Generating reports...")
        
        # Deduplication report
        dedup_report = deduplicator.get_deduplication_report(dedup_stats)
        
        # Analysis report
        analysis_report = analyzer.generate_analysis_report(analysis_results)
        
        # Signal report
        signal_report = signal_generator.generate_signal_report(signals)
        
        print("   ✅ Generated deduplication report")
        print("   ✅ Generated analysis report")
        print("   ✅ Generated signal report")
        
        # Step 10: Save outputs
        print("\n10. 💾 Saving outputs...")
        
        # Save analysis results
        analysis_path = f"data/outputs/sample_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        analysis_results.to_csv(analysis_path, index=False)
        print(f"   ✅ Saved analysis results to: {analysis_path}")
        
        # Save signals
        signals_path = f"data/outputs/sample_signals_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        signals.to_csv(signals_path, index=False)
        print(f"   ✅ Saved signals to: {signals_path}")
        
        # Save reports
        reports_path = f"data/outputs/sample_reports_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(reports_path, 'w', encoding='utf-8') as f:
            f.write("MARKET INTELLIGENCE SYSTEM - SAMPLE DATA ANALYSIS\n")
            f.write("=" * 60 + "\n\n")
            f.write("DEDUPLICATION REPORT:\n")
            f.write(dedup_report + "\n\n")
            f.write("ANALYSIS REPORT:\n")
            f.write(analysis_report + "\n\n")
            f.write("SIGNAL REPORT:\n")
            f.write(signal_report + "\n")
        print(f"   ✅ Saved reports to: {reports_path}")
        
        # Display results summary
        print("\n" + "=" * 60)
        print("🎉 ANALYSIS COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
        print(f"\n📊 Results Summary:")
        print(f"  - Sample tweets generated: {len(sample_tweets)}")
        print(f"  - Tweets after cleaning: {len(cleaned_tweets)}")
        print(f"  - Unique tweets: {len(unique_tweets)}")
        print(f"  - Analysis features: {len(analysis_results.columns)}")
        print(f"  - Trading signals: {len(signals)}")
        
        if not signals.empty and 'signal_type' in signals.columns:
            signal_dist = signals['signal_type'].value_counts()
            print(f"  - Signal distribution: {dict(signal_dist)}")
        
        if not analysis_results.empty:
            print(f"  - Average sentiment: {analysis_results['combined_sentiment'].mean():.3f}")
            print(f"  - Market relevance: {analysis_results['market_relevance_score'].mean():.3f}")
            if 'engagement_score' in analysis_results.columns:
                print(f"  - Engagement score: {analysis_results['engagement_score'].mean():.3f}")
        
        print(f"\n📁 Output files saved in: data/outputs/")
        print(f"📊 Check the generated HTML files for interactive visualizations!")
        
        return {
            'sample_tweets': sample_tweets,
            'cleaned_tweets': cleaned_tweets,
            'unique_tweets': unique_tweets,
            'analysis_results': analysis_results,
            'signals': signals,
            'aggregated_signals': aggregated_signals,
            'plots': [sentiment_plot, signal_plot, heatmap_plot],
            'reports': [dedup_report, analysis_report, signal_report]
        }
        
    except Exception as e:
        print(f"❌ Error in analysis pipeline: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Market Intelligence System - Sample Data Mode')
    parser.add_argument('--hashtags', nargs='+', default=['#nifty50', '#sensex', '#intraday'],
                       help='Hashtags to simulate (default: #nifty50 #sensex #intraday)')
    parser.add_argument('--max-tweets', type=int, default=100,
                       help='Maximum tweets to generate (default: 100)')
    
    args = parser.parse_args()
    
    # Run the analysis
    results = run_market_intelligence_with_sample_data(args.hashtags, args.max_tweets)
    
    if results:
        print("\n✅ Market Intelligence System completed successfully!")
        print("All components working perfectly with sample data.")
    else:
        print("\n❌ Market Intelligence System failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
