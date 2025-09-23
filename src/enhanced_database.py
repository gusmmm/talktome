"""
Enhanced document database with academic metadata sup        # For now, disable processor integration to focus on core metadata functionality
        # TODO: Create proper interface compatibility
        self.processor = None
        self.crossref_email = crossref_emailmodule extends the existing FAISS-based database with comprehensive
academic metadata indexing, DOI support, and advanced search capabilities
while maintaining backward compatibility.
"""

import os
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Set, Union, Tuple
from datetime import datetime

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document as LCDocument

from config.settings import config
from src.document_loader import SemanticDocumentLoader
from src.metadata_schema import (
    EnhancedDocumentMetadata, 
    AcademicMetadata,
    MetadataIndex,
    DocumentType,
    MetadataQuality
)
from src.enhanced_processor import EnhancedDocumentProcessor


class EnhancedDocumentDatabase:
    """Enhanced database with academic metadata support and indexing."""
    
    def __init__(self, database_name: Optional[str] = None, crossref_email: Optional[str] = None):
        self.database_name = database_name or config.MAIN_DATABASE_NAME
        self.database_path = config.DATABASES_DIR / self.database_name
        self.metadata_file = self.database_path / "metadata.json"
        self.enhanced_metadata_file = self.database_path / "enhanced_metadata.json"
        
        # Initialize embeddings
        print("🔤 Initializing embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=config.EMBEDDING_MODEL
        )
        
        # Initialize enhanced processor for DOI extraction
        # We'll create it without database first, then set it later
        self.processor = None
        if crossref_email:
            from src.enhanced_processor import EnhancedDocumentProcessor
            # Create a basic DocumentDatabase wrapper for compatibility
            basic_db = BasicDatabaseWrapper(self)
            self.processor = EnhancedDocumentProcessor(
                database=basic_db,
                crossref_email=crossref_email,
                enable_doi_extraction=True
            )
        
        # Database components
        self.vectorstore = None
        self.document_registry: Dict[str, EnhancedDocumentMetadata] = {}
        self.metadata_index = MetadataIndex()
        
        if self.database_path.exists():
            self._load_database()
        else:
            self._create_database()
    
    def _create_database(self):
        """Create a new empty database."""
        print(f"💫 Creating enhanced database: {self.database_name}")
        self.database_path.mkdir(parents=True, exist_ok=True)
        
        # Create empty vectorstore - we'll initialize it when the first document is added
        self.vectorstore = None
        
        self._save_metadata()
        print(f"✅ Created empty enhanced database at {self.database_path}")
    
    def _load_database(self):
        """Load existing database and metadata."""
        print(f"📦 Loading enhanced database: {self.database_name}")
        
        try:
            self.vectorstore = FAISS.load_local(
                str(self.database_path), 
                self.embeddings, 
                allow_dangerous_deserialization=True
            )
            
            # Try to load enhanced metadata first
            if self.enhanced_metadata_file.exists():
                self._load_enhanced_metadata()
            elif self.metadata_file.exists():
                # Migrate from legacy metadata
                self._migrate_legacy_metadata()
            
            # Rebuild metadata index
            self._rebuild_index()
            
            print(f"✅ Loaded enhanced database with {len(self.document_registry)} documents")
            print(f"📊 Index stats: {self.metadata_index.get_stats()}")
            
        except Exception as e:
            print(f"❌ Error loading database: {e}")
            print("🔄 Creating new database...")
            self._create_database()
    
    def _load_enhanced_metadata(self):
        """Load enhanced metadata format."""
        with open(self.enhanced_metadata_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for doc_id, doc_data in data.items():
            self.document_registry[doc_id] = EnhancedDocumentMetadata.from_dict(doc_data)
    
    def _migrate_legacy_metadata(self):
        """Migrate from legacy metadata format."""
        print("🔄 Migrating from legacy metadata format...")
        
        with open(self.metadata_file, 'r', encoding='utf-8') as f:
            legacy_data = json.load(f)
        
        for doc_id, doc_data in legacy_data.items():
            # Convert to enhanced format
            enhanced_metadata = EnhancedDocumentMetadata.from_legacy_dict(doc_data)
            self.document_registry[doc_id] = enhanced_metadata
        
        # Save in new format
        self._save_metadata()
        print(f"✅ Migrated {len(self.document_registry)} documents to enhanced format")
    
    def _rebuild_index(self):
        """Rebuild metadata indices."""
        self.metadata_index = MetadataIndex()
        for metadata in self.document_registry.values():
            self.metadata_index.add_document(metadata)
    
    def _save_metadata(self):
        """Save enhanced metadata."""
        # Save enhanced format
        enhanced_data = {}
        for doc_id, metadata in self.document_registry.items():
            enhanced_data[doc_id] = metadata.to_dict()
        
        with open(self.enhanced_metadata_file, 'w', encoding='utf-8') as f:
            json.dump(enhanced_data, f, indent=2, default=str)
        
        # Also maintain legacy format for backward compatibility
        legacy_data = {}
        for doc_id, metadata in self.document_registry.items():
            legacy_data[doc_id] = {
                "document_id": metadata.document_id,
                "source_file": metadata.source_file,
                "title": metadata.title,
                "authors": metadata.authors,
                "file_size": metadata.file_size,
                "total_chunks": metadata.total_chunks,
                "added_date": metadata.added_date,
                "vector_ids": metadata.vector_ids,
                "process_time": metadata.process_time,
                "convert_time": metadata.convert_time,
            }
        
        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(legacy_data, f, indent=2, default=str)
    
    def _check_for_duplicates(self, new_doc_info: Dict[str, Any]) -> Optional[str]:
        """Check for duplicate documents by DOI first, then by content."""
        # First check by DOI (most reliable)
        new_doi = new_doc_info.get("doi")
        if new_doi:
            existing_doc_id = self.metadata_index.find_by_doi(new_doi)
            if existing_doc_id:
                return existing_doc_id
        
        # Then check by title, authors, and file size (legacy method)
        new_title = new_doc_info.get("title", "").strip().lower()
        new_authors = set(author.strip().lower() for author in new_doc_info.get("authors", []))
        new_size = new_doc_info.get("file_size", 0)
        
        for doc_id, metadata in self.document_registry.items():
            existing_title = metadata.title.strip().lower()
            existing_authors = set(author.strip().lower() for author in metadata.authors)
            existing_size = metadata.file_size
            
            # Check if titles match (allowing for minor differences)
            title_match = (
                new_title == existing_title or
                (len(new_title) > 10 and len(existing_title) > 10 and 
                 new_title[:50] == existing_title[:50])
            )
            
            # Check if authors match
            author_match = len(new_authors.intersection(existing_authors)) > 0
            
            # Check if file sizes match
            size_match = abs(new_size - existing_size) < 1000  # Within 1KB
            
            if title_match and author_match and size_match:
                return doc_id
        
        return None
    
    def _save_database(self):
        """Save the FAISS database and metadata."""
        if self.vectorstore:
            self.vectorstore.save_local(str(self.database_path))
        self._save_metadata()
    
    def add_document(self, pdf_path: str, force_reprocess: bool = False) -> bool:
        """Add a PDF document to the database with enhanced metadata extraction."""
        pdf_file = Path(pdf_path)
        
        if not pdf_file.exists():
            print(f"❌ File not found: {pdf_file}")
            return False
        
        # Create enhanced loader with DOI extraction
        if self.processor:
            # Use enhanced processor for full metadata extraction
            print(f"🔍 Processing document with DOI extraction: {pdf_file.name}")
            result = self.processor.process_document(str(pdf_file))
            
            if not result['success']:
                print(f"❌ Failed to process document: {result.get('error', 'Unknown error')}")
                return False
            
            # Extract relevant information
            doc_id = result['document_id']
            enhanced_metadata = result['enhanced_metadata']
            
        else:
            # Fallback to basic loader
            loader = SemanticDocumentLoader(str(pdf_file))
            doc_id = loader.document_id
            enhanced_metadata = None
        
        # Check if document already exists by ID
        if doc_id in self.document_registry and not force_reprocess:
            print(f"📋 Document already in database: {pdf_file.name}")
            print(f"🔖 Document ID: {doc_id}")
            return True
        
        # Check for duplicates by DOI or content
        duplicate_check_info = {
            "title": enhanced_metadata.get('title', '') if enhanced_metadata else pdf_file.stem,
            "authors": enhanced_metadata.get('authors', []) if enhanced_metadata else [],
            "file_size": pdf_file.stat().st_size,
            "doi": enhanced_metadata.get('doi') if enhanced_metadata else None
        }
        
        duplicate_id = self._check_for_duplicates(duplicate_check_info)
        if duplicate_id and not force_reprocess:
            existing_doc = self.document_registry[duplicate_id]
            print(f"📋 Duplicate content detected!")
            print(f"🔖 Existing document: {existing_doc.title}")
            print(f"📁 Existing file: {Path(existing_doc.source_file).name}")
            print(f"🆔 Existing ID: {duplicate_id}")
            print(f"🆔 New file would have ID: {doc_id}")
            if existing_doc.academic.doi:
                print(f"📄 DOI: {existing_doc.academic.doi}")
            print("✅ Skipping duplicate - use --force to override")
            return True
        
        if force_reprocess and doc_id in self.document_registry:
            print(f"🔄 Force reprocessing document: {pdf_file.name}")
            self.remove_document(doc_id)
        
        print(f"➕ Adding document to enhanced database: {pdf_file.name}")
        
        try:
            # Load document (reload if we used enhanced processor)
            if not self.processor:
                loader = SemanticDocumentLoader(str(pdf_file))
                documents = list(loader.load())
            else:
                # Use the documents from enhanced processing
                documents = result['langchain_documents']
            
            if not documents:
                print(f"❌ No content extracted from {pdf_file.name}")
                return False
            
            # Add to vectorstore (create if this is the first document)
            if not self.vectorstore:
                self.vectorstore = FAISS.from_documents(documents, self.embeddings)
                # Generate IDs for the documents
                doc_ids = [f"doc_{i}" for i in range(len(documents))]
            else:
                doc_ids = self.vectorstore.add_documents(documents)
            
            # Create enhanced metadata
            first_doc = documents[0]
            
            if enhanced_metadata:
                # Use enhanced metadata from processor
                metadata = EnhancedDocumentMetadata(
                    document_id=doc_id,
                    source_file=str(pdf_file),
                    title=enhanced_metadata['title'],
                    authors=enhanced_metadata['authors'],
                    file_size=enhanced_metadata['file_size'],
                    total_chunks=len(documents),
                    added_date=datetime.now().isoformat(),
                    vector_ids=doc_ids,
                    process_time=enhanced_metadata['process_time'],
                    convert_time=enhanced_metadata['convert_time'],
                )
                
                # Add academic metadata
                if enhanced_metadata.get('doi_metadata'):
                    doi_meta = enhanced_metadata['doi_metadata']
                    metadata.academic = AcademicMetadata(
                        doi=doi_meta.get('doi'),
                        journal=doi_meta.get('journal'),
                        publication_date=doi_meta.get('publication_date'),
                        publication_year=doi_meta.get('publication_year'),
                        volume=doi_meta.get('volume'),
                        issue=doi_meta.get('issue'),
                        pages=doi_meta.get('pages'),
                        publisher=doi_meta.get('publisher'),
                        keywords=doi_meta.get('keywords', []),
                        abstract=doi_meta.get('abstract'),
                        citation_count=doi_meta.get('citation_count'),
                        confidence_score=doi_meta.get('confidence_score', 0.0),
                        extraction_methods=doi_meta.get('extraction_methods', []),
                    )
                    metadata.academic.update_quality_assessment()
            else:
                # Create basic enhanced metadata
                metadata = EnhancedDocumentMetadata(
                    document_id=doc_id,
                    source_file=str(pdf_file),
                    title=first_doc.metadata.get("title", pdf_file.stem),
                    authors=first_doc.metadata.get("authors", ["Unknown"]),
                    file_size=first_doc.metadata.get("file_size", 0),
                    total_chunks=len(documents),
                    added_date=datetime.now().isoformat(),
                    vector_ids=doc_ids,
                    process_time=first_doc.metadata.get("process_time", 0),
                    convert_time=first_doc.metadata.get("convert_time", 0),
                )
            
            # Update derived fields
            metadata.update_searchable_text()
            metadata.update_indexed_fields()
            
            # Register document and update index
            self.document_registry[doc_id] = metadata
            self.metadata_index.add_document(metadata)
            
            # Save database
            self._save_database()
            
            print(f"✅ Successfully added {len(documents)} chunks to enhanced database")
            print(f"📖 Title: {metadata.title}")
            print(f"✍️  Authors: {', '.join(metadata.authors)}")
            if metadata.academic.doi:
                print(f"📄 DOI: {metadata.academic.doi}")
            if metadata.academic.journal:
                print(f"📰 Journal: {metadata.academic.journal}")
            print(f"🎯 Metadata Quality: {metadata.academic.metadata_quality.value}")
            print(f"📊 Confidence Score: {metadata.academic.confidence_score:.2f}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error adding document: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def remove_document(self, document_id: str) -> bool:
        """Remove a document from the database."""
        if document_id not in self.document_registry:
            print(f"❌ Document not found: {document_id}")
            return False
        
        try:
            metadata = self.document_registry[document_id]
            
            # Remove from vectorstore
            if self.vectorstore and metadata.vector_ids:
                self.vectorstore.delete(metadata.vector_ids)
            
            # Remove from index
            self.metadata_index.remove_document(metadata)
            
            # Remove from registry
            del self.document_registry[document_id]
            
            # Save database
            self._save_database()
            
            print(f"✅ Removed document: {metadata.title}")
            return True
            
        except Exception as e:
            print(f"❌ Error removing document: {e}")
            return False
    
    def search_by_metadata(
        self, 
        doi: Optional[str] = None,
        journal: Optional[str] = None,
        year: Optional[int] = None,
        year_range: Optional[Tuple[int, int]] = None,
        keywords: Optional[List[str]] = None,
        document_type: Optional[DocumentType] = None,
        min_quality: Optional[MetadataQuality] = None
    ) -> List[EnhancedDocumentMetadata]:
        """Search documents by metadata criteria."""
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
        
        # Keyword search (intersection of all keywords)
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
            result_ids = set(self.document_registry.keys())
        
        # Return metadata objects
        return [self.document_registry[doc_id] for doc_id in result_ids if doc_id in self.document_registry]
    
    def search_with_metadata_filter(
        self, 
        query: str, 
        k: Optional[int] = None,
        metadata_filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search with both semantic similarity and metadata filters."""
        k = k or config.DEFAULT_SEARCH_K
        
        # Apply metadata filters first
        if metadata_filters:
            filtered_docs = self.search_by_metadata(**metadata_filters)
            filtered_doc_ids = {doc.document_id for doc in filtered_docs}
        else:
            filtered_doc_ids = None
        
        # Perform semantic search
        if not self.vectorstore:
            return []
        
        # Get more results initially to allow for filtering
        search_k = k * 3 if filtered_doc_ids else k
        results = self.vectorstore.similarity_search(query, k=search_k)
        
        # Filter by metadata if needed
        if filtered_doc_ids:
            results = [r for r in results if r.metadata.get("document_id") in filtered_doc_ids]
        
        # Limit to requested number
        results = results[:k]
        
        # Enrich with metadata
        enriched_results = []
        for result in results:
            doc_id = result.metadata.get("document_id", "unknown")
            metadata = self.document_registry.get(doc_id)
            
            enriched_result = {
                "content": result.page_content,
                "metadata": result.metadata,
                "source_info": {
                    "title": metadata.title if metadata else "Unknown",
                    "authors": metadata.authors if metadata else ["Unknown"],
                    "file_name": Path(result.metadata.get("source_file", "")).name,
                    "section": result.metadata.get("section", ""),
                    "subsection": result.metadata.get("subsection", ""),
                    "headers": result.metadata.get("headers", []),
                    "chunk_index": result.metadata.get("chunk_index", 0),
                    "total_chunks": result.metadata.get("total_chunks", 0),
                },
                "academic_info": {
                    "doi": metadata.academic.doi if metadata else None,
                    "journal": metadata.academic.journal if metadata else None,
                    "publication_date": metadata.academic.publication_date.isoformat() if metadata and metadata.academic.publication_date else None,
                    "keywords": metadata.academic.keywords if metadata else [],
                    "citation_count": metadata.academic.citation_count if metadata else None,
                    "quality": metadata.academic.metadata_quality.value if metadata else None,
                } if metadata else {}
            }
            enriched_results.append(enriched_result)
        
        return enriched_results
    
    def get_enhanced_stats(self) -> Dict[str, Any]:
        """Get comprehensive database statistics."""
        basic_stats = self.get_stats()
        index_stats = self.metadata_index.get_stats()
        
        # Calculate quality distribution
        quality_counts = {}
        doi_coverage = 0
        journal_coverage = 0
        
        for metadata in self.document_registry.values():
            quality = metadata.academic.metadata_quality.value
            quality_counts[quality] = quality_counts.get(quality, 0) + 1
            
            if metadata.academic.doi:
                doi_coverage += 1
            if metadata.academic.journal:
                journal_coverage += 1
        
        total_docs = len(self.document_registry)
        
        enhanced_stats = {
            **basic_stats,
            **index_stats,
            "doi_coverage": doi_coverage / total_docs if total_docs > 0 else 0,
            "journal_coverage": journal_coverage / total_docs if total_docs > 0 else 0,
            "quality_distribution": quality_counts,
            "average_confidence": sum(m.academic.confidence_score for m in self.document_registry.values()) / total_docs if total_docs > 0 else 0,
        }
        
        return enhanced_stats
    
    # Legacy compatibility methods
    def list_documents(self) -> List[Dict[str, Any]]:
        """List all documents (legacy compatibility)."""
        return [metadata.to_dict() for metadata in self.document_registry.values()]
    
    def get_document_info(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific document (legacy compatibility)."""
        metadata = self.document_registry.get(document_id)
        return metadata.to_dict() if metadata else None
    
    def search(self, query: str, k: Optional[int] = None, filter_docs: Optional[List[str]] = None) -> List[LCDocument]:
        """Search the database with optional document filtering (legacy compatibility)."""
        k = k or config.DEFAULT_SEARCH_K
        
        if not self.vectorstore:
            return []
        
        results = self.vectorstore.similarity_search(query, k=k)
        
        # Apply document filtering if specified
        if filter_docs:
            results = [r for r in results if r.metadata.get("document_id") in filter_docs]
        
        return results
    
    def get_retriever(self, search_kwargs: Optional[Dict[str, Any]] = None):
        """Get a retriever for the database (legacy compatibility)."""
        if not self.vectorstore:
            return None
        
        search_kwargs = search_kwargs or {"k": config.DEFAULT_SEARCH_K}
        return self.vectorstore.as_retriever(
            search_type=config.SEARCH_TYPE,
            search_kwargs=search_kwargs
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get basic database statistics (legacy compatibility)."""
        total_docs = len(self.document_registry)
        total_chunks = sum(metadata.total_chunks for metadata in self.document_registry.values())
        
        # Get vector count from FAISS
        vector_count = self.vectorstore.index.ntotal if self.vectorstore else 0
        
        return {
            "total_documents": total_docs,
            "total_chunks": total_chunks,
            "vector_count": vector_count,
            "database_name": self.database_name,
            "embedding_model": config.EMBEDDING_MODEL,
            "database_path": str(self.database_path)
        }
    
    def search_with_sources(self, query: str, k: Optional[int] = None) -> List[Dict[str, Any]]:
        """Search and return results with rich source information (legacy compatibility)."""
        return self.search_with_metadata_filter(query, k)