"""
Data validation module for collected Twitter data.
"""

import re
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd

from ..utils.logger import logger


class TweetDataValidator:
    """Validator for tweet data quality and consistency."""
    
    def __init__(self):
        """Initialize validator with validation rules."""
        self.validation_rules = {
            'min_content_length': 10,
            'max_content_length': 1000,
            'required_fields': ['username', 'timestamp', 'content', 'engagement_metrics'],
            'valid_hashtag_pattern': r'^#[a-zA-Z0-9_]+$',
            'valid_mention_pattern': r'^@[a-zA-Z0-9_]+$'
        }
    
    def validate_tweet(self, tweet: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a single tweet and return validation results."""
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'score': 1.0
        }
        
        # Check required fields
        for field in self.validation_rules['required_fields']:
            if field not in tweet:
                validation_result['errors'].append(f"Missing required field: {field}")
                validation_result['is_valid'] = False
        
        if not validation_result['is_valid']:
            return validation_result
        
        # Validate content
        content_validation = self._validate_content(tweet['content'])
        validation_result['errors'].extend(content_validation['errors'])
        validation_result['warnings'].extend(content_validation['warnings'])
        
        # Validate timestamp
        timestamp_validation = self._validate_timestamp(tweet['timestamp'])
        validation_result['errors'].extend(timestamp_validation['errors'])
        validation_result['warnings'].extend(timestamp_validation['warnings'])
        
        # Validate engagement metrics
        engagement_validation = self._validate_engagement_metrics(tweet['engagement_metrics'])
        validation_result['errors'].extend(engagement_validation['errors'])
        validation_result['warnings'].extend(engagement_validation['warnings'])
        
        # Validate hashtags
        if 'hashtags' in tweet:
            hashtag_validation = self._validate_hashtags(tweet['hashtags'])
            validation_result['warnings'].extend(hashtag_validation['warnings'])
        
        # Validate mentions
        if 'mentions' in tweet:
            mention_validation = self._validate_mentions(tweet['mentions'])
            validation_result['warnings'].extend(mention_validation['warnings'])
        
        # Calculate quality score
        validation_result['score'] = self._calculate_quality_score(validation_result)
        
        # Update validity based on errors
        if validation_result['errors']:
            validation_result['is_valid'] = False
        
        return validation_result
    
    def _validate_content(self, content: str) -> Dict[str, List[str]]:
        """Validate tweet content."""
        result = {'errors': [], 'warnings': []}
        
        if not isinstance(content, str):
            result['errors'].append("Content must be a string")
            return result
        
        content_length = len(content.strip())
        
        if content_length < self.validation_rules['min_content_length']:
            result['errors'].append(f"Content too short: {content_length} characters")
        
        if content_length > self.validation_rules['max_content_length']:
            result['warnings'].append(f"Content very long: {content_length} characters")
        
        # Check for suspicious patterns
        if self._is_spam_content(content):
            result['warnings'].append("Content appears to be spam")
        
        if self._is_bot_content(content):
            result['warnings'].append("Content appears to be from a bot")
        
        return result
    
    def _validate_timestamp(self, timestamp: str) -> Dict[str, List[str]]:
        """Validate tweet timestamp."""
        result = {'errors': [], 'warnings': []}
        
        try:
            # Parse timestamp
            if 'T' in timestamp:
                tweet_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            else:
                tweet_time = datetime.fromisoformat(timestamp)
            
            # Check if timestamp is reasonable
            now = datetime.now()
            if tweet_time > now:
                result['errors'].append("Timestamp is in the future")
            
            # Check if timestamp is too old (more than 7 days)
            if (now - tweet_time).days > 7:
                result['warnings'].append("Tweet is older than 7 days")
            
        except (ValueError, TypeError) as e:
            result['errors'].append(f"Invalid timestamp format: {e}")
        
        return result
    
    def _validate_engagement_metrics(self, metrics: Dict[str, Any]) -> Dict[str, List[str]]:
        """Validate engagement metrics."""
        result = {'errors': [], 'warnings': []}
        
        required_metrics = ['likes', 'retweets', 'replies']
        
        for metric in required_metrics:
            if metric not in metrics:
                result['errors'].append(f"Missing engagement metric: {metric}")
                continue
            
            value = metrics[metric]
            if not isinstance(value, (int, float)):
                result['errors'].append(f"Invalid {metric} value type: {type(value)}")
            elif value < 0:
                result['errors'].append(f"Negative {metric} value: {value}")
            elif value > 1000000:  # Suspiciously high engagement
                result['warnings'].append(f"Unusually high {metric}: {value}")
        
        return result
    
    def _validate_hashtags(self, hashtags: List[str]) -> Dict[str, List[str]]:
        """Validate hashtags."""
        result = {'warnings': []}
        
        for hashtag in hashtags:
            if not re.match(self.validation_rules['valid_hashtag_pattern'], hashtag):
                result['warnings'].append(f"Invalid hashtag format: {hashtag}")
        
        if len(hashtags) > 10:
            result['warnings'].append(f"Too many hashtags: {len(hashtags)}")
        
        return result
    
    def _validate_mentions(self, mentions: List[str]) -> Dict[str, List[str]]:
        """Validate mentions."""
        result = {'warnings': []}
        
        for mention in mentions:
            if not re.match(self.validation_rules['valid_mention_pattern'], mention):
                result['warnings'].append(f"Invalid mention format: {mention}")
        
        if len(mentions) > 5:
            result['warnings'].append(f"Too many mentions: {len(mentions)}")
        
        return result
    
    def _is_spam_content(self, content: str) -> bool:
        """Check if content appears to be spam."""
        spam_indicators = [
            r'follow\s+me',
            r'click\s+here',
            r'free\s+money',
            r'guaranteed\s+profit',
            r'get\s+rich\s+quick',
            r'limited\s+time\s+offer'
        ]
        
        content_lower = content.lower()
        for pattern in spam_indicators:
            if re.search(pattern, content_lower):
                return True
        
        return False
    
    def _is_bot_content(self, content: str) -> bool:
        """Check if content appears to be from a bot."""
        bot_indicators = [
            r'^\d+/\d+/\d+',  # Date patterns
            r'^RT\s+@',       # Retweet patterns
            r'^\$[A-Z]{1,5}\s+',  # Stock symbol patterns
            r'price\s+alert',
            r'breaking\s+news'
        ]
        
        for pattern in bot_indicators:
            if re.search(pattern, content, re.IGNORECASE):
                return True
        
        return False
    
    def _calculate_quality_score(self, validation_result: Dict[str, Any]) -> float:
        """Calculate quality score based on validation results."""
        score = 1.0
        
        # Deduct for errors
        score -= len(validation_result['errors']) * 0.3
        
        # Deduct for warnings
        score -= len(validation_result['warnings']) * 0.1
        
        return max(0.0, min(1.0, score))
    
    def validate_batch(self, tweets: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate a batch of tweets."""
        validation_results = []
        valid_tweets = []
        invalid_tweets = []
        
        for tweet in tweets:
            result = self.validate_tweet(tweet)
            validation_results.append(result)
            
            if result['is_valid']:
                valid_tweets.append(tweet)
            else:
                invalid_tweets.append(tweet)
        
        # Calculate batch statistics
        total_tweets = len(tweets)
        valid_count = len(valid_tweets)
        invalid_count = len(invalid_tweets)
        
        avg_quality_score = sum(r['score'] for r in validation_results) / total_tweets if total_tweets > 0 else 0
        
        # Collect all errors and warnings
        all_errors = []
        all_warnings = []
        
        for result in validation_results:
            all_errors.extend(result['errors'])
            all_warnings.extend(result['warnings'])
        
        # Count error and warning types
        error_counts = {}
        warning_counts = {}
        
        for error in all_errors:
            error_type = error.split(':')[0] if ':' in error else error
            error_counts[error_type] = error_counts.get(error_type, 0) + 1
        
        for warning in all_warnings:
            warning_type = warning.split(':')[0] if ':' in warning else warning
            warning_counts[warning_type] = warning_counts.get(warning_type, 0) + 1
        
        batch_result = {
            'total_tweets': total_tweets,
            'valid_tweets': valid_count,
            'invalid_tweets': invalid_count,
            'validity_rate': valid_count / total_tweets if total_tweets > 0 else 0,
            'average_quality_score': avg_quality_score,
            'error_counts': error_counts,
            'warning_counts': warning_counts,
            'validation_results': validation_results,
            'valid_tweets': valid_tweets,
            'invalid_tweets': invalid_tweets
        }
        
        logger.info(f"Batch validation completed: {valid_count}/{total_tweets} tweets valid "
                   f"(quality score: {avg_quality_score:.2f})")
        
        return batch_result
    
    def get_validation_report(self, validation_result: Dict[str, Any]) -> str:
        """Generate a human-readable validation report."""
        report = []
        report.append("=== Tweet Data Validation Report ===")
        report.append(f"Total tweets: {validation_result['total_tweets']}")
        report.append(f"Valid tweets: {validation_result['valid_tweets']}")
        report.append(f"Invalid tweets: {validation_result['invalid_tweets']}")
        report.append(f"Validity rate: {validation_result['validity_rate']:.2%}")
        report.append(f"Average quality score: {validation_result['average_quality_score']:.2f}")
        
        if validation_result['error_counts']:
            report.append("\nError Summary:")
            for error_type, count in validation_result['error_counts'].items():
                report.append(f"  {error_type}: {count}")
        
        if validation_result['warning_counts']:
            report.append("\nWarning Summary:")
            for warning_type, count in validation_result['warning_counts'].items():
                report.append(f"  {warning_type}: {count}")
        
        return "\n".join(report)
