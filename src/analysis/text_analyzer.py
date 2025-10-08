"""
Text analysis module for converting tweet content into numerical features.
"""

import re
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import LatentDirichletAllocation
from textblob import TextBlob
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import PorterStemmer

from ..utils.logger import logger, perf_logger
from ..utils.helpers import TextProcessor


class TextAnalyzer:
    """Advanced text analysis for tweet content."""
    
    def __init__(self):
        """Initialize text analyzer."""
        self.tfidf_vectorizer = None
        self.lda_model = None
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        self.stemmer = PorterStemmer()
        
        # Download required NLTK data
        self._download_nltk_data()
        
        # Financial sentiment lexicon
        self.financial_sentiment_words = {
            'positive': [
                'bullish', 'buy', 'pump', 'moon', 'profit', 'gain', 'rise', 'up', 'good', 'great',
                'excellent', 'amazing', 'fantastic', 'strong', 'growth', 'surge', 'rally', 'breakout',
                'support', 'resistance', 'break', 'target', 'upgrade', 'positive', 'optimistic'
            ],
            'negative': [
                'bearish', 'sell', 'dump', 'crash', 'loss', 'fall', 'down', 'bad', 'terrible',
                'awful', 'horrible', 'weak', 'decline', 'drop', 'plunge', 'correction', 'bear',
                'downgrade', 'negative', 'pessimistic', 'concern', 'risk', 'volatile'
            ],
            'neutral': [
                'hold', 'wait', 'watch', 'monitor', 'analysis', 'chart', 'technical', 'fundamental',
                'trend', 'pattern', 'signal', 'indicator', 'level', 'price', 'volume'
            ]
        }
        
        # Market-specific terms
        self.market_terms = {
            'indices': ['nifty', 'sensex', 'banknifty', 'nifty50', 'nifty 50', 'bse', 'nse'],
            'stocks': ['reliance', 'tcs', 'hdfc', 'infosys', 'hcl', 'wipro', 'icici', 'sbi'],
            'sectors': ['banking', 'it', 'pharma', 'auto', 'fmcg', 'energy', 'telecom', 'metal'],
            'trading': ['intraday', 'swing', 'position', 'scalp', 'day trade', 'long', 'short']
        }
    
    def _download_nltk_data(self):
        """Download required NLTK data."""
        try:
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            nltk.download('vader_lexicon', quiet=True)
        except Exception as e:
            logger.warning(f"Could not download NLTK data: {e}")
    
    def analyze_tweets(self, tweets: List[Dict[str, Any]]) -> pd.DataFrame:
        """Analyze tweets and extract features."""
        perf_logger.start_timer("text_analysis")
        
        if not tweets:
            return pd.DataFrame()
        
        # Extract text content
        texts = [tweet.get('content', '') for tweet in tweets]
        
        # Perform various analyses
        sentiment_features = self._extract_sentiment_features(texts)
        tfidf_features = self._extract_tfidf_features(texts)
        market_features = self._extract_market_features(texts)
        linguistic_features = self._extract_linguistic_features(texts)
        
        # Combine all features
        analysis_results = []
        
        for i, tweet in enumerate(tweets):
            result = {
                'tweet_id': i,
                'username': tweet.get('username', ''),
                'timestamp': tweet.get('timestamp', ''),
                'content': tweet.get('content', ''),
                **sentiment_features[i],
                **market_features[i],
                **linguistic_features[i]
            }
            analysis_results.append(result)
        
        # Add TF-IDF features
        if tfidf_features is not None:
            tfidf_df = pd.DataFrame(tfidf_features, columns=[f'tfidf_{i}' for i in range(tfidf_features.shape[1])])
            analysis_df = pd.concat([pd.DataFrame(analysis_results), tfidf_df], axis=1)
        else:
            analysis_df = pd.DataFrame(analysis_results)
        
        logger.info(f"Analyzed {len(tweets)} tweets with {len(analysis_df.columns)} features")
        perf_logger.end_timer("text_analysis")
        
        return analysis_df
    
    def _extract_sentiment_features(self, texts: List[str]) -> List[Dict[str, float]]:
        """Extract sentiment features from texts."""
        features = []
        
        for text in texts:
            # VADER sentiment
            vader_scores = self.sentiment_analyzer.polarity_scores(text)
            
            # TextBlob sentiment
            blob = TextBlob(text)
            textblob_polarity = blob.sentiment.polarity
            textblob_subjectivity = blob.sentiment.subjectivity
            
            # Financial sentiment
            financial_sentiment = self._calculate_financial_sentiment(text)
            
            # Combined sentiment score
            combined_sentiment = self._calculate_combined_sentiment(
                vader_scores, textblob_polarity, financial_sentiment
            )
            
            features.append({
                'vader_positive': vader_scores['pos'],
                'vader_negative': vader_scores['neg'],
                'vader_neutral': vader_scores['neu'],
                'vader_compound': vader_scores['compound'],
                'textblob_polarity': textblob_polarity,
                'textblob_subjectivity': textblob_subjectivity,
                'financial_sentiment': financial_sentiment,
                'combined_sentiment': combined_sentiment,
                'sentiment_confidence': abs(combined_sentiment)
            })
        
        return features
    
    def _extract_tfidf_features(self, texts: List[str], max_features: int = 1000) -> Optional[np.ndarray]:
        """Extract TF-IDF features from texts."""
        try:
            # Clean texts
            cleaned_texts = [TextProcessor.clean_text(text) for text in texts]
            
            # Initialize TF-IDF vectorizer
            if self.tfidf_vectorizer is None:
                self.tfidf_vectorizer = TfidfVectorizer(
                    max_features=max_features,
                    stop_words='english',
                    ngram_range=(1, 2),
                    min_df=2,
                    max_df=0.95
                )
            
            # Fit and transform
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(cleaned_texts)
            
            return tfidf_matrix.toarray()
            
        except Exception as e:
            logger.warning(f"Error extracting TF-IDF features: {e}")
            return None
    
    def _extract_market_features(self, texts: List[str]) -> List[Dict[str, Any]]:
        """Extract market-specific features."""
        features = []
        
        for text in texts:
            text_lower = text.lower()
            
            # Count market terms
            market_counts = {}
            for category, terms in self.market_terms.items():
                count = sum(1 for term in terms if term in text_lower)
                market_counts[f'market_{category}_count'] = count
            
            # Market relevance score
            total_market_terms = sum(market_counts.values())
            market_relevance = min(1.0, total_market_terms / 10.0)  # Normalize to 0-1
            
            # Stock symbol mentions
            stock_symbols = re.findall(r'\$[A-Z]{2,5}', text)
            stock_mentions = len(stock_symbols)
            
            # Price mentions
            price_mentions = len(re.findall(r'₹\d+', text))
            
            # Percentage mentions
            percentage_mentions = len(re.findall(r'\d+%', text))
            
            # Trading action words
            trading_actions = {
                'buy_signals': len(re.findall(r'\b(buy|purchase|long|bullish)\b', text_lower)),
                'sell_signals': len(re.findall(r'\b(sell|short|bearish|dump)\b', text_lower)),
                'hold_signals': len(re.findall(r'\b(hold|wait|watch|monitor)\b', text_lower))
            }
            
            features.append({
                **market_counts,
                'market_relevance_score': market_relevance,
                'stock_symbol_mentions': stock_mentions,
                'price_mentions': price_mentions,
                'percentage_mentions': percentage_mentions,
                **trading_actions
            })
        
        return features
    
    def _extract_linguistic_features(self, texts: List[str]) -> List[Dict[str, Any]]:
        """Extract linguistic features from texts."""
        features = []
        
        for text in texts:
            # Basic text statistics
            word_count = len(text.split())
            char_count = len(text)
            avg_word_length = char_count / word_count if word_count > 0 else 0
            
            # Punctuation and special characters
            exclamation_count = text.count('!')
            question_count = text.count('?')
            hashtag_count = text.count('#')
            mention_count = text.count('@')
            
            # Capitalization
            uppercase_ratio = sum(1 for c in text if c.isupper()) / char_count if char_count > 0 else 0
            
            # Readability indicators
            has_numbers = bool(re.search(r'\d', text))
            has_urls = bool(re.search(r'http[s]?://', text))
            
            # Emotional indicators
            emotional_words = len(re.findall(r'\b(amazing|fantastic|terrible|awful|incredible|horrible)\b', text.lower()))
            
            features.append({
                'word_count': word_count,
                'char_count': char_count,
                'avg_word_length': avg_word_length,
                'exclamation_count': exclamation_count,
                'question_count': question_count,
                'hashtag_count': hashtag_count,
                'mention_count': mention_count,
                'uppercase_ratio': uppercase_ratio,
                'has_numbers': int(has_numbers),
                'has_urls': int(has_urls),
                'emotional_words': emotional_words
            })
        
        return features
    
    def _calculate_financial_sentiment(self, text: str) -> float:
        """Calculate financial sentiment score."""
        text_lower = text.lower()
        positive_count = 0
        negative_count = 0
        
        for word in self.financial_sentiment_words['positive']:
            positive_count += text_lower.count(word)
        
        for word in self.financial_sentiment_words['negative']:
            negative_count += text_lower.count(word)
        
        total_words = positive_count + negative_count
        if total_words == 0:
            return 0.0
        
        return (positive_count - negative_count) / total_words
    
    def _calculate_combined_sentiment(self, vader_scores: Dict[str, float], 
                                   textblob_polarity: float, 
                                   financial_sentiment: float) -> float:
        """Calculate combined sentiment score."""
        # Weighted combination of different sentiment measures
        weights = {
            'vader': 0.4,
            'textblob': 0.3,
            'financial': 0.3
        }
        
        combined = (
            weights['vader'] * vader_scores['compound'] +
            weights['textblob'] * textblob_polarity +
            weights['financial'] * financial_sentiment
        )
        
        return np.clip(combined, -1.0, 1.0)
    
    def extract_topic_features(self, texts: List[str], n_topics: int = 10) -> Optional[np.ndarray]:
        """Extract topic features using LDA."""
        try:
            # Clean texts
            cleaned_texts = [TextProcessor.clean_text(text) for text in texts]
            
            # Create TF-IDF matrix
            vectorizer = TfidfVectorizer(
                max_features=500,
                stop_words='english',
                min_df=2,
                max_df=0.95
            )
            tfidf_matrix = vectorizer.fit_transform(cleaned_texts)
            
            # Fit LDA model
            if self.lda_model is None:
                self.lda_model = LatentDirichletAllocation(
                    n_components=n_topics,
                    random_state=42,
                    max_iter=100
                )
            
            topic_features = self.lda_model.fit_transform(tfidf_matrix)
            
            return topic_features
            
        except Exception as e:
            logger.warning(f"Error extracting topic features: {e}")
            return None
    
    def get_feature_importance(self, analysis_df: pd.DataFrame, target_column: str = 'combined_sentiment') -> Dict[str, float]:
        """Get feature importance for analysis."""
        try:
            from sklearn.ensemble import RandomForestRegressor
            from sklearn.model_selection import train_test_split
            
            # Prepare features and target
            feature_columns = [col for col in analysis_df.columns 
                             if col not in ['tweet_id', 'username', 'timestamp', 'content', target_column]]
            
            X = analysis_df[feature_columns].fillna(0)
            y = analysis_df[target_column].fillna(0)
            
            # Train model
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            model = RandomForestRegressor(n_estimators=100, random_state=42)
            model.fit(X_train, y_train)
            
            # Get feature importance
            importance = dict(zip(feature_columns, model.feature_importances_))
            
            # Sort by importance
            sorted_importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))
            
            return sorted_importance
            
        except Exception as e:
            logger.warning(f"Error calculating feature importance: {e}")
            return {}
    
    def generate_analysis_report(self, analysis_df: pd.DataFrame) -> str:
        """Generate analysis report."""
        report = []
        report.append("=== Text Analysis Report ===")
        report.append(f"Total tweets analyzed: {len(analysis_df)}")
        report.append(f"Total features extracted: {len(analysis_df.columns)}")
        
        # Sentiment statistics
        if 'combined_sentiment' in analysis_df.columns:
            sentiment_stats = analysis_df['combined_sentiment'].describe()
            report.append(f"\nSentiment Statistics:")
            report.append(f"  Mean: {sentiment_stats['mean']:.3f}")
            report.append(f"  Std: {sentiment_stats['std']:.3f}")
            report.append(f"  Min: {sentiment_stats['min']:.3f}")
            report.append(f"  Max: {sentiment_stats['max']:.3f}")
        
        # Market relevance
        if 'market_relevance_score' in analysis_df.columns:
            market_relevance = analysis_df['market_relevance_score'].mean()
            report.append(f"\nAverage market relevance: {market_relevance:.3f}")
        
        # Feature importance
        importance = self.get_feature_importance(analysis_df)
        if importance:
            report.append(f"\nTop 5 Most Important Features:")
            for i, (feature, score) in enumerate(list(importance.items())[:5]):
                report.append(f"  {i+1}. {feature}: {score:.3f}")
        
        return "\n".join(report)
