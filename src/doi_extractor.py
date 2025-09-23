"""
DOI extraction and academic metadata retrieval system.
"""

import re
import logging
from typing import Optional, Dict, Any, List, Union
from pathlib import Path
import pypdf
import pdfplumber
from datetime import datetime
from dataclasses import dataclass, field

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class EnhancedDocumentMetadata:
    """Enhanced metadata structure for academic documents with DOI support."""
    # Original fields
    source_file: str
    document_id: str
    title: str
    authors: List[str]
    file_size: int
    process_time: float
    convert_time: float
    total_chunks: int
    chunk_index: int
    section: str
    subsection: str
    headers: List[str]
    
    # New DOI and academic fields
    doi: Optional[str] = None
    journal: Optional[str] = None
    publication_date: Optional[datetime] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    publisher: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    abstract: Optional[str] = None
    citation_count: Optional[int] = None
    url: Optional[str] = None
    
    # Processing metadata
    doi_extraction_method: Optional[str] = None
    crossref_metadata_retrieved: bool = False
    metadata_confidence: float = 0.0


class DOIExtractor:
    """
    Advanced DOI extraction from PDFs and text using multiple methods.
    
    Uses a multi-stage approach:
    1. pypdf for basic text extraction
    2. pdfplumber for more detailed text analysis
    3. Regular expressions for DOI pattern matching
    4. Fallback methods for edge cases
    """
    
    # Common DOI regex patterns
    DOI_PATTERNS = [
        # Standard DOI format: 10.xxxx/xxxxx
        re.compile(r'10\.\d{4,}(?:\.\d+)?\/[^\s\]\)]+', re.IGNORECASE),
        
        # DOI with "doi:" prefix
        re.compile(r'doi:\s*10\.\d{4,}(?:\.\d+)?\/[^\s\]\)]+', re.IGNORECASE),
        
        # DOI in URL format
        re.compile(r'(?:https?:\/\/)?(?:dx\.)?doi\.org\/10\.\d{4,}(?:\.\d+)?\/[^\s\]\)]+', re.IGNORECASE),

        # Tolerate optional whitespace immediately after the slash (common in PDFs/MD)
        re.compile(r'10\.\d{4,}(?:\.\d+)?\/\s*[^\s\]\)]+', re.IGNORECASE),
        
        # DOI with various prefixes
        re.compile(r'(?:DOI|doi|Doi)[\s:]*10\.\d{4,}(?:\.\d+)?\/[^\s\]\)]+', re.IGNORECASE),
    ]
    
    def __init__(self):
        """Initialize the DOI extractor."""
        self.extraction_stats = {
            'pypdf_attempts': 0,
            'pdfplumber_attempts': 0,
            'successful_extractions': 0,
            'failed_extractions': 0
        }
    
    def extract_doi_from_pdf(self, pdf_path: Union[str, Path]) -> Optional[str]:
        """
        Extract DOI from PDF using multiple methods.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            DOI string if found, None otherwise
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            logger.warning(f"PDF file not found: {pdf_path}")
            return None
        
        logger.info(f"Extracting DOI from: {pdf_path.name}")
        
        # Method 1: Try pypdf (fast, basic)
        doi = self._extract_with_pypdf(pdf_path)
        if doi:
            logger.info(f"DOI found with pypdf: {doi}")
            return doi
        
        # Method 2: Try pdfplumber (slower, more thorough)
        doi = self._extract_with_pdfplumber(pdf_path)
        if doi:
            logger.info(f"DOI found with pdfplumber: {doi}")
            return doi
        
        logger.warning(f"No DOI found in: {pdf_path.name}")
        self.extraction_stats['failed_extractions'] += 1
        return None
    
    def _extract_with_pypdf(self, pdf_path: Path) -> Optional[str]:
        """Extract DOI using pypdf library."""
        self.extraction_stats['pypdf_attempts'] += 1
        
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                
                # Check first 3 pages (DOI usually on first page)
                max_pages = min(3, len(pdf_reader.pages))
                
                for page_num in range(max_pages):
                    page = pdf_reader.pages[page_num]
                    text = page.extract_text()
                    
                    doi = self.extract_doi_from_text(text)
                    if doi:
                        logger.debug(f"pypdf found DOI on page {page_num + 1}")
                        return doi
                        
        except Exception as e:
            logger.error(f"pypdf extraction failed: {e}")
            
        return None
    
    def _extract_with_pdfplumber(self, pdf_path: Path) -> Optional[str]:
        """Extract DOI using pdfplumber library."""
        self.extraction_stats['pdfplumber_attempts'] += 1
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Check first 3 pages
                max_pages = min(3, len(pdf.pages))
                
                for page_num in range(max_pages):
                    page = pdf.pages[page_num]
                    text = page.extract_text()
                    
                    if text:
                        doi = self.extract_doi_from_text(text)
                        if doi:
                            logger.debug(f"pdfplumber found DOI on page {page_num + 1}")
                            return doi
                            
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {e}")
            
        return None
    
    def extract_doi_from_text(self, text: str) -> Optional[str]:
        """
        Extract DOI from text using regex patterns.
        
        Args:
            text: Text content to search
            
        Returns:
            Cleaned DOI string if found, None otherwise
        """
        if not text:
            return None

        # Normalize text: remove zero-width chars/soft hyphens and collapse spaces around slash in DOI-like sequences
        # This helps match cases like "10.3390/ jcm12093188" seen in some converted PDFs/Markdown
        normalized = text
        try:
            # Remove zero-width spaces and soft hyphens
            normalized = re.sub('[\u200B\u200C\u200D\u2060\u00AD]', '', normalized)
            # Collapse whitespace around the slash following a DOI registrant
            normalized = re.sub(r'(10\.[\d]{4,}(?:\.[\d]+)?)[\t\r\f\v ]*\/[\t\r\f\v ]*', r'\1/', normalized)
        except Exception:
            # If normalization fails for any reason, fall back to original text
            normalized = text

        # Try each pattern in order of preference
        for pattern in self.DOI_PATTERNS:
            matches = pattern.findall(normalized)

            for match in matches:
                # Clean up the match
                doi = self._clean_doi(match)

                # Validate the cleaned DOI
                if self.validate_doi_format(doi):
                    self.extraction_stats['successful_extractions'] += 1
                    return doi

        return None

    
    def _clean_doi(self, raw_doi: str) -> str:
        """
        Clean and normalize a raw DOI string.

        Args:
            raw_doi: Raw DOI string from regex match

        Returns:
            Cleaned DOI string
        """
        # Remove common prefixes
        doi = re.sub(r'^(?:DOI|doi|Doi)[\s:]*', '', raw_doi, flags=re.IGNORECASE)

        # Remove URL prefixes
        doi = re.sub(r'^(?:https?:\/\/)?(?:dx\.)?doi\.org\/', '', doi, flags=re.IGNORECASE)

        # Remove any internal whitespace introduced by PDF/Markdown conversion
        doi = re.sub(r'\s+', '', doi)

        # Remove soft hyphens and zero-width spaces inside the DOI
        doi = re.sub('[\u200B\u200C\u200D\u2060\u00AD]', '', doi)

        # Remove trailing punctuation that's not part of DOI
        doi = re.sub(r'[.,;:]+$', '', doi)

        # Remove trailing whitespace
        doi = doi.strip()

        return doi
    
    def validate_doi_format(self, doi: str) -> bool:
        """
        Validate DOI format according to standard patterns.
        
        Args:
            doi: DOI string to validate
            
        Returns:
            True if valid DOI format, False otherwise
        """
        if not doi:
            return False
        
        # Basic DOI format: 10.xxxx/xxxxx
        pattern = re.compile(r'^10\.\d{4,}(?:\.\d+)?\/[^\s\]\)]+$')
        
        is_valid = bool(pattern.match(doi))
        
        if is_valid:
            # Additional validation checks
            
            # DOI shouldn't be too short or too long
            if len(doi) < 10 or len(doi) > 200:
                return False
            
            # Should contain at least one slash after the registrant code
            if '/' not in doi or doi.count('/') < 1:
                return False
            
            # Registrant code should be reasonable (4-7 digits)
            registrant = doi.split('/')[0].split('.')[1]
            if not (4 <= len(registrant) <= 7):
                return False
        
        return is_valid
    
    def get_extraction_stats(self) -> Dict[str, int]:
        """Get statistics about DOI extraction attempts."""
        return self.extraction_stats.copy()
    
    def reset_stats(self) -> None:
        """Reset extraction statistics."""
        self.extraction_stats = {
            'pypdf_attempts': 0,
            'pdfplumber_attempts': 0,
            'successful_extractions': 0,
            'failed_extractions': 0
        }


# Example usage and testing
if __name__ == "__main__":
    # Initialize extractor
    extractor = DOIExtractor()
    
    # Test DOI validation
    test_dois = [
        "10.1038/nature12373",  # Valid
        "10.1016/j.cell.2019.02.029",  # Valid
        "invalid-doi",  # Invalid
        "10.1000/test",  # Valid format
        "",  # Invalid (empty)
    ]
    
    print("Testing DOI validation:")
    for test_doi in test_dois:
        is_valid = extractor.validate_doi_format(test_doi)
        print(f"  {test_doi:<30} -> {'✅ Valid' if is_valid else '❌ Invalid'}")
    
    # Test text extraction
    test_text = """
    This is a sample academic paper.
    DOI: 10.1038/nature12373
    Published in Nature journal.
    """
    
    extracted_doi = extractor.extract_doi_from_text(test_text)
    print(f"\nExtracted DOI from text: {extracted_doi}")
    
    # Show stats
    print(f"\nExtraction stats: {extractor.get_extraction_stats()}")