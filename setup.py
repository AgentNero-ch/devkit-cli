"""Backward-compatible setup.py for older pip versions."""

from setuptools import setup, find_packages

setup(
    name="devkit-cli",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "click>=8.0",
        "rich>=13.0",
        "pyyaml>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "devkit=devkit.cli:main",
        ],
    },
    python_requires=">=3.8",
)
