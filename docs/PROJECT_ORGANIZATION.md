# Project Organization

## Overview
The TalkToMe project has been reorganized following Python best practices for maintainability and easy development.

## Project Structure

```
talktome/
├── src/                          # Core source code
│   ├── __init__.py              # Package initialization with exports
│   ├── doi_extractor.py         # DOI extraction from PDFs/text
│   ├── crossref_client.py       # Crossref API integration
│   ├── bibliography_manager.py  # Bibliography management & export
│   ├── enhanced_processor.py    # Main integration layer
│   ├── document_loader.py       # Document processing
│   ├── database.py              # FAISS database management
│   └── qa_system.py             # QA system with citations
├── tests/                        # All test files
│   ├── __init__.py              # Test package init
│   ├── test_doi_extraction.py   # DOI extraction tests
│   ├── test_bibliography.py     # Bibliography tests
│   ├── test_complete_integration.py  # Integration tests
│   ├── test_doi_simple.py       # Simple DOI tests
│   └── demo_doi_pipeline.py     # Demo/pipeline tests
├── docs/                         # Documentation
│   ├── TECHNICAL_DOCS.md        # Technical documentation
│   ├── TODO_Phase2.md           # Next phase planning
│   ├── QUICK_REFERENCE.md       # Quick reference guide
│   ├── DOI_IMPLEMENTATION_COMPLETE.md  # DOI implementation docs
│   └── BIBLIOGRAPHY_IMPLEMENTATION_COMPLETE.md  # Bibliography docs
├── examples/                     # Example usage scripts
│   ├── main.py                  # Basic usage example
│   └── main_enhanced.py         # Enhanced features example
├── scripts/                      # Utility scripts
│   ├── extract_markdown.py      # Markdown extraction
│   ├── inspect_faiss.py         # FAISS database inspection
│   └── query_faiss.py          # FAISS querying
├── config/                       # Configuration
│   └── settings.py              # Application settings
├── tools/                        # Development tools
│   ├── manage_db.py             # Database management
│   ├── quick_chat.py            # Quick chat interface
│   ├── search_chat.py           # Search chat interface
│   └── search.py                # Search utilities
├── documents/                    # Document storage
│   ├── pdfs/                    # PDF documents
│   └── markdown/                # Markdown documents
├── databases/                    # FAISS databases
│   └── main_collection/         # Main document collection
├── files/                        # Legacy file storage
├── setup.py                     # Package setup
├── pyproject.toml               # Project configuration
├── README.md                    # Main documentation
└── README_Enhanced.md           # Enhanced features documentation
```

## Key Improvements

### 1. Proper Python Package Structure
- All core code moved to `src/` directory
- Proper `__init__.py` files for package imports
- Clean separation of concerns

### 2. Organized Testing
- All tests moved to `tests/` directory
- Fixed import paths to use new structure
- Maintained test functionality

### 3. Documentation Consolidation
- All documentation moved to `docs/` directory
- Technical specs and implementation guides organized
- Easy to find and maintain

### 4. Clear Separation of Concerns
- `examples/` - Usage examples and demos
- `scripts/` - Utility and maintenance scripts
- `tools/` - Development tools and interfaces
- `config/` - Application configuration

### 5. Dependency Management
- Complete dependency specification in `pyproject.toml`
- Added missing `langchain-ollama` dependency
- Clean package management with `uv`

## Import Patterns

### Core Module Imports
```python
from src.doi_extractor import DOIExtractor
from src.crossref_client import CrossrefClient
from src.bibliography_manager import BibliographyManager
from src.enhanced_processor import EnhancedDocumentProcessor
```

### Package-Level Imports (via __init__.py)
```python
from src import (
    DOIExtractor,
    CrossrefClient, 
    BibliographyManager,
    EnhancedDocumentProcessor,
    DocumentDatabase,
    DocumentQASystem
)
```

## Development Workflow

### Running Tests
```bash
# Run all tests
uv run python -m pytest tests/

# Run specific test
uv run python tests/test_doi_extraction.py

# Run demo
uv run python tests/demo_doi_pipeline.py
```

### Running Examples
```bash
# Basic usage
uv run python examples/main.py

# Enhanced features
uv run python examples/main_enhanced.py
```

### Using Scripts
```bash
# Inspect FAISS database
uv run python scripts/inspect_faiss.py

# Extract markdown
uv run python scripts/extract_markdown.py
```

## Benefits

1. **Maintainability**: Clear structure makes code easy to navigate and modify
2. **Testability**: Organized tests with proper imports make testing reliable
3. **Scalability**: Proper package structure supports future expansion
4. **Collaboration**: Standard Python conventions make onboarding easier
5. **Documentation**: Centralized docs improve knowledge sharing

## Next Steps

With this organized structure, the project is ready for:
- Phase 2B: Web Frontend Development (React + FastAPI)
- Enhanced testing and CI/CD setup
- Package distribution and deployment
- Team collaboration and code reviews

The reorganization provides a solid foundation for continued development and maintenance.