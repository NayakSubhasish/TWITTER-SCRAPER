"""
Setup script for the Market Intelligence System.
"""

from setuptools import setup, find_packages
import os

# Read README file
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Read requirements
with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="market-intelligence-system",
    version="1.0.0",
    author="Qode Advisors LLP",
    author_email="info@qodeadvisors.com",
    description="A comprehensive data collection and analysis system for real-time market intelligence",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/qodeadvisors/market-intelligence-system",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "Topic :: Office/Business :: Financial :: Investment",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.0",
            "black>=21.0",
            "flake8>=3.8",
            "mypy>=0.800",
        ],
        "dashboard": [
            "dash>=2.0",
            "plotly>=5.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "market-intelligence=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.yaml", "*.yml", "*.json"],
    },
    keywords="market intelligence, trading signals, sentiment analysis, twitter analysis, financial data",
    project_urls={
        "Bug Reports": "https://github.com/qodeadvisors/market-intelligence-system/issues",
        "Source": "https://github.com/qodeadvisors/market-intelligence-system",
        "Documentation": "https://github.com/qodeadvisors/market-intelligence-system/blob/main/README.md",
    },
)
