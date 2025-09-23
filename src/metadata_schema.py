"""
Enhanced metadata schema for academic documents with FAISS integration.

This module defines the comprehensive metadata structure that extends the existing
FAISS + JSON metadata system with academic-specific fields including DOI,
publication information, and indexing capabilities.
"""

from typing import Optional, List, Dict, Any, Set
from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from enum import Enum
import json


class MetadataQuality(Enum):
    """Quality assessment for metadata completeness."""
    EXCELLENT = "excellent"  # 90-100% fields populated
    GOOD = "good"           # 70-89% fields populated  
    FAIR = "fair"           # 50-69% fields populated
    POOR = "poor"           # <50% fields populated


class DocumentType(Enum):
    """Types of academic documents."""
    RESEARCH_ARTICLE = "research_article"
    REVIEW_ARTICLE = "review_article"
    CONFERENCE_PAPER = "conference_paper"
    BOOK_CHAPTER = "book_chapter"
    THESIS = "thesis"
    PREPRINT = "preprint"
    TECHNICAL_REPORT = "technical_report"
    UNKNOWN = "unknown"


@dataclass
class AcademicMetadata:
    """Comprehensive academic metadata structure."""
    
    # Core identifiers
    doi: Optional[str] = None
    pmid: Optional[str] = None
    arxiv_id: Optional[str] = None
    isbn: Optional[str] = None
    
    # Publication information
    journal: Optional[str] = None
    publisher: Optional[str] = None
    publication_date: Optional[date] = None
    publication_year: Optional[int] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    
    # Content classification
    document_type: DocumentType = DocumentType.UNKNOWN
    subject_areas: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    abstract: Optional[str] = None
    
    # Citation information
    citation_count: Optional[int] = None
    references_count: Optional[int] = None
    cited_by_count: Optional[int] = None
    
    # Quality metrics
    confidence_score: float = 0.0  # 0.0 to 1.0
    metadata_quality: MetadataQuality = MetadataQuality.POOR
    extraction_methods: List[str] = field(default_factory=list)
    
    # Research-specific
    funding_agencies: List[str] = field(default_factory=list)
    affiliations: List[str] = field(default_factory=list)
    
    def calculate_completeness_score(self) -> float:
        """Calculate metadata completeness as percentage."""
        total_fields = 0
        populated_fields = 0
        
        # Core fields (weighted higher)
        core_fields = ['doi', 'journal', 'publication_date', 'document_type']
        for field_name in core_fields:
            total_fields += 2  # Weighted double
            value = getattr(self, field_name)
            if value and value != DocumentType.UNKNOWN:
                populated_fields += 2
        
        # Standard fields
        standard_fields = ['pmid', 'publisher', 'volume', 'issue', 'pages', 
                          'citation_count', 'abstract']
        for field_name in standard_fields:
            total_fields += 1
            if getattr(self, field_name):
                populated_fields += 1
        
        # List fields
        list_fields = ['subject_areas', 'keywords', 'affiliations']
        for field_name in list_fields:
            total_fields += 1
            if getattr(self, field_name):
                populated_fields += 1
        
        return populated_fields / total_fields if total_fields > 0 else 0.0
    
    def update_quality_assessment(self):
        """Update quality assessment based on completeness."""
        score = self.calculate_completeness_score()
        self.confidence_score = score
        
        if score >= 0.9:
            self.metadata_quality = MetadataQuality.EXCELLENT
        elif score >= 0.7:
            self.metadata_quality = MetadataQuality.GOOD
        elif score >= 0.5:
            self.metadata_quality = MetadataQuality.FAIR
        else:
            self.metadata_quality = MetadataQuality.POOR
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with proper serialization."""
        result = asdict(self)
        
        # Handle date serialization
        if self.publication_date:
            result['publication_date'] = self.publication_date.isoformat()
        
        # Handle enum serialization
        result['document_type'] = self.document_type.value
        result['metadata_quality'] = self.metadata_quality.value
        
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AcademicMetadata':
        """Create instance from dictionary with proper deserialization."""
        # Handle date deserialization
        if data.get('publication_date'):
            try:
                data['publication_date'] = datetime.fromisoformat(data['publication_date']).date()
            except (ValueError, TypeError):
                data['publication_date'] = None
        
        # Handle enum deserialization
        if data.get('document_type'):
            try:
                data['document_type'] = DocumentType(data['document_type'])
            except ValueError:
                data['document_type'] = DocumentType.UNKNOWN
        
        if data.get('metadata_quality'):
            try:
                data['metadata_quality'] = MetadataQuality(data['metadata_quality'])
            except ValueError:
                data['metadata_quality'] = MetadataQuality.POOR
        
        return cls(**data)


@dataclass
class EnhancedDocumentMetadata:
    """Extended document metadata that includes academic information."""
    
    # Original metadata (backward compatibility)
    document_id: str
    source_file: str
    title: str
    authors: List[str]
    file_size: int
    total_chunks: int
    added_date: str
    vector_ids: List[str]
    process_time: float
    convert_time: float
    
    # Enhanced academic metadata
    academic: AcademicMetadata = field(default_factory=AcademicMetadata)
    
    # Search and indexing
    searchable_text: str = ""  # Combined searchable content
    indexed_fields: Dict[str, Any] = field(default_factory=dict)
    last_updated: Optional[str] = None
    
    def update_searchable_text(self):
        """Update searchable text for full-text search."""
        parts = [
            self.title,
            " ".join(self.authors),
            self.academic.journal or "",
            " ".join(self.academic.keywords),
            " ".join(self.academic.subject_areas),
            self.academic.abstract or "",
        ]
        self.searchable_text = " ".join(filter(None, parts)).lower()
    
    def update_indexed_fields(self):
        """Update indexed fields for efficient searching."""
        self.indexed_fields = {
            "doi": self.academic.doi,
            "journal": self.academic.journal,
            "publication_year": self.academic.publication_year,
            "document_type": self.academic.document_type.value,
            "keywords": self.academic.keywords,
            "subject_areas": self.academic.subject_areas,
            "has_doi": bool(self.academic.doi),
            "metadata_quality": self.academic.metadata_quality.value,
            "confidence_score": self.academic.confidence_score,
        }
        self.last_updated = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON storage."""
        # Start with backward-compatible fields
        result = {
            "document_id": self.document_id,
            "source_file": self.source_file,
            "title": self.title,
            "authors": self.authors,
            "file_size": self.file_size,
            "total_chunks": self.total_chunks,
            "added_date": self.added_date,
            "vector_ids": self.vector_ids,
            "process_time": self.process_time,
            "convert_time": self.convert_time,
        }
        
        # Add enhanced fields
        result.update({
            "academic": self.academic.to_dict(),
            "searchable_text": self.searchable_text,
            "indexed_fields": self.indexed_fields,
            "last_updated": self.last_updated,
        })
        
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'EnhancedDocumentMetadata':
        """Create instance from dictionary (backward compatible)."""
        # Extract academic metadata if present
        academic_data = data.get('academic', {})
        academic = AcademicMetadata.from_dict(academic_data)
        
        # Create instance with required fields
        instance = cls(
            document_id=data['document_id'],
            source_file=data['source_file'],
            title=data['title'],
            authors=data['authors'],
            file_size=data['file_size'],
            total_chunks=data['total_chunks'],
            added_date=data['added_date'],
            vector_ids=data['vector_ids'],
            process_time=data['process_time'],
            convert_time=data['convert_time'],
            academic=academic,
            searchable_text=data.get('searchable_text', ''),
            indexed_fields=data.get('indexed_fields', {}),
            last_updated=data.get('last_updated'),
        )
        
        return instance
    
    @classmethod
    def from_legacy_dict(cls, data: Dict[str, Any]) -> 'EnhancedDocumentMetadata':
        """Convert from legacy metadata format."""
        instance = cls(
            document_id=data['document_id'],
            source_file=data['source_file'],
            title=data['title'],
            authors=data['authors'],
            file_size=data['file_size'],
            total_chunks=data['total_chunks'],
            added_date=data['added_date'],
            vector_ids=data['vector_ids'],
            process_time=data['process_time'],
            convert_time=data['convert_time'],
        )
        
        # Update derived fields
        instance.update_searchable_text()
        instance.update_indexed_fields()
        
        return instance


