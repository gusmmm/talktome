"""
Bibliography and citation management system with LLM-RAG integration.
Provides BibTeX, RIS, EndNote export and structured metadata for seamless LLM access.
"""

import json
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from dataclasses import dataclass, field, asdict
from pathlib import Path
from enum import Enum

from .crossref_client import CrossrefMetadata
from .database import DocumentDatabase

# Configure logging
logger = logging.getLogger(__name__)


class CitationStyle(Enum):
    """Supported citation styles."""
    APA = "apa"
    MLA = "mla"
    CHICAGO = "chicago"
    IEEE = "ieee"
    HARVARD = "harvard"


class ExportFormat(Enum):
    """Supported export formats."""
    BIBTEX = "bibtex"
    RIS = "ris"
    ENDNOTE = "endnote"
    JSON = "json"


@dataclass
class BibliographyEntry:
    """
    Structured bibliography entry designed for LLM-RAG integration.
    Contains all necessary metadata for citation, source tracking, and content retrieval.
    """
    # Core identification
    document_id: str
    title: str
    authors: List[str]
    
    # Publication metadata
    doi: Optional[str] = None
    journal: Optional[str] = None
    publisher: Optional[str] = None
    publication_date: Optional[datetime] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    
    # Content and source tracking
    source_file_path: str = ""
    markdown_file_path: str = ""
    abstract: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    
    # Academic metadata
    citation_count: Optional[int] = None
    url: Optional[str] = None
    issn: List[str] = field(default_factory=list)
    language: Optional[str] = None
    
    # System metadata for LLM integration
    total_chunks: int = 0
    chunk_ids: List[str] = field(default_factory=list)
    faiss_indices: List[int] = field(default_factory=list)
    
    # Quality and validation
    metadata_confidence: float = 0.0
    crossref_verified: bool = False
    doi_validation_status: str = "unknown"
    citation_completeness_score: float = 0.0
    
    # Processing timestamps
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    
    def to_json(self) -> Dict[str, Any]:
        """Convert to JSON-serializable format for LLM consumption."""
        return {
            "document_id": self.document_id,
            "title": self.title,
            "authors": self.authors,
            "doi": self.doi,
            "journal": self.journal,
            "publisher": self.publisher,
            "publication_date": self.publication_date.isoformat() if self.publication_date else None,
            "volume": self.volume,
            "issue": self.issue,
            "pages": self.pages,
            "source_file_path": self.source_file_path,
            "markdown_file_path": self.markdown_file_path,
            "abstract": self.abstract,
            "keywords": self.keywords,
            "citation_count": self.citation_count,
            "url": self.url,
            "issn": self.issn,
            "language": self.language,
            "total_chunks": self.total_chunks,
            "chunk_ids": self.chunk_ids,
            "faiss_indices": self.faiss_indices,
            "metadata_confidence": self.metadata_confidence,
            "crossref_verified": self.crossref_verified,
            "doi_validation_status": self.doi_validation_status,
            "citation_completeness_score": self.citation_completeness_score,
            "created_at": self.created_at.isoformat(),
            "last_updated": self.last_updated.isoformat()
        }
    
    @classmethod
    def from_document_metadata(
        cls, 
        document_id: str, 
        metadata: Dict[str, Any], 
        faiss_indices: Optional[List[int]] = None
    ) -> 'BibliographyEntry':
        """Create bibliography entry from document metadata."""
        
        return cls(
            document_id=document_id,
            title=metadata.get('title', 'Unknown Title'),
            authors=metadata.get('authors', ['Unknown Author']),
            doi=metadata.get('doi'),
            journal=metadata.get('journal'),
            publisher=metadata.get('publisher'),
            publication_date=metadata.get('publication_date'),
            volume=metadata.get('volume'),
            issue=metadata.get('issue'),
            pages=metadata.get('pages'),
            source_file_path=metadata.get('source_file', ''),
            markdown_file_path=metadata.get('markdown_file_path', ''),
            abstract=metadata.get('abstract'),
            keywords=metadata.get('keywords', []),
            citation_count=metadata.get('citation_count'),
            url=metadata.get('url'),
            issn=metadata.get('issn', []),
            language=metadata.get('language'),
            total_chunks=metadata.get('total_chunks', 0),
            chunk_ids=metadata.get('chunk_ids', []),
            faiss_indices=faiss_indices or [],
            metadata_confidence=metadata.get('metadata_confidence', 0.0),
            crossref_verified=metadata.get('crossref_metadata_retrieved', False),
            doi_validation_status=metadata.get('doi_validation_status', 'unknown'),
            citation_completeness_score=cls._calculate_completeness_score(metadata),
        )
    
    @staticmethod
    def _calculate_completeness_score(metadata: Dict[str, Any]) -> float:
        """Calculate citation completeness score based on available fields."""
        required_fields = ['title', 'authors', 'journal', 'publication_date']
        optional_fields = ['doi', 'volume', 'issue', 'pages', 'publisher']
        
        required_score = sum(1 for field in required_fields if metadata.get(field))
        optional_score = sum(0.5 for field in optional_fields if metadata.get(field))
        
        max_score = len(required_fields) + len(optional_fields) * 0.5
        return (required_score + optional_score) / max_score


