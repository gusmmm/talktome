"""
TalkToMe - Academic Document RAG System with DOI Integration and Bibliography Management

This package provides a comprehensive solution for processing academic papers,
extracting DOIs, managing bibliographies, and integrating with LLM-RAG systems.

Key Components:
- DOI extraction and validation
- Crossref API integration for metadata
- Bibliography management (BibTeX, RIS, EndNote)
- Citation formatting (APA, MLA, Chicago)  
- LLM-RAG integration with source traceability
- Multi-document semantic search

Usage:
    from talktome import EnhancedDocumentProcessor
    
    processor = EnhancedDocumentProcessor(
        database=db,
        crossref_email="user@example.com",
        enable_doi_extraction=True
    )
    
    result = processor.process_document("paper.pdf")
"""

__version__ = "2.1.0"
__author__ = "TalkToMe Project"

# Core imports for easy access
from .enhanced_processor import EnhancedDocumentProcessor
from .bibliography_manager import BibliographyManager, BibliographyEntry, CitationStyle
from .doi_extractor import DOIExtractor
from .crossref_client import CrossrefClient, CrossrefMetadata
from .document_loader import SemanticDocumentLoader
from .database import DocumentDatabase
from .qa_system import DocumentQASystem

__all__ = [
    "EnhancedDocumentProcessor",
    "BibliographyManager", 
    "BibliographyEntry",
    "CitationStyle",
    "DOIExtractor",
    "CrossrefClient",
    "CrossrefMetadata", 
    "SemanticDocumentLoader",
    "DocumentDatabase",
    "DocumentQASystem"
]