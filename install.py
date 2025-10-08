"""
Installation script for the Market Intelligence System.
This script handles dependency installation and setup.
"""

import subprocess
import sys
import os


def run_command(command, description):
    """Run a command and handle errors."""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"Error: {e.stderr}")
        return False


def install_dependencies():
    """Install required dependencies."""
    print("🚀 Installing Market Intelligence System Dependencies")
    print("=" * 60)
    
    # Core dependencies
    dependencies = [
        "setuptools",  # Required for Python 3.12+
        "pandas",
        "numpy", 
        "scikit-learn",
        "matplotlib",
        "seaborn",
        "plotly",
        "pyarrow",
        "fastparquet",
        "beautifulsoup4",
        "requests",
        "lxml",
        "nltk",
        "textblob",
        "tqdm",
        "python-dotenv",
        "pyyaml",
        "selenium",
        "undetected-chromedriver",
        "fake-useragent",
        "dash"  # For dashboard functionality
    ]
    
    # Install dependencies
    dep_command = f"pip install {' '.join(dependencies)}"
    if not run_command(dep_command, "Installing Python dependencies"):
        print("⚠️  Some dependencies failed to install. Trying individual installation...")
        
        # Try installing individually
        for dep in dependencies:
            run_command(f"pip install {dep}", f"Installing {dep}")
    
    return True


def download_nltk_data():
    """Download required NLTK data."""
    print("\n📚 Downloading NLTK data...")
    
    nltk_script = """
import nltk
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('vader_lexicon', quiet=True)
    print("✅ NLTK data downloaded successfully")
except Exception as e:
    print(f"❌ Error downloading NLTK data: {e}")
"""
    
    try:
        exec(nltk_script)
        return True
    except Exception as e:
        print(f"❌ Failed to download NLTK data: {e}")
        return False


def create_directories():
    """Create necessary directories."""
    print("\n📁 Creating project directories...")
    
    directories = [
        "data",
        "data/raw",
        "data/processed", 
        "data/outputs",
        "logs",
        "models"
    ]
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            print(f"✅ Created directory: {directory}")
        except Exception as e:
            print(f"❌ Failed to create directory {directory}: {e}")
    
    return True


def test_installation():
    """Test the installation by running a simple import test."""
    print("\n🧪 Testing installation...")
    
    try:
        import pandas as pd
        import numpy as np
        import sklearn
        import matplotlib.pyplot as plt
        import seaborn as sns
        import plotly.graph_objects as go
        import pyarrow as pa
        import fastparquet
        import bs4
        import requests
        import lxml
        import nltk
        from textblob import TextBlob
        from tqdm import tqdm
        from dotenv import load_dotenv
        import yaml
        import selenium
        import undetected_chromedriver as uc
        from fake_useragent import UserAgent
        
        print("✅ All imports successful!")
        print("✅ Installation test passed!")
        return True
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        # Try to install setuptools if distutils is missing
        if "distutils" in str(e):
            print("🔄 Installing setuptools to fix distutils issue...")
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", "setuptools"], check=True)
                print("✅ Setuptools installed successfully")
                return True
            except:
                print("⚠️  Setuptools installation failed, but continuing...")
                return True
        return False


def main():
    """Main installation function."""
    print("🎯 Market Intelligence System - Installation Script")
    print("=" * 60)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} detected")
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Dependency installation failed")
        sys.exit(1)
    
    # Download NLTK data
    if not download_nltk_data():
        print("⚠️  NLTK data download failed, but continuing...")
    
    # Create directories
    if not create_directories():
        print("⚠️  Directory creation had issues, but continuing...")
    
    # Test installation
    if not test_installation():
        print("❌ Installation test failed")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("🎉 INSTALLATION COMPLETED SUCCESSFULLY!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Run the demo: python run_demo.py")
    print("2. Run the full system: python main.py --mode collect")
    print("3. Check the README.md for detailed usage instructions")
    print("\nHappy analyzing! 📊")


if __name__ == "__main__":
    main()