class BibliographyManager:
    """
    Comprehensive bibliography management system with LLM-RAG integration.
    """
    
    def __init__(self, database: DocumentDatabase):
        """Initialize with document database connection."""
        self.database = database
        self.entries: Dict[str, BibliographyEntry] = {}
        self.load_from_database()
    
    def load_from_database(self) -> None:
        """Load all bibliography entries from the document database."""
        logger.info("Loading bibliography entries from database...")
        
        try:
            # Get all document metadata from database
            all_documents = self.database.get_all_documents()
            
            for doc_id, doc_info in all_documents.items():
                # Extract chunk information
                chunks = doc_info.get('chunks', [])
                chunk_ids = [chunk.get('id', f"{doc_id}_chunk_{i}") for i, chunk in enumerate(chunks)]
                faiss_indices = list(range(len(chunks)))  # Assuming sequential indices
                
                # Create bibliography entry
                entry = BibliographyEntry.from_document_metadata(
                    document_id=doc_id,
                    metadata=doc_info.get('metadata', {}),
                    faiss_indices=faiss_indices
                )
                
                # Set chunk information
                entry.chunk_ids = chunk_ids
                entry.total_chunks = len(chunks)
                
                self.entries[doc_id] = entry
                
            logger.info(f"Loaded {len(self.entries)} bibliography entries")
            
        except Exception as e:
            logger.error(f"Failed to load bibliography from database: {e}")
    
    def get_entry(self, document_id: str) -> Optional[BibliographyEntry]:
        """Get bibliography entry by document ID."""
        return self.entries.get(document_id)
    
    def get_all_entries(self) -> List[BibliographyEntry]:
        """Get all bibliography entries."""
        return list(self.entries.values())
    
    def get_entries_by_journal(self, journal: str) -> List[BibliographyEntry]:
        """Get entries filtered by journal."""
        return [entry for entry in self.entries.values() 
                if entry.journal and journal.lower() in entry.journal.lower()]
    
    def get_entries_by_author(self, author: str) -> List[BibliographyEntry]:
        """Get entries filtered by author."""
        return [entry for entry in self.entries.values() 
                if any(author.lower() in auth.lower() for auth in entry.authors)]
    
    def get_entries_by_year(self, year: int) -> List[BibliographyEntry]:
        """Get entries filtered by publication year."""
        return [entry for entry in self.entries.values() 
                if entry.publication_date and entry.publication_date.year == year]
    
    # Export functionality
    def export_bibtex(self, document_ids: Optional[List[str]] = None) -> str:
        """Export to BibTeX format."""
        entries_to_export = self._get_entries_for_export(document_ids)
        
        bibtex_entries = []
        for entry in entries_to_export:
            bibtex_entry = self._format_bibtex_entry(entry)
            bibtex_entries.append(bibtex_entry)
        
        return "\n\n".join(bibtex_entries)
    
    def export_ris(self, document_ids: Optional[List[str]] = None) -> str:
        """Export to RIS format."""
        entries_to_export = self._get_entries_for_export(document_ids)
        
        ris_entries = []
        for entry in entries_to_export:
            ris_entry = self._format_ris_entry(entry)
            ris_entries.append(ris_entry)
        
        return "\n\n".join(ris_entries)
    
    def export_endnote(self, document_ids: Optional[List[str]] = None) -> str:
        """Export to EndNote XML format."""
        entries_to_export = self._get_entries_for_export(document_ids)
        
        xml_entries = []
        for entry in entries_to_export:
            xml_entry = self._format_endnote_entry(entry)
            xml_entries.append(xml_entry)
        
        header = '<?xml version="1.0" encoding="UTF-8"?>\n<xml><records>'
        footer = '</records></xml>'
        
        return header + "\n".join(xml_entries) + footer
    
    def export_json(self, document_ids: Optional[List[str]] = None) -> str:
        """Export to structured JSON format for LLM consumption."""
        entries_to_export = self._get_entries_for_export(document_ids)
        
        json_data = {
            "bibliography": [entry.to_json() for entry in entries_to_export],
            "metadata": {
                "export_date": datetime.now().isoformat(),
                "total_entries": len(entries_to_export),
                "format_version": "1.0",
                "system": "TalkToMe Bibliography Manager"
            }
        }
        
        return json.dumps(json_data, indent=2, ensure_ascii=False)
    
    def _get_entries_for_export(self, document_ids: Optional[List[str]] = None) -> List[BibliographyEntry]:
        """Get entries to export based on document IDs filter."""
        if document_ids is None:
            return list(self.entries.values())
        
        return [self.entries[doc_id] for doc_id in document_ids if doc_id in self.entries]
    
    def _format_bibtex_entry(self, entry: BibliographyEntry) -> str:
        """Format single entry as BibTeX."""
        # Generate BibTeX key
        first_author = entry.authors[0].split()[-1] if entry.authors else "Unknown"
        year = entry.publication_date.year if entry.publication_date else "unknown"
        key = f"{first_author}{year}"
        
        # Determine entry type
        entry_type = "article" if entry.journal else "misc"
        
        fields = [f"@{entry_type}{{{key},"]
        
        # Required and optional fields
        if entry.title:
            fields.append(f'  title = {{{entry.title}}},')
        if entry.authors:
            authors = " and ".join(entry.authors)
            fields.append(f'  author = {{{authors}}},')
        if entry.journal:
            fields.append(f'  journal = {{{entry.journal}}},')
        if entry.publication_date:
            fields.append(f'  year = {{{entry.publication_date.year}}},')
        if entry.volume:
            fields.append(f'  volume = {{{entry.volume}}},')
        if entry.issue:
            fields.append(f'  number = {{{entry.issue}}},')
        if entry.pages:
            fields.append(f'  pages = {{{entry.pages}}},')
        if entry.publisher:
            fields.append(f'  publisher = {{{entry.publisher}}},')
        if entry.doi:
            fields.append(f'  doi = {{{entry.doi}}},')
        if entry.url:
            fields.append(f'  url = {{{entry.url}}},')
        
        # Remove trailing comma from last field
        if fields[-1].endswith(','):
            fields[-1] = fields[-1][:-1]
        
        fields.append("}")
        
        return "\n".join(fields)
    
    def _format_ris_entry(self, entry: BibliographyEntry) -> str:
        """Format single entry as RIS."""
        lines = []
        
        # Type of reference
        lines.append("TY  - JOUR" if entry.journal else "TY  - GEN")
        
        # Fields
        if entry.title:
            lines.append(f"TI  - {entry.title}")
        
        for author in entry.authors:
            lines.append(f"AU  - {author}")
        
        if entry.journal:
            lines.append(f"JO  - {entry.journal}")
        
        if entry.publication_date:
            lines.append(f"PY  - {entry.publication_date.year}")
        
        if entry.volume:
            lines.append(f"VL  - {entry.volume}")
        
        if entry.issue:
            lines.append(f"IS  - {entry.issue}")
        
        if entry.pages:
            lines.append(f"SP  - {entry.pages}")
        
        if entry.publisher:
            lines.append(f"PB  - {entry.publisher}")
        
        if entry.doi:
            lines.append(f"DO  - {entry.doi}")
        
        if entry.url:
            lines.append(f"UR  - {entry.url}")
        
        if entry.abstract:
            lines.append(f"AB  - {entry.abstract}")
        
        for keyword in entry.keywords:
            lines.append(f"KW  - {keyword}")
        
        lines.append("ER  - ")
        
        return "\n".join(lines)
    
    def _format_endnote_entry(self, entry: BibliographyEntry) -> str:
        """Format single entry as EndNote XML."""
        ref_type = "17" if entry.journal else "13"  # Journal Article or Generic
        
        xml = f'<record><database name="TalkToMe.enl" path="TalkToMe.enl">TalkToMe.enl</database><source-app name="TalkToMe" version="1.0">TalkToMe</source-app><rec-number>{hash(entry.document_id) % 10000}</rec-number><foreign-keys><key app="TalkToMe" db-id="TalkToMe.enl" timestamp="0">{entry.document_id}</key></foreign-keys><ref-type name="Journal Article">{ref_type}</ref-type><contributors><authors>'
        
        for author in entry.authors:
            xml += f'<author><style face="normal" font="default" size="100%">{author}</style></author>'
        
        xml += '</authors></contributors><titles>'
        
        if entry.title:
            xml += f'<title><style face="normal" font="default" size="100%">{entry.title}</style></title>'
        
        if entry.journal:
            xml += f'<secondary-title><style face="normal" font="default" size="100%">{entry.journal}</style></secondary-title>'
        
        xml += '</titles><periodical>'
        
        if entry.volume:
            xml += f'<volume><style face="normal" font="default" size="100%">{entry.volume}</style></volume>'
        
        if entry.issue:
            xml += f'<number><style face="normal" font="default" size="100%">{entry.issue}</style></number>'
        
        xml += '</periodical><pages>'
        
        if entry.pages:
            xml += f'<style face="normal" font="default" size="100%">{entry.pages}</style>'
        
        xml += '</pages><dates>'
        
        if entry.publication_date:
            xml += f'<year><style face="normal" font="default" size="100%">{entry.publication_date.year}</style></year>'
        
        xml += '</dates><publisher>'
        
        if entry.publisher:
            xml += f'<style face="normal" font="default" size="100%">{entry.publisher}</style>'
        
        xml += '</publisher><urls>'
        
        if entry.url:
            xml += f'<related-urls><url><style face="normal" font="default" size="100%">{entry.url}</style></url></related-urls>'
        
        xml += '</urls><electronic-resource-num>'
        
        if entry.doi:
            xml += f'<style face="normal" font="default" size="100%">{entry.doi}</style>'
        
        xml += '</electronic-resource-num></record>'
        
        return xml
    
    # Citation formatting
    def format_citation(self, document_id: str, style: CitationStyle = CitationStyle.APA) -> str:
        """Format a single citation in specified style."""
        entry = self.get_entry(document_id)
        if not entry:
            return f"[Citation not found: {document_id}]"
        
        if style == CitationStyle.APA:
            return self._format_apa_citation(entry)
        elif style == CitationStyle.MLA:
            return self._format_mla_citation(entry)
        elif style == CitationStyle.CHICAGO:
            return self._format_chicago_citation(entry)
        else:
            return self._format_apa_citation(entry)  # Default to APA
    
    def _format_apa_citation(self, entry: BibliographyEntry) -> str:
        """Format citation in APA style."""
        parts = []
        
        # Authors
        if entry.authors:
            if len(entry.authors) == 1:
                parts.append(f"{entry.authors[0]}")
            elif len(entry.authors) <= 6:
                authors = ", ".join(entry.authors[:-1]) + f", & {entry.authors[-1]}"
                parts.append(authors)
            else:
                parts.append(f"{', '.join(entry.authors[:6])}, ... {entry.authors[-1]}")
        
        # Year
        year = f"({entry.publication_date.year})" if entry.publication_date else "(n.d.)"
        parts.append(year)
        
        # Title
        if entry.title:
            parts.append(f"{entry.title}.")
        
        # Journal info
        if entry.journal:
            journal_part = f"*{entry.journal}*"
            if entry.volume:
                journal_part += f", *{entry.volume}*"
                if entry.issue:
                    journal_part += f"({entry.issue})"
            if entry.pages:
                journal_part += f", {entry.pages}"
            parts.append(journal_part + ".")
        
        # DOI or URL
        if entry.doi:
            parts.append(f"https://doi.org/{entry.doi}")
        elif entry.url:
            parts.append(entry.url)
        
        return " ".join(parts)
    
    def _format_mla_citation(self, entry: BibliographyEntry) -> str:
        """Format citation in MLA style."""
        parts = []
        
        # Authors
        if entry.authors:
            if len(entry.authors) == 1:
                # Last, First
                name_parts = entry.authors[0].split()
                if len(name_parts) >= 2:
                    parts.append(f"{name_parts[-1]}, {' '.join(name_parts[:-1])}")
                else:
                    parts.append(entry.authors[0])
            else:
                # First author Last, First, then others as First Last
                first_author = entry.authors[0].split()
                if len(first_author) >= 2:
                    author_str = f"{first_author[-1]}, {' '.join(first_author[:-1])}"
                else:
                    author_str = entry.authors[0]
                
                if len(entry.authors) == 2:
                    author_str += f", and {entry.authors[1]}"
                elif len(entry.authors) > 2:
                    author_str += ", et al"
                
                parts.append(author_str)
        
        # Title
        if entry.title:
            parts.append(f'"{entry.title}."')
        
        # Journal info
        if entry.journal:
            journal_part = f"*{entry.journal}*"
            if entry.volume:
                journal_part += f", vol. {entry.volume}"
            if entry.issue:
                journal_part += f", no. {entry.issue}"
            if entry.publication_date:
                journal_part += f", {entry.publication_date.year}"
            if entry.pages:
                journal_part += f", pp. {entry.pages}"
            parts.append(journal_part + ".")
        
        # DOI or URL
        if entry.doi:
            parts.append(f"doi:{entry.doi}.")
        elif entry.url:
            parts.append(f"{entry.url}.")
        
        return " ".join(parts)
    
    def _format_chicago_citation(self, entry: BibliographyEntry) -> str:
        """Format citation in Chicago style."""
        parts = []
        
        # Authors
        if entry.authors:
            if len(entry.authors) == 1:
                # Last, First
                name_parts = entry.authors[0].split()
                if len(name_parts) >= 2:
                    parts.append(f"{name_parts[-1]}, {' '.join(name_parts[:-1])}")
                else:
                    parts.append(entry.authors[0])
            else:
                # Similar to MLA but with different formatting
                first_author = entry.authors[0].split()
                if len(first_author) >= 2:
                    author_str = f"{first_author[-1]}, {' '.join(first_author[:-1])}"
                else:
                    author_str = entry.authors[0]
                
                if len(entry.authors) <= 3:
                    remaining = [entry.authors[i] for i in range(1, len(entry.authors))]
                    author_str += ", " + ", and ".join(remaining)
                else:
                    author_str += " et al"
                
                parts.append(author_str)
        
        # Title
        if entry.title:
            parts.append(f'"{entry.title}."')
        
        # Journal info
        if entry.journal:
            journal_part = f"*{entry.journal}*"
            if entry.volume:
                journal_part += f" {entry.volume}"
                if entry.issue:
                    journal_part += f", no. {entry.issue}"
            
            if entry.publication_date:
                journal_part += f" ({entry.publication_date.year})"
            
            if entry.pages:
                journal_part += f": {entry.pages}"
            
            parts.append(journal_part + ".")
        
        # DOI or URL
        if entry.doi:
            parts.append(f"https://doi.org/{entry.doi}.")
        elif entry.url:
            parts.append(f"Accessed {datetime.now().strftime('%B %d, %Y')}. {entry.url}.")
        
        return " ".join(parts)
    
    # Validation and quality assessment
    def validate_entry(self, document_id: str) -> Dict[str, Any]:
        """Validate bibliography entry and return quality metrics."""
        entry = self.get_entry(document_id)
        if not entry:
            return {"error": f"Entry not found: {document_id}"}
        
        validation_result = {
            "document_id": document_id,
            "doi_valid": self._validate_doi(entry.doi) if entry.doi else False,
            "citation_completeness": entry.citation_completeness_score,
            "required_fields_missing": self._get_missing_required_fields(entry),
            "crossref_verified": entry.crossref_verified,
            "metadata_confidence": entry.metadata_confidence,
            "overall_quality": self._calculate_overall_quality(entry)
        }
        
        return validation_result
    
    def _validate_doi(self, doi: str) -> bool:
        """Validate DOI format."""
        if not doi:
            return False
        
        import re
        pattern = re.compile(r'^10\.\d{4,}(?:\.\d+)?\/[^\s\]\)]+$')
        return bool(pattern.match(doi))
    
    def _get_missing_required_fields(self, entry: BibliographyEntry) -> List[str]:
        """Get list of missing required fields."""
        required = ['title', 'authors', 'journal', 'publication_date']
        missing = []
        
        if not entry.title or entry.title == "Unknown Title":
            missing.append('title')
        if not entry.authors or entry.authors == ['Unknown Author']:
            missing.append('authors')
        if not entry.journal:
            missing.append('journal')
        if not entry.publication_date:
            missing.append('publication_date')
        
        return missing
    
    def _calculate_overall_quality(self, entry: BibliographyEntry) -> float:
        """Calculate overall quality score for the entry."""
        scores = [
            entry.citation_completeness_score * 0.4,  # 40% weight
            entry.metadata_confidence * 0.3,          # 30% weight
            (1.0 if entry.crossref_verified else 0.0) * 0.2,  # 20% weight
            (1.0 if self._validate_doi(entry.doi) else 0.0) * 0.1  # 10% weight
        ]
        
        return sum(scores)
    
    def detect_duplicates(self) -> List[List[str]]:
        """Detect potential duplicate entries."""
        duplicates = []
        processed = set()
        
        entries_list = list(self.entries.items())
        
        for i, (id1, entry1) in enumerate(entries_list):
            if id1 in processed:
                continue
            
            similar_entries = [id1]
            
            for j, (id2, entry2) in enumerate(entries_list[i+1:], i+1):
                if id2 in processed:
                    continue
                
                similarity = self._calculate_similarity(entry1, entry2)
                if similarity > 0.8:  # 80% similarity threshold
                    similar_entries.append(id2)
                    processed.add(id2)
            
            if len(similar_entries) > 1:
                duplicates.append(similar_entries)
            
            processed.add(id1)
        
        return duplicates
    
    def _calculate_similarity(self, entry1: BibliographyEntry, entry2: BibliographyEntry) -> float:
        """Calculate similarity between two entries."""
        scores = []
        
        # Title similarity (most important)
        if entry1.title and entry2.title:
            title_sim = self._string_similarity(entry1.title.lower(), entry2.title.lower())
            scores.append(title_sim * 0.5)  # 50% weight
        
        # Author similarity
        if entry1.authors and entry2.authors:
            author_sim = self._author_similarity(entry1.authors, entry2.authors)
            scores.append(author_sim * 0.3)  # 30% weight
        
        # DOI exact match
        if entry1.doi and entry2.doi:
            doi_sim = 1.0 if entry1.doi == entry2.doi else 0.0
            scores.append(doi_sim * 0.2)  # 20% weight
        
        return sum(scores) / len(scores) if scores else 0.0
    
    def _string_similarity(self, s1: str, s2: str) -> float:
        """Calculate string similarity using simple approach."""
        if not s1 or not s2:
            return 0.0
        
        # Simple Jaccard similarity on words
        words1 = set(s1.split())
        words2 = set(s2.split())
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def _author_similarity(self, authors1: List[str], authors2: List[str]) -> float:
        """Calculate author list similarity."""
        if not authors1 or not authors2:
            return 0.0
        
        # Extract last names for comparison
        last_names1 = {author.split()[-1].lower() for author in authors1}
        last_names2 = {author.split()[-1].lower() for author in authors2}
        
        intersection = len(last_names1.intersection(last_names2))
        union = len(last_names1.union(last_names2))
        
        return intersection / union if union > 0 else 0.0
    
    # LLM Integration Methods
    def get_llm_context(self, document_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Generate structured context for LLM consumption.
        Includes bibliography, source mapping, and retrieval instructions.
        """
        entries = self._get_entries_for_export(document_ids)
        
        context = {
            "bibliography_entries": [entry.to_json() for entry in entries],
            "source_mapping": {
                entry.document_id: {
                    "faiss_indices": entry.faiss_indices,
                    "chunk_ids": entry.chunk_ids,
                    "markdown_path": entry.markdown_file_path,
                    "source_path": entry.source_file_path
                } for entry in entries
            },
            "retrieval_instructions": {
                "faiss_query": "Use faiss_indices to query the vector database",
                "source_verification": "Use markdown_path for original text verification", 
                "citation_format": "Use format_citation() for proper academic citations",
                "quality_check": "Check metadata_confidence and crossref_verified for reliability"
            },
            "metadata": {
                "total_documents": len(entries),
                "high_quality_docs": len([e for e in entries if e.metadata_confidence > 0.8]),
                "crossref_verified_docs": len([e for e in entries if e.crossref_verified]),
                "avg_citation_completeness": sum(e.citation_completeness_score for e in entries) / len(entries) if entries else 0
            }
        }
        
        return context
    
    def get_source_context(self, document_id: str, include_content: bool = False) -> Dict[str, Any]:
        """
        Get detailed source context for a specific document.
        Optionally includes actual content for verification.
        """
        entry = self.get_entry(document_id)
        if not entry:
            return {"error": f"Document not found: {document_id}"}
        
        context = {
            "document_id": document_id,
            "bibliography": entry.to_json(),
            "source_files": {
                "pdf_path": entry.source_file_path,
                "markdown_path": entry.markdown_file_path
            },
            "chunk_mapping": {
                "total_chunks": entry.total_chunks,
                "chunk_ids": entry.chunk_ids,
                "faiss_indices": entry.faiss_indices
            },
            "citation_options": {
                "apa": self.format_citation(document_id, CitationStyle.APA),
                "mla": self.format_citation(document_id, CitationStyle.MLA),
                "chicago": self.format_citation(document_id, CitationStyle.CHICAGO)
            }
        }
        
        if include_content and entry.markdown_file_path:
            try:
                markdown_path = Path(entry.markdown_file_path)
                if markdown_path.exists():
                    with open(markdown_path, 'r', encoding='utf-8') as f:
                        context["markdown_content"] = f.read()
                else:
                    context["content_warning"] = f"Markdown file not found: {entry.markdown_file_path}"
            except Exception as e:
                context["content_error"] = f"Failed to read content: {e}"
        
        return context


# Example usage
if __name__ == "__main__":
    # This would normally be used with a real database
    print("Bibliography Manager - Test Mode")
    print("Features implemented:")
    print("✅ BibTeX export")
    print("✅ RIS export")
    print("✅ EndNote XML export") 
    print("✅ JSON export for LLM integration")
    print("✅ APA, MLA, Chicago citation formatting")
    print("✅ Reference validation and quality scoring")
    print("✅ Duplicate detection")
    print("✅ LLM-RAG integration with source mapping")
    print("🔄 Ready for database integration")