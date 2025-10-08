"""
Data deduplication module for removing duplicate tweets.
"""

import hashlib
from typing import List, Dict, Any, Set, Tuple
import pandas as pd
from difflib import SequenceMatcher
from collections import defaultdict

from ..utils.logger import logger, perf_logger
from ..utils.helpers import TextProcessor


class DeduplicationEngine:
    """Advanced deduplication engine for tweet data."""
    
    def __init__(self, similarity_threshold: float = 0.8):
        """Initialize deduplication engine."""
        self.similarity_threshold = similarity_threshold
        self.deduplication_methods = {
            'exact_hash': self._exact_hash_deduplication,
            'content_similarity': self._content_similarity_deduplication,
            'fuzzy_matching': self._fuzzy_matching_deduplication,
            'semantic_similarity': self._semantic_similarity_deduplication
        }
    
    def deduplicate_tweets(self, tweets: List[Dict[str, Any]], method: str = 'content_similarity') -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Remove duplicate tweets using specified method."""
        perf_logger.start_timer("deduplication")
        
        if method not in self.deduplication_methods:
            raise ValueError(f"Unknown deduplication method: {method}")
        
        original_count = len(tweets)
        
        # Apply deduplication
        deduplicated_tweets, stats = self.deduplication_methods[method](tweets)
        
        final_count = len(deduplicated_tweets)
        removed_count = original_count - final_count
        
        stats.update({
            'original_count': original_count,
            'final_count': final_count,
            'removed_count': removed_count,
            'deduplication_rate': removed_count / original_count if original_count > 0 else 0
        })
        
        logger.info(f"Deduplication completed: {removed_count} duplicates removed "
                   f"({stats['deduplication_rate']:.2%})")
        
        perf_logger.end_timer("deduplication")
        
        return deduplicated_tweets, stats
    
    def _exact_hash_deduplication(self, tweets: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Remove exact duplicates using content hash."""
        seen_hashes = set()
        unique_tweets = []
        duplicate_hashes = []
        
        for tweet in tweets:
            content_hash = tweet.get('content_hash')
            if content_hash and content_hash not in seen_hashes:
                seen_hashes.add(content_hash)
                unique_tweets.append(tweet)
            else:
                duplicate_hashes.append(content_hash)
        
        stats = {
            'method': 'exact_hash',
            'duplicate_hashes': len(duplicate_hashes),
            'unique_hashes': len(seen_hashes)
        }
        
        return unique_tweets, stats
    
    def _content_similarity_deduplication(self, tweets: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Remove similar tweets based on content similarity."""
        unique_tweets = []
        similarity_groups = defaultdict(list)
        removed_count = 0
        
        for tweet in tweets:
            content = tweet.get('content', '')
            if not content:
                continue
            
            # Normalize content for comparison
            normalized_content = TextProcessor.clean_text(content).lower()
            
            # Check similarity with existing tweets
            is_duplicate = False
            for existing_tweet in unique_tweets:
                existing_content = TextProcessor.clean_text(existing_tweet.get('content', '')).lower()
                
                similarity = self._calculate_similarity(normalized_content, existing_content)
                
                if similarity >= self.similarity_threshold:
                    # Group similar tweets
                    content_hash = existing_tweet.get('content_hash', '')
                    similarity_groups[content_hash].append(tweet)
                    is_duplicate = True
                    removed_count += 1
                    break
            
            if not is_duplicate:
                unique_tweets.append(tweet)
        
        stats = {
            'method': 'content_similarity',
            'similarity_threshold': self.similarity_threshold,
            'similarity_groups': len(similarity_groups),
            'removed_count': removed_count
        }
        
        return unique_tweets, stats
    
    def _fuzzy_matching_deduplication(self, tweets: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Remove duplicates using fuzzy string matching."""
        unique_tweets = []
        fuzzy_groups = defaultdict(list)
        removed_count = 0
        
        for tweet in tweets:
            content = tweet.get('content', '')
            if not content:
                continue
            
            # Check fuzzy similarity with existing tweets
            is_duplicate = False
            for existing_tweet in unique_tweets:
                existing_content = existing_tweet.get('content', '')
                
                # Use SequenceMatcher for fuzzy matching
                similarity = SequenceMatcher(None, content, existing_content).ratio()
                
                if similarity >= self.similarity_threshold:
                    content_hash = existing_tweet.get('content_hash', '')
                    fuzzy_groups[content_hash].append(tweet)
                    is_duplicate = True
                    removed_count += 1
                    break
            
            if not is_duplicate:
                unique_tweets.append(tweet)
        
        stats = {
            'method': 'fuzzy_matching',
            'similarity_threshold': self.similarity_threshold,
            'fuzzy_groups': len(fuzzy_groups),
            'removed_count': removed_count
        }
        
        return unique_tweets, stats
    
    def _semantic_similarity_deduplication(self, tweets: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Remove duplicates using semantic similarity (simplified version)."""
        # This is a simplified implementation
        # In a production system, you would use word embeddings or transformer models
        
        unique_tweets = []
        semantic_groups = defaultdict(list)
        removed_count = 0
        
        # Extract key terms from each tweet
        tweet_terms = []
        for tweet in tweets:
            content = tweet.get('content', '')
            terms = self._extract_key_terms(content)
            tweet_terms.append((tweet, terms))
        
        for tweet, terms in tweet_terms:
            if not terms:
                continue
            
            # Check semantic similarity with existing tweets
            is_duplicate = False
            for existing_tweet, existing_terms in tweet_terms[:len(unique_tweets)]:
                if not existing_terms:
                    continue
                
                # Calculate Jaccard similarity of terms
                similarity = self._calculate_jaccard_similarity(terms, existing_terms)
                
                if similarity >= self.similarity_threshold:
                    content_hash = existing_tweet.get('content_hash', '')
                    semantic_groups[content_hash].append(tweet)
                    is_duplicate = True
                    removed_count += 1
                    break
            
            if not is_duplicate:
                unique_tweets.append(tweet)
        
        stats = {
            'method': 'semantic_similarity',
            'similarity_threshold': self.similarity_threshold,
            'semantic_groups': len(semantic_groups),
            'removed_count': removed_count
        }
        
        return unique_tweets, stats
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts."""
        if not text1 or not text2:
            return 0.0
        
        # Use SequenceMatcher for similarity
        return SequenceMatcher(None, text1, text2).ratio()
    
    def _calculate_jaccard_similarity(self, set1: Set[str], set2: Set[str]) -> float:
        """Calculate Jaccard similarity between two sets."""
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def _extract_key_terms(self, text: str) -> Set[str]:
        """Extract key terms from text for semantic comparison."""
        # Simple term extraction (in production, use more sophisticated NLP)
        import re
        
        # Remove common words and extract meaningful terms
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        
        # Extract words
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        
        # Filter out stop words and common terms
        key_terms = {word for word in words if word not in stop_words and len(word) > 2}
        
        return key_terms
    
    def deduplicate_dataframe(self, df: pd.DataFrame, method: str = 'content_similarity') -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Deduplicate a pandas DataFrame."""
        # Convert to list of dictionaries
        tweets = df.to_dict('records')
        
        # Apply deduplication
        deduplicated_tweets, stats = self.deduplicate_tweets(tweets, method)
        
        # Convert back to DataFrame
        deduplicated_df = pd.DataFrame(deduplicated_tweets)
        
        return deduplicated_df, stats
    
    def get_deduplication_report(self, stats: Dict[str, Any]) -> str:
        """Generate deduplication report."""
        report = []
        report.append("=== Deduplication Report ===")
        report.append(f"Method: {stats.get('method', 'unknown')}")
        report.append(f"Original count: {stats.get('original_count', 0)}")
        report.append(f"Final count: {stats.get('final_count', 0)}")
        report.append(f"Removed count: {stats.get('removed_count', 0)}")
        report.append(f"Deduplication rate: {stats.get('deduplication_rate', 0):.2%}")
        
        if 'similarity_threshold' in stats:
            report.append(f"Similarity threshold: {stats['similarity_threshold']}")
        
        if 'similarity_groups' in stats:
            report.append(f"Similarity groups: {stats['similarity_groups']}")
        
        return "\n".join(report)


class AdvancedDeduplicationEngine(DeduplicationEngine):
    """Advanced deduplication with multiple strategies."""
    
    def __init__(self, similarity_threshold: float = 0.8):
        """Initialize advanced deduplication engine."""
        super().__init__(similarity_threshold)
        self.strategies = ['exact_hash', 'content_similarity', 'fuzzy_matching']
    
    def multi_strategy_deduplication(self, tweets: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Apply multiple deduplication strategies."""
        perf_logger.start_timer("multi_strategy_deduplication")
        
        original_count = len(tweets)
        current_tweets = tweets.copy()
        strategy_stats = {}
        
        # Apply each strategy sequentially
        for strategy in self.strategies:
            logger.info(f"Applying deduplication strategy: {strategy}")
            
            current_tweets, stats = self.deduplication_methods[strategy](current_tweets)
            strategy_stats[strategy] = stats
            
            logger.info(f"Strategy {strategy}: {stats.get('removed_count', 0)} duplicates removed")
        
        final_count = len(current_tweets)
        total_removed = original_count - final_count
        
        overall_stats = {
            'original_count': original_count,
            'final_count': final_count,
            'total_removed': total_removed,
            'overall_deduplication_rate': total_removed / original_count if original_count > 0 else 0,
            'strategy_stats': strategy_stats
        }
        
        logger.info(f"Multi-strategy deduplication completed: {total_removed} total duplicates removed")
        perf_logger.end_timer("multi_strategy_deduplication")
        
        return current_tweets, overall_stats
