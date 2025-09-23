"""
Test suite for TalkToMe Academic Document RAG System.

This package contains comprehensive tests for all components:
- DOI extraction and validation
- Crossref API integration  
- Bibliography management
- Citation formatting
- LLM-RAG integration
- Document processing pipeline

Run tests with: uv run python -m pytest tests/
"""

import sys
from pathlib import Path

# Add src to path for testing
src_path = Path(__file__).parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))