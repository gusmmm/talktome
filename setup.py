"""
TalkToMe - Academic Document RAG System
Setup configuration for development and deployment.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read version from src/__init__.py
version = {}
with open("src/__init__.py") as f:
    exec(f.read(), version)

# Read long description from README
long_description = (Path(__file__).parent / "README_Enhanced.md").read_text(encoding="utf-8")

setup(
    name="talktome",
    version=version["__version__"],
    author="TalkToMe Project",
    description="Academic Document RAG System with DOI Integration and Bibliography Management",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/gusmmm/talktome",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "Topic :: Scientific/Engineering :: Information Analysis",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
    ],
    python_requires=">=3.10",
    install_requires=[
        "faiss-cpu>=1.12.0",
        "langchain-community>=0.3.29",
        "langchain-core>=0.3.76", 
        "langchain-huggingface>=0.3.1",
        "langchain-openai>=0.3.33",
        "langchain-text-splitters>=0.3.11",
        "docling>=2.9.2",
        # DOI extraction and academic metadata
        "crossref-commons>=0.0.7",
        "pdfplumber>=0.10.0",
        "pypdf>=4.0.0",
        "scholarly>=1.7.0",
        # Enhanced metadata handling
        "requests>=2.31.0",
        "requests-cache>=1.1.0", 
        "dateparser>=1.2.0",
        # Bibliography and citation management
        "pybtex>=0.24.0",
        "citeproc-py>=0.6.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "isort>=5.0.0",
            "mypy>=1.0.0",
        ],
        "docs": [
            "mkdocs>=1.5.0",
            "mkdocs-material>=9.0.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "talktome=examples.main_enhanced:main",
            "talktome-manage=tools.manage_db:main",
            "talktome-chat=tools.search_chat:main",
            "talktome-search=tools.search:main",
        ],
    },
)