"""
Logging configuration and utilities for the Market Intelligence System.
"""

import logging
import logging.handlers
import os
from pathlib import Path
from typing import Optional
from datetime import datetime

from .config import config


class SystemLogger:
    """Centralized logging system for the application."""
    
    def __init__(self, name: str = "market_intelligence"):
        """Initialize logger with configuration."""
        self.name = name
        self.logger = self._setup_logger()
    
    def _setup_logger(self) -> logging.Logger:
        """Set up logger with file and console handlers."""
        logger = logging.getLogger(self.name)
        logger.setLevel(getattr(logging, config.get('logging.level', 'INFO')))
        
        # Clear existing handlers
        logger.handlers.clear()
        
        # Create formatter
        formatter = logging.Formatter(
            config.get('logging.format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # File handler with rotation
        log_config = config.get_logging_config()
        log_file = log_config.get('file', 'logs/system.log')
        
        # Create logs directory if it doesn't exist
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=self._parse_size(log_config.get('max_file_size', '10MB')),
            backupCount=log_config.get('backup_count', 5)
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        return logger
    
    def _parse_size(self, size_str: str) -> int:
        """Parse size string (e.g., '10MB') to bytes."""
        size_str = size_str.upper()
        if size_str.endswith('KB'):
            return int(size_str[:-2]) * 1024
        elif size_str.endswith('MB'):
            return int(size_str[:-2]) * 1024 * 1024
        elif size_str.endswith('GB'):
            return int(size_str[:-2]) * 1024 * 1024 * 1024
        else:
            return int(size_str)
    
    def info(self, message: str, **kwargs):
        """Log info message."""
        self.logger.info(message, **kwargs)
    
    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self.logger.debug(message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self.logger.warning(message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message."""
        self.logger.error(message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message."""
        self.logger.critical(message, **kwargs)
    
    def exception(self, message: str, **kwargs):
        """Log exception with traceback."""
        self.logger.exception(message, **kwargs)


class PerformanceLogger:
    """Logger for performance metrics and timing."""
    
    def __init__(self, logger: SystemLogger):
        """Initialize performance logger."""
        self.logger = logger
        self.start_times = {}
    
    def start_timer(self, operation: str):
        """Start timing an operation."""
        self.start_times[operation] = datetime.now()
        self.logger.info(f"Started: {operation}")
    
    def end_timer(self, operation: str):
        """End timing an operation and log duration."""
        if operation in self.start_times:
            duration = datetime.now() - self.start_times[operation]
            self.logger.info(f"Completed: {operation} in {duration.total_seconds():.2f} seconds")
            del self.start_times[operation]
        else:
            self.logger.warning(f"Timer for {operation} was not started")
    
    def log_metric(self, metric_name: str, value: float, unit: str = ""):
        """Log a performance metric."""
        self.logger.info(f"Metric - {metric_name}: {value} {unit}")


# Global logger instances
logger = SystemLogger()
perf_logger = PerformanceLogger(logger)