class MetadataIndex:
    """In-memory index for efficient metadata searching."""
    
    def __init__(self):
        self.doi_index: Dict[str, str] = {}  # doi -> document_id
        self.journal_index: Dict[str, Set[str]] = {}  # journal -> {document_ids}
        self.year_index: Dict[int, Set[str]] = {}  # year -> {document_ids}
        self.keyword_index: Dict[str, Set[str]] = {}  # keyword -> {document_ids}
        self.type_index: Dict[str, Set[str]] = {}  # document_type -> {document_ids}
        self.quality_index: Dict[str, Set[str]] = {}  # quality -> {document_ids}
        
    def add_document(self, metadata: EnhancedDocumentMetadata):
        """Add document to all relevant indices."""
        doc_id = metadata.document_id
        academic = metadata.academic
        
        # DOI index (must be unique)
        if academic.doi:
            if academic.doi in self.doi_index:
                existing_id = self.doi_index[academic.doi]
                if existing_id != doc_id:
                    raise ValueError(f"DOI {academic.doi} already exists for document {existing_id}")
            self.doi_index[academic.doi] = doc_id
        
        # Journal index
        if academic.journal:
            if academic.journal not in self.journal_index:
                self.journal_index[academic.journal] = set()
            self.journal_index[academic.journal].add(doc_id)
        
        # Year index
        if academic.publication_year:
            if academic.publication_year not in self.year_index:
                self.year_index[academic.publication_year] = set()
            self.year_index[academic.publication_year].add(doc_id)
        
        # Keyword index
        for keyword in academic.keywords:
            keyword_lower = keyword.lower()
            if keyword_lower not in self.keyword_index:
                self.keyword_index[keyword_lower] = set()
            self.keyword_index[keyword_lower].add(doc_id)
        
        # Type index
        doc_type = academic.document_type.value
        if doc_type not in self.type_index:
            self.type_index[doc_type] = set()
        self.type_index[doc_type].add(doc_id)
        
        # Quality index
        quality = academic.metadata_quality.value
        if quality not in self.quality_index:
            self.quality_index[quality] = set()
        self.quality_index[quality].add(doc_id)
    
    def remove_document(self, metadata: EnhancedDocumentMetadata):
        """Remove document from all indices."""
        doc_id = metadata.document_id
        academic = metadata.academic
        
        # Remove from DOI index
        if academic.doi and academic.doi in self.doi_index:
            del self.doi_index[academic.doi]
        
        # Remove from other indices
        for index_dict in [self.journal_index, self.year_index, 
                          self.keyword_index, self.type_index, self.quality_index]:
            for key, doc_set in index_dict.items():
                doc_set.discard(doc_id)
                # Clean up empty sets
                if not doc_set:
                    del index_dict[key]
    
    def find_by_doi(self, doi: str) -> Optional[str]:
        """Find document ID by DOI."""
        return self.doi_index.get(doi)
    
    def find_by_journal(self, journal: str) -> Set[str]:
        """Find document IDs by journal name."""
        return self.journal_index.get(journal, set())
    
    def find_by_year(self, year: int) -> Set[str]:
        """Find document IDs by publication year."""
        return self.year_index.get(year, set())
    
    def find_by_year_range(self, start_year: int, end_year: int) -> Set[str]:
        """Find document IDs by year range."""
        result = set()
        for year in range(start_year, end_year + 1):
            result.update(self.year_index.get(year, set()))
        return result
    
    def find_by_keyword(self, keyword: str) -> Set[str]:
        """Find document IDs by keyword (case-insensitive)."""
        return self.keyword_index.get(keyword.lower(), set())
    
    def find_by_type(self, doc_type: DocumentType) -> Set[str]:
        """Find document IDs by document type."""
        return self.type_index.get(doc_type.value, set())
    
    def find_by_quality(self, quality: MetadataQuality) -> Set[str]:
        """Find document IDs by metadata quality."""
        return self.quality_index.get(quality.value, set())
    
    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics."""
        return {
            "total_dois": len(self.doi_index),
            "unique_journals": len(self.journal_index),
            "year_range": (min(self.year_index.keys()) if self.year_index else None,
                          max(self.year_index.keys()) if self.year_index else None),
            "unique_keywords": len(self.keyword_index),
            "document_types": {dt: len(docs) for dt, docs in self.type_index.items()},
            "quality_distribution": {q: len(docs) for q, docs in self.quality_index.items()},
        }