"""
Setup script to allow `pip install -e .` for the project.
This makes the 'app' package importable from anywhere inside the project.
"""

from setuptools import setup, find_packages

setup(
    name="media-review-system",
    version="1.0.0",
    packages=find_packages(),
    python_requires=">=3.11",
)