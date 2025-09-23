"""
Enhanced database extension that adds academic metadata capabilities to the existing DocumentDatabase.

This module extends the existing FAISS-based DocumentDatabase with academic metadata
without breaking backward compatibility.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from datetime import datetime

from src.database import DocumentDatabase
from src.metadata_schema import (
    EnhancedDocumentMetadata,
    AcademicMetadata, 
    MetadataIndex,
    DocumentType,
    MetadataQuality
)
from src.doi_extractor import DOIExtractor
from src.crossref_client import CrossrefClient
from src.fallback_metadata_extractor import FallbackMetadataExtractor

logger = logging.getLogger(__name__)


class MetadataEnhancedDatabase(DocumentDatabase):
    """Extended DocumentDatabase with academic metadata support."""
    
    def __init__(
        self, 
        database_name: Optional[str] = None,
        crossref_email: Optional[str] = None,
        enable_doi_extraction: bool = True
    ):
        # Initialize parent class
        super().__init__(database_name or "main_collection")
        
        # Enhanced metadata components
        self.enhanced_metadata_file = self.database_path / "enhanced_metadata.json"
        self.enhanced_registry: Dict[str, EnhancedDocumentMetadata] = {}
        self.metadata_index = MetadataIndex()
        
        # DOI extraction components
        self.enable_doi_extraction = enable_doi_extraction
        if enable_doi_extraction and crossref_email:
            self.doi_extractor = DOIExtractor()
            self.crossref_client = CrossrefClient(email=crossref_email, enable_cache=True)
        else:
            self.doi_extractor = None
            self.crossref_client = None
        
        # Fallback metadata extractor (always available)
        self.fallback_extractor = FallbackMetadataExtractor()
        
        # Load enhanced metadata if it exists
        self._load_enhanced_metadata()
        
        print(f"✅ Initialized enhanced database with DOI extraction: {enable_doi_extraction}")
        
    def _load_enhanced_metadata(self):
        """Load enhanced metadata and build index."""
        if self.enhanced_metadata_file.exists():
            with open(self.enhanced_metadata_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            for doc_id, doc_data in data.items():
                enhanced_metadata = EnhancedDocumentMetadata.from_dict(doc_data)
                self.enhanced_registry[doc_id] = enhanced_metadata
                self.metadata_index.add_document(enhanced_metadata)
            
            print(f"📦 Loaded {len(self.enhanced_registry)} enhanced metadata entries")
        else:
            # Migrate existing metadata to enhanced format
            self._migrate_existing_metadata()
    
    def _migrate_existing_metadata(self):
        """Migrate existing document registry to enhanced format."""
        print("🔄 Migrating existing metadata to enhanced format...")
        
        for doc_id, doc_info in self.document_registry.items():
            # Create enhanced metadata from existing data
            enhanced_metadata = EnhancedDocumentMetadata(
                document_id=doc_id,
                source_file=doc_info["source_file"],
                title=doc_info["title"],
                authors=doc_info["authors"],
                file_size=doc_info["file_size"],
                total_chunks=doc_info["total_chunks"],
                added_date=doc_info["added_date"],
                vector_ids=doc_info["vector_ids"],
                process_time=doc_info["process_time"],
                convert_time=doc_info["convert_time"]
            )
            
            # Try to extract better metadata using fallback methods
            source_path = Path(doc_info["source_file"])
            markdown_path = Path("documents/markdown") / f"{doc_id}_{source_path.stem}.md"
            markdown_content = ""
            
            if markdown_path.exists():
                try:
                    with open(markdown_path, 'r', encoding='utf-8') as f:
                        markdown_content = f.read()
                    
                    # Use fallback extractor to get better metadata
                    academic_metadata, enhanced_title, enhanced_authors = self.fallback_extractor.extract_enhanced_metadata(
                        title=doc_info["title"],
                        authors=doc_info["authors"],
                        markdown_content=markdown_content,
                        pdf_path=doc_info["source_file"]
                    )
                    
                    # Update with enhanced metadata
                    enhanced_metadata.title = enhanced_title
                    enhanced_metadata.authors = enhanced_authors
                    enhanced_metadata.academic = academic_metadata
                    
                    logger.info(f"📈 Enhanced metadata for {doc_id}: {enhanced_title[:50]}...")
                    
                except Exception as e:
                    logger.warning(f"Could not enhance metadata for {doc_id}: {e}")
                    # Use basic academic metadata as fallback
                    enhanced_metadata.academic = AcademicMetadata()
            else:
                # No markdown file, use basic metadata
                enhanced_metadata.academic = AcademicMetadata()
            
            # Extract DOI if available and enabled
            if self.doi_extractor and self.crossref_client:
                doi_info = self._extract_document_doi(enhanced_metadata.source_file)
                if doi_info:
                    enhanced_metadata.academic = doi_info
            
            # Update derived fields
            enhanced_metadata.update_searchable_text()
            enhanced_metadata.update_indexed_fields()
            
            # Add to enhanced registry and index
            self.enhanced_registry[doc_id] = enhanced_metadata
            self.metadata_index.add_document(enhanced_metadata)
        
        # Save enhanced metadata
        self._save_enhanced_metadata()
        print(f"✅ Migrated {len(self.enhanced_registry)} documents to enhanced format")
    
    def _extract_document_doi(self, file_path: str) -> Optional[AcademicMetadata]:
        """Extract DOI and metadata from a document file."""
        if not self.doi_extractor or not self.crossref_client:
            return None
        
        try:
            # Extract DOI
            doi = self.doi_extractor.extract_doi_from_pdf(file_path)
            if not doi:
                return None
            
            # Get metadata from Crossref
            crossref_metadata = self.crossref_client.get_metadata_by_doi(doi)
            if not crossref_metadata:
                return None
            
            # Convert to AcademicMetadata
            pub_year = crossref_metadata.publication_date.year if crossref_metadata.publication_date else None
            pub_date = crossref_metadata.publication_date.date() if crossref_metadata.publication_date else None
            
            academic_metadata = AcademicMetadata(
                doi=crossref_metadata.doi,
                journal=crossref_metadata.journal,
                publication_date=pub_date,
                publication_year=pub_year,
                volume=crossref_metadata.volume,
                issue=crossref_metadata.issue,
                pages=crossref_metadata.pages,
                publisher=crossref_metadata.publisher,
                keywords=crossref_metadata.keywords or [],
                abstract=crossref_metadata.abstract,
                citation_count=crossref_metadata.citation_count,
                confidence_score=0.8,  # High confidence for API-retrieved data
                extraction_methods=["crossref_api"]
            )
            
            academic_metadata.update_quality_assessment()
            return academic_metadata
            
        except Exception as e:
            print(f"⚠️ Error extracting DOI from {file_path}: {e}")
            return None
    
    def _save_enhanced_metadata(self):
        """Save enhanced metadata to file."""
        enhanced_data = {}
        for doc_id, metadata in self.enhanced_registry.items():
            enhanced_data[doc_id] = metadata.to_dict()
        
        with open(self.enhanced_metadata_file, 'w', encoding='utf-8') as f:
            json.dump(enhanced_data, f, indent=2, default=str)
    
    def add_document(self, pdf_path: str, force_reprocess: bool = False) -> bool:
        """Enhanced add_document with DOI extraction."""
        # Use parent class to add the document
        success = super().add_document(pdf_path, force_reprocess)
        
        if not success:
            return False
        
        # Get the document ID from the parent registry
        pdf_file = Path(pdf_path)
        doc_id = None
        for doc_id_candidate, doc_info in self.document_registry.items():
            if Path(doc_info["source_file"]).name == pdf_file.name:
                doc_id = doc_id_candidate
                break
        
        if not doc_id:
            print("⚠️ Could not find document ID after adding to parent database")
            return True  # Document was added, just no enhanced metadata
        
        # Create enhanced metadata
        doc_info = self.document_registry[doc_id]
        enhanced_metadata = EnhancedDocumentMetadata(
            document_id=doc_id,
            source_file=doc_info["source_file"],
            title=doc_info["title"], 
            authors=doc_info["authors"],
            file_size=doc_info["file_size"],
            total_chunks=doc_info["total_chunks"],
            added_date=doc_info["added_date"],
            vector_ids=doc_info["vector_ids"],
            process_time=doc_info["process_time"],
            convert_time=doc_info["convert_time"]
        )
        
        # Extract DOI and academic metadata
        academic_metadata = None
        enhanced_title = doc_info["title"]
        enhanced_authors = doc_info["authors"]
        
        if self.doi_extractor and self.crossref_client:
            print(f"🔍 Extracting DOI and metadata from: {pdf_file.name}")
            academic_metadata = self._extract_document_doi(str(pdf_file))
            if academic_metadata:
                print(f"📄 Found DOI: {academic_metadata.doi}")
                if academic_metadata.journal:
                    print(f"📰 Journal: {academic_metadata.journal}")
            else:
                print("❌ No DOI found or metadata retrieved")
        
        # If DOI extraction failed or is disabled, use fallback metadata extraction
        if not academic_metadata:
            print(f"🔄 Using fallback metadata extraction...")
            
            # Load the markdown content for enhanced extraction
            markdown_path = Path("documents/markdown") / f"{doc_id}_{pdf_file.stem}.md"
            markdown_content = ""
            
            if markdown_path.exists():
                try:
                    with open(markdown_path, 'r', encoding='utf-8') as f:
                        markdown_content = f.read()
                except Exception as e:
                    logger.warning(f"Could not read markdown file: {e}")
            
            # Use fallback extractor
            academic_metadata, enhanced_title, enhanced_authors = self.fallback_extractor.extract_enhanced_metadata(
                title=doc_info["title"],
                authors=doc_info["authors"],
                markdown_content=markdown_content,
                pdf_path=str(pdf_file)
            )
        
        # Update enhanced metadata with better title and authors
        enhanced_metadata.title = enhanced_title
        enhanced_metadata.authors = enhanced_authors
        enhanced_metadata.academic = academic_metadata
        
        # Update derived fields
        enhanced_metadata.update_searchable_text()
        enhanced_metadata.update_indexed_fields()
        
        # Add to enhanced registry and index
        self.enhanced_registry[doc_id] = enhanced_metadata
        self.metadata_index.add_document(enhanced_metadata)
        
        # Save enhanced metadata
        self._save_enhanced_metadata()
        
        print(f"🎯 Metadata Quality: {enhanced_metadata.academic.metadata_quality.value}")
        print(f"📊 Confidence Score: {enhanced_metadata.academic.confidence_score:.2f}")
        
        return True
    
    def remove_document(self, document_id: str) -> bool:
        """Enhanced remove_document that also removes enhanced metadata."""
        # Remove enhanced metadata first
        if document_id in self.enhanced_registry:
            metadata = self.enhanced_registry[document_id]
            self.metadata_index.remove_document(metadata)
            del self.enhanced_registry[document_id]
            self._save_enhanced_metadata()
        
        # Use parent class to remove the document
        return super().remove_document(document_id)
    
    def search_by_metadata(
        self,
        doi: Optional[str] = None,
        journal: Optional[str] = None,
        year: Optional[int] = None,
        year_range: Optional[tuple] = None,
        keywords: Optional[List[str]] = None,
        document_type: Optional[DocumentType] = None,
        min_quality: Optional[MetadataQuality] = None
    ) -> List[EnhancedDocumentMetadata]:
        """Search documents by academic metadata."""
        result_ids = None
        
        # DOI search (exact match)
        if doi:
            found_id = self.metadata_index.find_by_doi(doi)
            if found_id:
                result_ids = {found_id}
            else:
                return []
        
        # Journal search
        if journal:
            journal_ids = self.metadata_index.find_by_journal(journal)
            result_ids = journal_ids if result_ids is None else result_ids.intersection(journal_ids)
        
        # Year search
        if year:
            year_ids = self.metadata_index.find_by_year(year)
            result_ids = year_ids if result_ids is None else result_ids.intersection(year_ids)
        elif year_range:
            start_year, end_year = year_range
            year_ids = self.metadata_index.find_by_year_range(start_year, end_year)
            result_ids = year_ids if result_ids is None else result_ids.intersection(year_ids)
        
        # Keyword search
        if keywords:
            for keyword in keywords:
                keyword_ids = self.metadata_index.find_by_keyword(keyword)
                result_ids = keyword_ids if result_ids is None else result_ids.intersection(keyword_ids)
        
        # Document type search
        if document_type:
            type_ids = self.metadata_index.find_by_type(document_type)
            result_ids = type_ids if result_ids is None else result_ids.intersection(type_ids)
        
        # Quality filter
        if min_quality:
            quality_ids = set()
            quality_levels = [MetadataQuality.EXCELLENT, MetadataQuality.GOOD, 
                             MetadataQuality.FAIR, MetadataQuality.POOR]
            min_index = quality_levels.index(min_quality)
            
            for quality in quality_levels[:min_index + 1]:
                quality_ids.update(self.metadata_index.find_by_quality(quality))
            
            result_ids = quality_ids if result_ids is None else result_ids.intersection(quality_ids)
        
        # If no criteria specified, return all documents
        if result_ids is None:
            result_ids = set(self.enhanced_registry.keys())
        
        # Return metadata objects
        return [self.enhanced_registry[doc_id] for doc_id in result_ids if doc_id in self.enhanced_registry]
    
    def search_with_metadata_filter(
        self,
        query: str,
        k: Optional[int] = None,
        metadata_filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search with both semantic similarity and metadata filters."""
        from config.settings import config
        k = k or config.DEFAULT_SEARCH_K
        
        # Apply metadata filters first
        if metadata_filters:
            filtered_docs = self.search_by_metadata(**metadata_filters)
            filtered_doc_ids = {doc.document_id for doc in filtered_docs}
        else:
            filtered_doc_ids = None
        
        # Use parent class search
        results = self.search(query, k * 3 if filtered_doc_ids else k)
        
        # Filter by metadata if needed
        if filtered_doc_ids:
            results = [r for r in results if r.metadata.get("document_id") in filtered_doc_ids]
        
        # Limit to requested number
        results = results[:k]
        
        # Enrich with enhanced metadata
        enriched_results = []
        for result in results:
            doc_id = result.metadata.get("document_id", "unknown")
            enhanced_metadata = self.enhanced_registry.get(doc_id)
            
            # Use parent class enrichment as base
            parent_result = super().search_with_sources(query, 1)[0] if super().search_with_sources(query, 1) else {}
            
            enriched_result = {
                "content": result.page_content,
                "metadata": result.metadata,
                "source_info": {
                    "title": enhanced_metadata.title if enhanced_metadata else "Unknown",
                    "authors": enhanced_metadata.authors if enhanced_metadata else ["Unknown"],
                    "file_name": Path(result.metadata.get("source_file", "")).name,
                    "section": result.metadata.get("section", ""),
                    "subsection": result.metadata.get("subsection", ""),
                    "headers": result.metadata.get("headers", []),
                    "chunk_index": result.metadata.get("chunk_index", 0),
                    "total_chunks": result.metadata.get("total_chunks", 0),
                },
                "academic_info": {
                    "doi": enhanced_metadata.academic.doi if enhanced_metadata else None,
                    "journal": enhanced_metadata.academic.journal if enhanced_metadata else None,
                    "publication_date": enhanced_metadata.academic.publication_date.isoformat() if enhanced_metadata and enhanced_metadata.academic.publication_date else None,
                    "publication_year": enhanced_metadata.academic.publication_year if enhanced_metadata else None,
                    "keywords": enhanced_metadata.academic.keywords if enhanced_metadata else [],
                    "citation_count": enhanced_metadata.academic.citation_count if enhanced_metadata else None,
                    "quality": enhanced_metadata.academic.metadata_quality.value if enhanced_metadata else None,
                    "confidence_score": enhanced_metadata.academic.confidence_score if enhanced_metadata else 0.0,
                } if enhanced_metadata else {}
            }
            enriched_results.append(enriched_result)
        
        return enriched_results
    
    def get_enhanced_stats(self) -> Dict[str, Any]:
        """Get comprehensive database statistics including metadata coverage."""
        # Get basic stats from parent
        basic_stats = self.get_stats()
        
        # Calculate enhanced stats
        total_docs = len(self.enhanced_registry)
        doi_coverage = sum(1 for m in self.enhanced_registry.values() if m.academic.doi)
        journal_coverage = sum(1 for m in self.enhanced_registry.values() if m.academic.journal)
        
        quality_counts = {}
        confidence_scores = []
        
        for metadata in self.enhanced_registry.values():
            quality = metadata.academic.metadata_quality.value
            quality_counts[quality] = quality_counts.get(quality, 0) + 1
            confidence_scores.append(metadata.academic.confidence_score)
        
        # Get index stats
        index_stats = self.metadata_index.get_stats()
        
        enhanced_stats = {
            **basic_stats,
            "enhanced_documents": total_docs,
            "doi_coverage": doi_coverage / total_docs if total_docs > 0 else 0,
            "journal_coverage": journal_coverage / total_docs if total_docs > 0 else 0,
            "quality_distribution": quality_counts,
            "average_confidence": sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0,
            **index_stats
        }
        
        return enhanced_stats
    
    def get_enhanced_document_info(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get enhanced information about a specific document."""
        enhanced_metadata = self.enhanced_registry.get(document_id)
        if enhanced_metadata:
            return enhanced_metadata.to_dict()
        
        # Fallback to parent class
        return self.get_document_info(document_id)
    
    def list_enhanced_documents(self) -> List[Dict[str, Any]]:
        """List all documents with enhanced metadata."""
        return [metadata.to_dict() for metadata in self.enhanced_registry.values()]