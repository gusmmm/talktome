"""
Multi-document database manager for the TalkToMe system.
Handles multiple PDFs in a single searchable FAISS database.
"""

import os
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Set
from datetime import datetime

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document as LCDocument

from config.settings import config
from src.document_loader import SemanticDocumentLoader


class DocumentDatabase:
    """Manages a collection of documents in a FAISS database."""
    
    def __init__(self, database_name: str = None):
        self.database_name = database_name or config.MAIN_DATABASE_NAME
        self.database_path = config.DATABASES_DIR / self.database_name
        self.metadata_file = self.database_path / "metadata.json"
        
        # Initialize embeddings
        print("🔤 Initializing embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=config.EMBEDDING_MODEL
        )
        
        # Load or create database
        self.vectorstore = None
        self.document_registry: Dict[str, Dict[str, Any]] = {}
        
        if self.database_path.exists():
            self._load_database()
        else:
            self._create_database()
    
    def _create_database(self):
        """Create a new empty database."""
        print(f"💫 Creating new database: {self.database_name}")
        self.database_path.mkdir(parents=True, exist_ok=True)
        
        # Create empty vectorstore with a dummy document
        dummy_doc = LCDocument(page_content="dummy", metadata={"dummy": True})
        self.vectorstore = FAISS.from_documents([dummy_doc], self.embeddings)
        
        # Remove dummy document
        self.vectorstore.delete([list(self.vectorstore.docstore._dict.keys())[0]])
        
        self._save_metadata()
        print(f"✅ Created empty database at {self.database_path}")
    
    def _load_database(self):
        """Load existing database and metadata."""
        print(f"📦 Loading database: {self.database_name}")
        
        try:
            self.vectorstore = FAISS.load_local(
                str(self.database_path), 
                self.embeddings, 
                allow_dangerous_deserialization=True
            )
            
            # Load metadata
            if self.metadata_file.exists():
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    self.document_registry = json.load(f)
            
            print(f"✅ Loaded database with {len(self.document_registry)} documents")
            
        except Exception as e:
            print(f"❌ Error loading database: {e}")
            print("🔄 Creating new database...")
            self._create_database()
    
    def _save_metadata(self):
        """Save document registry metadata."""
        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.document_registry, f, indent=2, default=str)
    
    def _check_for_duplicates(self, new_doc_info: Dict[str, Any]) -> Optional[str]:
        """Check for duplicate documents by title, authors, and file size."""
        new_title = new_doc_info.get("title", "").strip().lower()
        new_authors = set(author.strip().lower() for author in new_doc_info.get("authors", []))
        new_size = new_doc_info.get("file_size", 0)
        
        for doc_id, existing_doc in self.document_registry.items():
            existing_title = existing_doc.get("title", "").strip().lower()
            existing_authors = set(author.strip().lower() for author in existing_doc.get("authors", []))
            existing_size = existing_doc.get("file_size", 0)
            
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
        """Save the FAISS database."""
        self.vectorstore.save_local(str(self.database_path))
        self._save_metadata()
    
    def add_document(self, pdf_path: str, force_reprocess: bool = False) -> bool:
        """Add a PDF document to the database."""
        pdf_file = Path(pdf_path)
        
        if not pdf_file.exists():
            print(f"❌ File not found: {pdf_file}")
            return False
        
        # Create loader to get document ID and preview info
        loader = SemanticDocumentLoader(str(pdf_file))
        doc_id = loader.document_id
        
        # Check if document already exists by ID
        if doc_id in self.document_registry and not force_reprocess:
            print(f"📋 Document already in database: {pdf_file.name}")
            print(f"🔖 Document ID: {doc_id}")
            return True
        
        # Load a preview to get title/author info for duplicate checking
        try:
            preview_docs = list(loader.load())[:1]  # Just get first chunk for metadata
            if preview_docs:
                preview_metadata = {
                    "title": preview_docs[0].metadata.get("title", ""),
                    "authors": preview_docs[0].metadata.get("authors", []),
                    "file_size": pdf_file.stat().st_size,
                }
                
                # Check for content-based duplicates
                duplicate_id = self._check_for_duplicates(preview_metadata)
                if duplicate_id and not force_reprocess:
                    existing_doc = self.document_registry[duplicate_id]
                    print(f"📋 Duplicate content detected!")
                    print(f"🔖 Existing document: {existing_doc['title']}")
                    print(f"📁 Existing file: {Path(existing_doc['source_file']).name}")
                    print(f"🆔 Existing ID: {duplicate_id}")
                    print(f"🆔 New file would have ID: {doc_id}")
                    print("✅ Skipping duplicate - use --force to override")
                    return True
        except:
            # If preview fails, continue with normal processing
            pass
        
        if force_reprocess and doc_id in self.document_registry:
            print(f"🔄 Force reprocessing document: {pdf_file.name}")
            self.remove_document(doc_id)
        
        print(f"➕ Adding document to database: {pdf_file.name}")
        
        try:
            # Load and process document (reload if we used preview)
            documents = list(loader.load())
            
            if not documents:
                print(f"❌ No content extracted from {pdf_file.name}")
                return False
            
            # Add to vectorstore
            doc_ids = self.vectorstore.add_documents(documents)
            
            # Register document
            first_doc = documents[0]
            self.document_registry[doc_id] = {
                "document_id": doc_id,
                "source_file": str(pdf_file),
                "title": first_doc.metadata.get("title", pdf_file.stem),
                "authors": first_doc.metadata.get("authors", ["Unknown"]),
                "file_size": first_doc.metadata.get("file_size", 0),
                "total_chunks": len(documents),
                "added_date": datetime.now().isoformat(),
                "vector_ids": doc_ids,
                "process_time": first_doc.metadata.get("process_time", 0),
                "convert_time": first_doc.metadata.get("convert_time", 0),
            }
            
            # Save database
            self._save_database()
            
            print(f"✅ Successfully added {len(documents)} chunks to database")
            print(f"📖 Title: {self.document_registry[doc_id]['title']}")
            print(f"✍️  Authors: {', '.join(self.document_registry[doc_id]['authors'])}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error adding document: {e}")
            return False
    
    def remove_document(self, document_id: str) -> bool:
        """Remove a document from the database."""
        if document_id not in self.document_registry:
            print(f"❌ Document not found: {document_id}")
            return False
        
        try:
            doc_info = self.document_registry[document_id]
            
            # Remove from vectorstore
            if "vector_ids" in doc_info:
                self.vectorstore.delete(doc_info["vector_ids"])
            
            # Remove from registry
            del self.document_registry[document_id]
            
            # Save database
            self._save_database()
            
            print(f"✅ Removed document: {doc_info['title']}")
            return True
            
        except Exception as e:
            print(f"❌ Error removing document: {e}")
            return False
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """List all documents in the database."""
        return list(self.document_registry.values())
    
    def get_document_info(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific document."""
        return self.document_registry.get(document_id)
    
    def search(self, query: str, k: int = None, filter_docs: List[str] = None) -> List[LCDocument]:
        """Search the database with optional document filtering."""
        k = k or config.DEFAULT_SEARCH_K
        
        if not self.vectorstore:
            return []
        
        # TODO: Implement document filtering if needed
        # For now, search all documents
        results = self.vectorstore.similarity_search(query, k=k)
        return results
    
    def get_retriever(self, search_kwargs: Dict[str, Any] = None):
        """Get a retriever for the database."""
        if not self.vectorstore:
            return None
        
        search_kwargs = search_kwargs or {"k": config.DEFAULT_SEARCH_K}
        return self.vectorstore.as_retriever(
            search_type=config.SEARCH_TYPE,
            search_kwargs=search_kwargs
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        total_docs = len(self.document_registry)
        total_chunks = sum(doc["total_chunks"] for doc in self.document_registry.values())
        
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
    
    def search_with_sources(self, query: str, k: int = None) -> List[Dict[str, Any]]:
        """Search and return results with rich source information."""
        results = self.search(query, k)
        
        enriched_results = []
        for result in results:
            # Get document info
            doc_id = result.metadata.get("document_id", "unknown")
            doc_info = self.get_document_info(doc_id)
            
            enriched_result = {
                "content": result.page_content,
                "metadata": result.metadata,
                "source_info": {
                    "title": doc_info.get("title", "Unknown") if doc_info else "Unknown",
                    "authors": doc_info.get("authors", ["Unknown"]) if doc_info else ["Unknown"],
                    "file_name": Path(result.metadata.get("source_file", "")).name,
                    "section": result.metadata.get("section", ""),
                    "subsection": result.metadata.get("subsection", ""),
                    "headers": result.metadata.get("headers", []),
                    "chunk_index": result.metadata.get("chunk_index", 0),
                    "total_chunks": result.metadata.get("total_chunks", 0),
                }
            }
            enriched_results.append(enriched_result)
        
        return enriched_results