"""
Data storage module for efficient storage and retrieval of tweet data.
"""

import os
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from typing import List, Dict, Any, Optional, Union
from pathlib import Path
from datetime import datetime
import json

from ..utils.logger import logger, perf_logger
from ..utils.config import config
from ..utils.helpers import MemoryOptimizer


class DataStorage:
    """Efficient data storage using Parquet format."""
    
    def __init__(self, storage_path: Optional[str] = None):
        """Initialize data storage."""
        self.storage_path = storage_path or config.get('paths.processed_data', 'data/processed')
        self.raw_path = config.get('paths.raw_data', 'data/raw')
        self.outputs_path = config.get('paths.outputs', 'data/outputs')
        
        # Create directories if they don't exist
        Path(self.storage_path).mkdir(parents=True, exist_ok=True)
        Path(self.raw_path).mkdir(parents=True, exist_ok=True)
        Path(self.outputs_path).mkdir(parents=True, exist_ok=True)
        
        # Storage configuration
        self.storage_config = config.get('data_processing.storage', {})
        self.compression = self.storage_config.get('compression', 'snappy')
        self.batch_size = self.storage_config.get('batch_size', 1000)
    
    def save_tweets(self, tweets: List[Dict[str, Any]], filename: Optional[str] = None, 
                   format: str = 'parquet') -> str:
        """Save tweets to storage."""
        perf_logger.start_timer("save_tweets")
        
        if not tweets:
            logger.warning("No tweets to save")
            return ""
        
        # Generate filename if not provided
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"tweets_{timestamp}.{format}"
        
        # Flatten engagement_metrics and convert lists to strings
        flattened_tweets = []
        for tweet in tweets:
            flattened_tweet = tweet.copy()
            
            # Flatten engagement metrics
            if 'engagement_metrics' in flattened_tweet and isinstance(flattened_tweet['engagement_metrics'], dict):
                for key, value in flattened_tweet['engagement_metrics'].items():
                    flattened_tweet[f'engagement_{key}'] = value
                del flattened_tweet['engagement_metrics']
            
            # Flatten sentiment_indicators
            if 'sentiment_indicators' in flattened_tweet and isinstance(flattened_tweet['sentiment_indicators'], dict):
                for key, value in flattened_tweet['sentiment_indicators'].items():
                    flattened_tweet[f'sentiment_{key}'] = value
                del flattened_tweet['sentiment_indicators']
            
            # Convert lists to strings and ensure proper data types for Parquet compatibility
            for key, value in flattened_tweet.items():
                if isinstance(value, list):
                    flattened_tweet[key] = ', '.join(str(item) for item in value) if value else ''
                elif isinstance(value, dict):
                    # Convert dictionaries to JSON strings
                    import json
                    flattened_tweet[key] = json.dumps(value)
                elif isinstance(value, (int, float)) and key.endswith('_length'):
                    # Keep numeric lengths as integers
                    flattened_tweet[key] = int(value)
                elif isinstance(value, (int, float)):
                    # Convert other numeric values to strings for consistency
                    flattened_tweet[key] = str(value)
            
            flattened_tweets.append(flattened_tweet)
        
        # Convert to DataFrame
        df = pd.DataFrame(flattened_tweets)
        
        # Optimize memory usage
        df = MemoryOptimizer.optimize_dataframe_memory(df)
        
        # Save based on format
        if format.lower() == 'parquet':
            filepath = self._save_parquet(df, filename)
        elif format.lower() == 'csv':
            filepath = self._save_csv(df, filename)
        elif format.lower() == 'json':
            filepath = self._save_json(tweets, filename)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Saved {len(tweets)} tweets to {filepath}")
        perf_logger.end_timer("save_tweets")
        
        return filepath
    
    def _save_parquet(self, df: pd.DataFrame, filename: str) -> str:
        """Save DataFrame as Parquet file."""
        filepath = os.path.join(self.storage_path, filename)
        
        # Define schema for better compression and type safety
        schema = self._get_parquet_schema(df)
        
        # Convert DataFrame to PyArrow Table
        table = pa.Table.from_pandas(df, schema=schema)
        
        # Write Parquet file
        pq.write_table(
            table,
            filepath,
            compression=self.compression,
            use_dictionary=True,
            write_statistics=True
        )
        
        return filepath
    
    def _save_csv(self, df: pd.DataFrame, filename: str) -> str:
        """Save DataFrame as CSV file."""
        filepath = os.path.join(self.storage_path, filename)
        
        df.to_csv(
            filepath,
            index=False,
            encoding='utf-8',
            compression='gzip' if filename.endswith('.gz') else None
        )
        
        return filepath
    
    def _save_json(self, tweets: List[Dict[str, Any]], filename: str) -> str:
        """Save tweets as JSON file."""
        filepath = os.path.join(self.storage_path, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(tweets, f, indent=2, ensure_ascii=False, default=str)
        
        return filepath
    
    def _get_parquet_schema(self, df: pd.DataFrame) -> pa.Schema:
        """Get optimized Parquet schema for DataFrame."""
        schema_dict = {}
        
        for column, dtype in df.dtypes.items():
            if dtype == 'object':
                # String columns
                schema_dict[column] = pa.string()
            elif dtype == 'int64':
                schema_dict[column] = pa.int64()
            elif dtype == 'int32':
                schema_dict[column] = pa.int32()
            elif dtype == 'int16':
                schema_dict[column] = pa.int16()
            elif dtype == 'int8':
                schema_dict[column] = pa.int8()
            elif dtype == 'float64':
                schema_dict[column] = pa.float64()
            elif dtype == 'float32':
                schema_dict[column] = pa.float32()
            elif dtype == 'bool':
                schema_dict[column] = pa.bool_()
            else:
                # Default to string for unknown types
                schema_dict[column] = pa.string()
        
        return pa.schema(schema_dict)
    
    def load_tweets(self, filename: str, format: Optional[str] = None) -> pd.DataFrame:
        """Load tweets from storage."""
        perf_logger.start_timer("load_tweets")
        
        # Determine format from filename if not provided
        if not format:
            format = filename.split('.')[-1].lower()
        
        filepath = os.path.join(self.storage_path, filename)
        
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")
        
        # Load based on format
        if format == 'parquet':
            df = pd.read_parquet(filepath)
        elif format == 'csv':
            df = pd.read_csv(filepath)
        elif format == 'json':
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            df = pd.DataFrame(data)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Loaded {len(df)} tweets from {filepath}")
        perf_logger.end_timer("load_tweets")
        
        return df
    
    def save_raw_tweets(self, tweets: List[Dict[str, Any]], filename: Optional[str] = None) -> str:
        """Save raw tweets before processing."""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"raw_tweets_{timestamp}.json"
        
        filepath = os.path.join(self.raw_path, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(tweets, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Saved {len(tweets)} raw tweets to {filepath}")
        return filepath
    
    def save_analysis_results(self, results: Dict[str, Any], filename: Optional[str] = None) -> str:
        """Save analysis results."""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"analysis_results_{timestamp}.json"
        
        filepath = os.path.join(self.outputs_path, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Saved analysis results to {filepath}")
        return filepath
    
    def batch_save_tweets(self, tweets: List[Dict[str, Any]], base_filename: str = "tweets") -> List[str]:
        """Save tweets in batches for memory efficiency."""
        saved_files = []
        
        for i in range(0, len(tweets), self.batch_size):
            batch = tweets[i:i + self.batch_size]
            batch_filename = f"{base_filename}_batch_{i//self.batch_size + 1}.parquet"
            
            filepath = self.save_tweets(batch, batch_filename)
            saved_files.append(filepath)
        
        logger.info(f"Saved {len(tweets)} tweets in {len(saved_files)} batches")
        return saved_files
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        stats = {
            'processed_files': 0,
            'raw_files': 0,
            'output_files': 0,
            'total_size_mb': 0
        }
        
        # Count files in each directory
        for path, key in [(self.storage_path, 'processed_files'), 
                         (self.raw_path, 'raw_files'), 
                         (self.outputs_path, 'output_files')]:
            if os.path.exists(path):
                files = list(Path(path).glob('*'))
                stats[key] = len(files)
                
                # Calculate total size
                total_size = sum(f.stat().st_size for f in files if f.is_file())
                stats['total_size_mb'] += total_size / (1024 * 1024)
        
        return stats
    
    def cleanup_old_files(self, days_old: int = 7) -> int:
        """Clean up files older than specified days."""
        cutoff_time = datetime.now().timestamp() - (days_old * 24 * 60 * 60)
        removed_count = 0
        
        for path in [self.storage_path, self.raw_path, self.outputs_path]:
            if os.path.exists(path):
                for file_path in Path(path).glob('*'):
                    if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
                        file_path.unlink()
                        removed_count += 1
        
        logger.info(f"Cleaned up {removed_count} old files")
        return removed_count
    
    def list_files(self, path_type: str = 'processed') -> List[str]:
        """List files in specified path."""
        if path_type == 'processed':
            path = self.storage_path
        elif path_type == 'raw':
            path = self.raw_path
        elif path_type == 'outputs':
            path = self.outputs_path
        else:
            raise ValueError(f"Invalid path type: {path_type}")
        
        if not os.path.exists(path):
            return []
        
        files = [f.name for f in Path(path).glob('*') if f.is_file()]
        return sorted(files)
    
    def get_file_info(self, filename: str, path_type: str = 'processed') -> Dict[str, Any]:
        """Get information about a specific file."""
        if path_type == 'processed':
            path = self.storage_path
        elif path_type == 'raw':
            path = self.raw_path
        elif path_type == 'outputs':
            path = self.outputs_path
        else:
            raise ValueError(f"Invalid path type: {path_type}")
        
        filepath = os.path.join(path, filename)
        
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")
        
        stat = os.stat(filepath)
        
        info = {
            'filename': filename,
            'path': filepath,
            'size_bytes': stat.st_size,
            'size_mb': stat.st_size / (1024 * 1024),
            'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'format': filename.split('.')[-1].lower()
        }
        
        # Get row count for Parquet files
        if info['format'] == 'parquet':
            try:
                df = pd.read_parquet(filepath)
                info['row_count'] = len(df)
                info['columns'] = list(df.columns)
            except Exception as e:
                logger.warning(f"Could not read Parquet file info: {e}")
        
        return info


class StreamingDataStorage(DataStorage):
    """Streaming data storage for real-time data processing."""
    
    def __init__(self, storage_path: Optional[str] = None, buffer_size: int = 100):
        """Initialize streaming storage."""
        super().__init__(storage_path)
        self.buffer_size = buffer_size
        self.buffer = []
        self.buffer_lock = None  # Would use threading.Lock in production
    
    def add_tweet(self, tweet: Dict[str, Any]):
        """Add tweet to buffer."""
        self.buffer.append(tweet)
        
        if len(self.buffer) >= self.buffer_size:
            self.flush_buffer()
    
    def flush_buffer(self):
        """Flush buffer to storage."""
        if self.buffer:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"streaming_tweets_{timestamp}.parquet"
            
            self.save_tweets(self.buffer, filename)
            self.buffer.clear()
            
            logger.info(f"Flushed {len(self.buffer)} tweets to storage")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.flush_buffer()
