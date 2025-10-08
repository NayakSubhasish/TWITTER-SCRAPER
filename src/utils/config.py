"""
Configuration management module for the Market Intelligence System.
"""

import yaml
import os
from typing import Dict, Any, List
from pathlib import Path


class Config:
    """Configuration manager for the system."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize configuration from YAML file."""
        self.config_path = config_path
        self._config = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as file:
                config = yaml.safe_load(file)
            return config
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file {self.config_path} not found")
        except yaml.YAMLError as e:
            raise ValueError(f"Error parsing configuration file: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key (supports dot notation)."""
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_hashtags(self) -> List[str]:
        """Get list of target hashtags."""
        return self.get('data_collection.hashtags', [])
    
    def get_target_tweets(self) -> int:
        """Get target number of tweets to collect."""
        return self.get('data_collection.target_tweets', 2000)
    
    def get_browser_config(self) -> Dict[str, Any]:
        """Get browser configuration for Selenium."""
        return self.get('data_collection.browser', {})
    
    def get_rate_limits(self) -> Dict[str, Any]:
        """Get rate limiting configuration."""
        return self.get('data_collection.rate_limits', {})
    
    def get_data_paths(self) -> Dict[str, str]:
        """Get data directory paths."""
        paths = self.get('paths', {})
        return {
            'data_dir': paths.get('data_dir', 'data'),
            'raw_data': paths.get('raw_data', 'data/raw'),
            'processed_data': paths.get('processed_data', 'data/processed'),
            'outputs': paths.get('outputs', 'data/outputs'),
            'logs': paths.get('logs', 'logs'),
            'models': paths.get('models', 'models')
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self.get('logging', {})
    
    def get_performance_config(self) -> Dict[str, Any]:
        """Get performance configuration."""
        return self.get('performance', {})
    
    def create_directories(self):
        """Create necessary directories if they don't exist."""
        paths = self.get_data_paths()
        
        for path_name, path_value in paths.items():
            Path(path_value).mkdir(parents=True, exist_ok=True)
    
    def reload(self):
        """Reload configuration from file."""
        self._config = self._load_config()


# Global configuration instance
config = Config()
