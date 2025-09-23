"""
Enhanced metadata extractor with fallback systems for documents without DOIs.

This module provides comprehensive metadata extraction that works even when
DOI extraction fails, extracting title, authors, keywords, and other metadata
directly from document content.
"""

import re
import logging
from typing import Optional, List, Dict, Any, Tuple
from pathlib import Path
from datetime import datetime, date
import dateparser

from src.metadata_schema import AcademicMetadata, DocumentType, MetadataQuality

logger = logging.getLogger(__name__)


class FallbackMetadataExtractor:
    """Extract metadata from document content when DOI extraction fails."""
    
    def __init__(self):
        """Initialize the fallback extractor."""
        # Common academic keywords for document type classification
        self.review_keywords = [
            "literature review", "systematic review", "meta-analysis", 
            "review article", "narrative review", "scoping review"
        ]
        
        self.research_keywords = [
            "study", "research", "investigation", "analysis", "experiment",
            "clinical trial", "randomized", "controlled trial"
        ]
        
        # Journal name patterns
        self.journal_patterns = [
            r"Published in:?\s*([^.\n\r]+)",
            r"Journal:?\s*([^.\n\r]+)", 
            r"Citation:.*?(\w+\s+(?:Journal|Review|Medicine|Science)\w*)",
            r"Source:?\s*([^.\n\r]+)",
            r"In:?\s*([A-Z][^.\n\r]+(?:Journal|Review|Medicine|Science)[^.\n\r]*)"
        ]
        
        # Date patterns
        self.date_patterns = [
            r"Published:?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})",
            r"Accepted:?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})",
            r"Received:?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})",
            r"(\d{4})\s*Update",  # For titles like "2023 Update on..."
            r"(\d{1,2}\s+\w+\s+\d{4})",  # "28 April 2023"
            r"(\w+\s+\d{1,2},?\s+\d{4})"  # "April 28, 2023"
        ]
        
        # Author patterns - improved to catch different formats
        self.author_patterns = [
            # Look for author lines with institutional affiliations
            r"([A-Z][a-zA-Z]*\s+[A-Z][a-zA-Z]*\s*\d*(?:\s*,\s*[A-Z][a-zA-Z]*\s+[A-Z][a-zA-Z]*\s*\d*)*)",
            # Standard author format with dots
            r"([A-Z][a-zA-Z]*\s[A-Z]\.(?:\s*,\s*[A-Z][a-zA-Z]*\s[A-Z]\.)*)",
            # First Last format
            r"([A-Z][a-z]+\s+[A-Z][a-z]*\.?(?:\s*,\s*[A-Z][a-z]+\s+[A-Z][a-z]*\.?)*)",
            # Look for patterns after specific keywords
            r"(?:Authors?|By):?\s*([^.\n\r]+)",
        ]
        
        logger.info("Fallback metadata extractor initialized")
    
    def extract_enhanced_metadata(
        self,
        title: str,
        authors: List[str],
        markdown_content: str,
        pdf_path: Optional[str] = None
    ) -> Tuple[AcademicMetadata, str, List[str]]:
        """
        Extract enhanced metadata using fallback methods.
        
        Args:
            title: Document title from document loader
            authors: Authors list from document loader
            markdown_content: Full markdown content of the document
            pdf_path: Optional path to original PDF
        
        Returns:
            Tuple of (AcademicMetadata, enhanced_title, enhanced_authors)
        """
        logger.info("🔍 Extracting enhanced metadata with fallback methods")
        
        # Extract better title if current title is poor
        enhanced_title = self._extract_better_title(title, markdown_content)
        
        # Extract better authors if current authors are poor
        enhanced_authors = self._extract_better_authors(authors, markdown_content)
        
        # Extract journal information
        journal = self._extract_journal(markdown_content)
        
        # Extract publication date
        publication_date, publication_year = self._extract_publication_date(markdown_content, enhanced_title)
        
        # Extract keywords
        keywords = self._extract_keywords(markdown_content)
        
        # Extract abstract
        abstract = self._extract_abstract(markdown_content)
        
        # Classify document type
        document_type = self._classify_document_type(enhanced_title, markdown_content)
        
        # Extract subject areas
        subject_areas = self._extract_subject_areas(enhanced_title, markdown_content, keywords)
        
        # Extract additional metadata
        volume, issue, pages = self._extract_publication_details(markdown_content)
        publisher = self._extract_publisher(markdown_content)
        
        # Create academic metadata
        academic_metadata = AcademicMetadata(
            doi=None,  # No DOI available
            journal=journal,
            publisher=publisher,
            publication_date=publication_date,
            publication_year=publication_year,
            volume=volume,
            issue=issue,
            pages=pages,
            document_type=document_type,
            subject_areas=subject_areas,
            keywords=keywords,
            abstract=abstract,
            confidence_score=0.0,  # Will be calculated
            extraction_methods=["fallback_content_analysis"]
        )
        
        # Update quality assessment
        academic_metadata.update_quality_assessment()
        
        # Adjust confidence based on what we found
        confidence_adjustments = 0
        if journal:
            confidence_adjustments += 0.2
        if publication_date:
            confidence_adjustments += 0.2
        if keywords:
            confidence_adjustments += 0.1
        if abstract:
            confidence_adjustments += 0.1
        if enhanced_title != title:
            confidence_adjustments += 0.1  # Found better title
        if len(enhanced_authors) > len(authors):
            confidence_adjustments += 0.1  # Found more authors
        
        academic_metadata.confidence_score = min(1.0, academic_metadata.confidence_score + confidence_adjustments)
        academic_metadata.update_quality_assessment()
        
        logger.info(f"✅ Enhanced metadata extracted:")
        logger.info(f"   Title: {enhanced_title[:50]}...")
        logger.info(f"   Authors: {enhanced_authors}")
        logger.info(f"   Journal: {journal or 'Not found'}")
        logger.info(f"   Year: {publication_year or 'Not found'}")
        logger.info(f"   Keywords: {len(keywords)} found")
        logger.info(f"   Quality: {academic_metadata.metadata_quality.value}")
        logger.info(f"   Confidence: {academic_metadata.confidence_score:.2f}")
        
        return academic_metadata, enhanced_title, enhanced_authors
    
    def _extract_better_title(self, current_title: str, content: str) -> str:
        """Extract a better title from document content."""
        # Check if current title is generic or truncated
        generic_titles = ["review", "article", "paper", "document", "study"]
        is_generic = any(current_title.lower().strip() == generic.lower() for generic in generic_titles)
        
        if not is_generic and len(current_title.strip()) > 10:
            return current_title  # Current title seems fine
        
        lines = content.split('\n')
        
        # Look for the first substantial header (markdown ## or #)
        for i, line in enumerate(lines[:20]):  # Check first 20 lines
            line = line.strip()
            
            # Skip images, citations, and short lines
            if (line.startswith('<!-- image -->') or 
                line.startswith('Citation:') or 
                len(line) < 10):
                continue
                
            # Look for markdown headers
            if line.startswith('## ') and len(line) > 10:
                title = line[3:].strip()
                # Skip generic headers
                if title.lower() not in generic_titles and len(title) > 15:
                    logger.info(f"🔍 Found better title: {title}")
                    return title
            
            elif line.startswith('# ') and len(line) > 10:
                title = line[2:].strip()
                if title.lower() not in generic_titles and len(title) > 15:
                    logger.info(f"🔍 Found better title: {title}")
                    return title
            
            # Look for title patterns in plain text (first substantial line)
            elif (not line.startswith('#') and 
                  not line.startswith('*') and
                  len(line) > 20 and
                  line[0].isupper()):
                # Check if it looks like a title (title case, substantial length)
                words = line.split()
                if len(words) >= 4 and sum(1 for w in words if w[0].isupper()) >= len(words) * 0.7:
                    logger.info(f"🔍 Found better title: {line}")
                    return line
        
        return current_title  # Keep original if no better title found
    
    def _extract_better_authors(self, current_authors: List[str], content: str) -> List[str]:
        """Extract better author information from content."""
        # If current authors look like copyright text, try to find real authors
        if (current_authors and 
            any("copyright" in author.lower() or "license" in author.lower() or len(author) > 200 
                for author in current_authors)):
            
            # Look for specific author patterns in the content
            lines = content.split('\n')
            
            # Look for author lines that come after title but before abstract
            in_author_section = False
            for i, line in enumerate(lines[:50]):  # Check first 50 lines
                line = line.strip()
                
                # Skip empty lines and images
                if not line or line.startswith('<!-- image -->'):
                    continue
                
                # After we see a title (##), look for authors
                if line.startswith('## ') and len(line) > 15:
                    in_author_section = True
                    continue
                    
                # If we're in the author section, look for author patterns
                if in_author_section and line and not line.startswith('#'):
                    # Check for author-like patterns
                    # Pattern: "Matteo Guarino 1 , Benedetta Perna 1 , Alice Eleonora Cesaro 1"
                    author_match = re.match(r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]*)*(?:\s+\d+)?(?:\s*,\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]*)*(?:\s+\d+)?)*)', line)
                    if author_match:
                        authors_text = author_match.group(1)
                        # Split by comma and clean
                        authors = []
                        for author in re.split(r'\s*,\s*', authors_text):
                            # Remove numbers at the end (affiliation markers)
                            author_clean = re.sub(r'\s+\d+\s*$', '', author).strip()
                            if (len(author_clean) > 3 and 
                                not any(skip in author_clean.lower() for skip in ['copyright', 'license', 'email', 'correspondence'])):
                                authors.append(author_clean)
                        
                        if authors:
                            logger.info(f"🔍 Found better authors: {authors}")
                            return authors
                    
                    # If we hit a substantial line that's not authors, stop looking
                    if (len(line) > 50 and 
                        not re.match(r'^[A-Z][a-zA-Z\s,\d]*$', line)):
                        break
            
            # Fallback to pattern matching
            for pattern in self.author_patterns:
                matches = re.findall(pattern, content, re.MULTILINE | re.IGNORECASE)
                if matches:
                    # Clean and split authors
                    authors_text = matches[0]
                    # Split by comma and clean
                    authors = [author.strip() for author in re.split(r'[,;]', authors_text)]
                    # Filter out non-author text
                    clean_authors = []
                    for author in authors:
                        if (len(author) > 3 and 
                            re.match(r'^[A-Z][a-zA-Z\s\.]+$', author.strip()) and
                            not any(skip in author.lower() for skip in ['copyright', 'license', 'email'])):
                            clean_authors.append(author.strip())
                    
                    if clean_authors:
                        logger.info(f"🔍 Found better authors: {clean_authors}")
                        return clean_authors
        
        return current_authors
    
    def _extract_journal(self, content: str) -> Optional[str]:
        """Extract journal name from content."""
        for pattern in self.journal_patterns:
            matches = re.findall(pattern, content, re.MULTILINE | re.IGNORECASE)
            if matches:
                journal = matches[0].strip()
                # Clean up journal name
                journal = re.sub(r'^\W+|\W+$', '', journal)  # Remove leading/trailing punctuation
                if len(journal) > 5 and not journal.lower().startswith('http'):
                    logger.info(f"🔍 Found journal: {journal}")
                    return journal
        return None
    
    def _extract_publication_date(self, content: str, title: str) -> Tuple[Optional[date], Optional[int]]:
        """Extract publication date from content or title."""
        # First try to extract from title (e.g., "2023 Update on...")
        year_match = re.search(r'(\d{4})\s+Update', title, re.IGNORECASE)
        if year_match:
            year = int(year_match.group(1))
            logger.info(f"🔍 Found year in title: {year}")
            return None, year
        
        # Try date patterns in content
        for pattern in self.date_patterns:
            matches = re.findall(pattern, content, re.MULTILINE | re.IGNORECASE)
            if matches:
                date_str = matches[0]
                try:
                    # Try to parse the date
                    parsed_date = dateparser.parse(date_str)
                    if parsed_date and parsed_date.year >= 1990:  # Reasonable year range
                        logger.info(f"🔍 Found publication date: {parsed_date.date()}")
                        return parsed_date.date(), parsed_date.year
                except:
                    # If full date parsing fails, try to extract just the year
                    year_match = re.search(r'(\d{4})', date_str)
                    if year_match:
                        year = int(year_match.group(1))
                        if 1990 <= year <= datetime.now().year:
                            logger.info(f"🔍 Found publication year: {year}")
                            return None, year
        
        return None, None
    
    def _extract_keywords(self, content: str) -> List[str]:
        """Extract keywords from content."""
        keywords = []
        
        # Look for explicit keywords sections
        keyword_patterns = [
            r'Keywords?:?\s*([^.\n\r]+)',
            r'Key words?:?\s*([^.\n\r]+)',
            r'Mots-clés:?\s*([^.\n\r]+)'  # French keywords
        ]
        
        for pattern in keyword_patterns:
            matches = re.findall(pattern, content, re.MULTILINE | re.IGNORECASE)
            if matches:
                keyword_text = matches[0]
                # Split and clean keywords
                extracted_keywords = [kw.strip() for kw in re.split(r'[,;]', keyword_text)]
                keywords.extend([kw for kw in extracted_keywords if len(kw) > 2])
                break
        
        # If no explicit keywords found, extract from title and abstract
        if not keywords:
            # Extract meaningful terms from content
            medical_terms = re.findall(
                r'\b(?:mortality|morbidity|patients?|clinical|medical|treatment|therapy|diagnosis|prognosis|sepsis|burn|infection|surgery|medicine)\b',
                content.lower()
            )
            keywords = list(set(medical_terms))[:5]  # Limit to 5 most common
        
        if keywords:
            logger.info(f"🔍 Found keywords: {keywords}")
        
        return keywords
    
    def _extract_abstract(self, content: str) -> Optional[str]:
        """Extract abstract from content."""
        # Look for explicit abstract sections
        abstract_patterns = [
            r'Abstract:?\s*([^#\n]*(?:\n(?!##?)[^#\n]*)*)',
            r'SUMMARY\.?\s*([^#\n]*(?:\n(?!##?)[^#\n]*)*)',
            r'Background:.*?Conclusions?:.*?([^#\n]*(?:\n(?!##?)[^#\n]*)*)'
        ]
        
        for pattern in abstract_patterns:
            matches = re.findall(pattern, content, re.MULTILINE | re.IGNORECASE | re.DOTALL)
            if matches:
                abstract = matches[0].strip()
                # Clean up abstract
                abstract = re.sub(r'\s+', ' ', abstract)  # Normalize whitespace
                abstract = re.sub(r'^\W+|\W+$', '', abstract)  # Remove leading/trailing punctuation
                
                if len(abstract) > 50:  # Reasonable length for an abstract
                    logger.info(f"🔍 Found abstract: {abstract[:100]}...")
                    return abstract
        
        return None
    
    def _classify_document_type(self, title: str, content: str) -> DocumentType:
        """Classify document type based on content."""
        title_and_content = (title + " " + content[:1000]).lower()
        
        # Check for review articles
        if any(keyword in title_and_content for keyword in self.review_keywords):
            return DocumentType.REVIEW_ARTICLE
        
        # Check for research articles
        if any(keyword in title_and_content for keyword in self.research_keywords):
            return DocumentType.RESEARCH_ARTICLE
        
        # Check for other types
        if "conference" in title_and_content or "proceedings" in title_and_content:
            return DocumentType.CONFERENCE_PAPER
        
        if "preprint" in title_and_content or "arxiv" in title_and_content:
            return DocumentType.PREPRINT
        
        # Default to research article
        return DocumentType.RESEARCH_ARTICLE
    
    def _extract_subject_areas(self, title: str, content: str, keywords: List[str]) -> List[str]:
        """Extract subject areas based on content analysis."""
        subject_areas = []
        
        # Medical/health sciences detection
        medical_indicators = [
            "medicine", "medical", "clinical", "patient", "disease", "treatment",
            "therapy", "diagnosis", "mortality", "morbidity", "hospital", "healthcare"
        ]
        
        # Check content for subject indicators
        content_lower = (title + " " + content[:2000] + " " + " ".join(keywords)).lower()
        
        if any(term in content_lower for term in medical_indicators):
            subject_areas.append("Medicine")
        
        if any(term in content_lower for term in ["burn", "surgery", "surgical", "trauma"]):
            subject_areas.append("Surgery")
        
        if any(term in content_lower for term in ["sepsis", "infection", "bacterial", "antimicrobial"]):
            subject_areas.append("Infectious Diseases")
        
        if any(term in content_lower for term in ["emergency", "critical care", "intensive care"]):
            subject_areas.append("Emergency Medicine")
        
        return subject_areas
    
    def _extract_publication_details(self, content: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """Extract volume, issue, and page information."""
        # Look for citation patterns that include volume/issue/pages
        citation_patterns = [
            r'(\d+)\s*\(\s*(\d+)\s*\)\s*:\s*(\d+(?:-\d+)?)',  # 12(3):123-145
            r'Vol\.?\s*(\d+),?\s*No\.?\s*(\d+),?\s*pp?\.?\s*(\d+(?:-\d+)?)',
            r'Volume\s*(\d+),?\s*Issue\s*(\d+),?\s*Pages?\s*(\d+(?:-\d+)?)'
        ]
        
        for pattern in citation_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            if matches:
                volume, issue, pages = matches[0]
                logger.info(f"🔍 Found publication details: Vol.{volume}, Issue.{issue}, Pages.{pages}")
                return volume, issue, pages
        
        return None, None, None
    
    def _extract_publisher(self, content: str) -> Optional[str]:
        """Extract publisher information."""
        publisher_patterns = [
            r'Publisher:?\s*([^.\n\r]+)',
            r'Published by:?\s*([^.\n\r]+)',
            r'Licensee\s*([^,\n\r]+)',
            r'Copyright.*?(\w+\s+(?:Press|Publishers?|Publishing)[^.\n\r]*)'
        ]
        
        for pattern in publisher_patterns:
            matches = re.findall(pattern, content, re.MULTILINE | re.IGNORECASE)
            if matches:
                publisher = matches[0].strip()
                # Clean up publisher name
                publisher = re.sub(r'^\W+|\W+$', '', publisher)
                if len(publisher) > 3:
                    logger.info(f"🔍 Found publisher: {publisher}")
                    return publisher
        
        return None