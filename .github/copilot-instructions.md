# Project overview
This repository contains the source code for RAG systems using LLMs and vector databases with advanced academic paper processing. It includes implementations for document retrieval, embedding generation, DOI extraction, academic metadata enhancement, bibliography management, and integration with various LLMs to facilitate advanced question-answering and information retrieval tasks.

Designed specifically for scientific papers with professional-grade metadata extraction, citation management, and bibliography integration.

## technical details
- **Language**: Python
- IMPORTANT RULE: always use `uv` to manage dependencies and run scripts
- **Phase 2.1 Complete**: DOI extraction, Crossref API integration, and Zotero-style bibliography management

## Key Features Implemented
- **DOI Extraction**: Automatic detection from PDFs and text using multiple methods (pypdf, pdfplumber, regex)
- **Academic Metadata**: Complete paper metadata via Crossref API (journal, authors, citations, dates)
- **Enhanced Citations**: Rich source citations with journal names, publication years, citation counts
- **Bibliography Management**: Professional BibTeX, RIS, EndNote export with APA/MLA/Chicago formatting
- **LLM-RAG Integration**: Structured JSON metadata for seamless AI consumption with source traceability
- **Reference Validation**: DOI validation, duplicate detection, citation completeness scoring
- **Smart Caching**: Request caching and rate limiting for Crossref API
- **Confidence Scoring**: Metadata quality assessment for reliability

## Core Modules
- `src/doi_extractor.py` - Multi-method DOI extraction from documents
- `src/crossref_client.py` - Crossref API integration with caching and rate limiting  
- `src/bibliography_manager.py` - Complete bibliography management with export capabilities
- `src/enhanced_processor.py` - Integration layer connecting all components
- `src/document_loader.py` - Enhanced document processing with DOI integration
- `src/database.py` - Multi-document FAISS database manager
- `src/qa_system.py` - QA system with enhanced academic citations

## instructions
- the user manual is in the README.md file and README_Enhanced.md file
- **DOI implementation**: DOI_IMPLEMENTATION_COMPLETE.md
- **Bibliography implementation**: BIBLIOGRAPHY_IMPLEMENTATION_COMPLETE.md
- the code is documented with docstrings and comments
- the code is modular and organized in folders by functionality
- the next steps and implementation plans are outlined in the TECHNICAL_DOCS.md and TODO_Phase2.md files
- move and create all test files in the `tests` folder
- **Test files**: test_doi_extraction.py, test_doi_simple.py, demo_doi_pipeline.py, test_bibliography.py, test_complete_integration.py
- after implementing new features, update the copilot-instructions.md file with the new instructions and the relevant files like the TECHNICAL_DOCS.md file and the TODO_Phase2.md file

## DOI & Bibliography Integration Usage
```python
# Enable DOI extraction and bibliography management
from src.enhanced_processor import EnhancedDocumentProcessor

processor = EnhancedDocumentProcessor(
    database=document_db,
    crossref_email="user@example.com",  # For polite API usage
    enable_doi_extraction=True
)

# Process document with complete integration
result = processor.process_document("paper.pdf")

# Export bibliography in various formats
bibtex = processor.export_bibliography("bibtex")
ris = processor.export_bibliography("ris") 
json_export = processor.export_bibliography("json")  # LLM-ready

# Get LLM context with source mapping
context = processor.get_enhanced_database_context()
```

## Dependencies Added
- crossref-commons>=0.0.7 (Crossref API)
- pdfplumber>=0.10.0 (PDF text extraction)  
- pypdf>=4.0.0 (Alternative PDF extraction)
- scholarly>=1.7.0 (Academic metadata)
- requests-cache>=1.1.0 (API caching)
- dateparser>=1.2.0 (Date parsing)
- pybtex>=0.24.0 (BibTeX processing)
- citeproc-py>=0.6.0 (Citation formatting)

## Phase 2.1 Complete Features
- ✅ DOI Extraction (pypdf, pdfplumber, regex patterns)
- ✅ Crossref API Integration (rate limiting, caching)
- ✅ BibTeX/RIS/EndNote Export
- ✅ APA/MLA/Chicago Citation Formatting
- ✅ Reference Validation (DOI validation, duplicate detection)
- ✅ LLM-RAG Integration (JSON structures, source mapping)
- ✅ Quality Assessment (confidence scoring, completeness)

## Next Phase
Phase 2B: Web Frontend Development (React + FastAPI) - See TODO_Phase2.md