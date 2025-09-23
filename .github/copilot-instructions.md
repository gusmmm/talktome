# Project overview
This repository contains the source code for RAG systems using LLMs and vector databases with advanced academic paper processing. It includes implementations for document retrieval, embedding generation, DOI extraction, academic metadata enhancement, and integration with various LLMs to facilitate advanced question-answering and information retrieval tasks.

Designed specifically for scientific papers with professional-grade metadata extraction and citation management.

## technical details
- **Language**: Python
- IMPORTANT RULE: always use `uv` to manage dependencies and run scripts
- **NEW**: DOI extraction and Crossref API integration implemented (Phase 2.1 complete)

## Key Features Implemented
- **DOI Extraction**: Automatic detection from PDFs and text using multiple methods (pypdf, pdfplumber, regex)
- **Academic Metadata**: Complete paper metadata via Crossref API (journal, authors, citations, dates)
- **Enhanced Citations**: Rich source citations with journal names, publication years, citation counts
- **Smart Caching**: Request caching and rate limiting for Crossref API
- **Confidence Scoring**: Metadata quality assessment for reliability

## Core Modules
- `src/doi_extractor.py` - Multi-method DOI extraction from documents
- `src/crossref_client.py` - Crossref API integration with caching and rate limiting  
- `src/document_loader.py` - Enhanced document processing with DOI integration
- `src/database.py` - Multi-document FAISS database manager
- `src/qa_system.py` - QA system with enhanced academic citations

## instructions
- the user manual is in the README.md file and README_Enhanced.md file
- **NEW**: DOI implementation details in DOI_IMPLEMENTATION_COMPLETE.md
- the code is documented with docstrings and comments
- the code is modular and organized in folders by functionality
- the next steps and implementation plans are outlined in the TECHNICAL_DOCS.md and TODO_Phase2.md files
- move and create all test files in the `tests` folder
- **NEW**: Test files for DOI functionality: test_doi_extraction.py, test_doi_simple.py, demo_doi_pipeline.py
- after implementing new features, update the copilot-instructions.md file with the new instructions and the relevant files like the TECHNICAL_DOCS.md file and the TODO_Phase2.md file

## DOI Integration Usage
```python
# Enable DOI extraction in document loader
from src.document_loader import SemanticDocumentLoader

loader = SemanticDocumentLoader(
    file_path="paper.pdf",
    extract_doi=True,
    crossref_email="user@example.com"  # For polite API usage
)

# Documents now have enhanced metadata
chunks = list(loader.lazy_load())
metadata = chunks[0].metadata

# Available fields: doi, journal, publication_date, citation_count, 
#                  volume, issue, pages, publisher, keywords, abstract
```

## Dependencies Added for DOI
- crossref-commons>=0.0.7 (Crossref API)
- pdfplumber>=0.10.0 (PDF text extraction)  
- pypdf>=4.0.0 (Alternative PDF extraction)
- scholarly>=1.7.0 (Academic metadata)
- requests-cache>=1.1.0 (API caching)
- dateparser>=1.2.0 (Date parsing)

## Next Phase
Phase 2B: Web Frontend Development (React + FastAPI) - See TODO_Phase2.md