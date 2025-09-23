"""
Enhanced document loader with semantic chunking, rich metadata, and DOI extraction.
"""

from typing import Iterator, List, Dict, Any, Optional
import time
import hashlib
from pathlib import Path
from dataclasses import dataclass
import logging

from langchain_core.documents import Document as LCDocument
from langchain_core.document_loaders import BaseLoader
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.pipeline_options import PdfPipelineOptions

from config.settings import config
from .doi_extractor import DOIExtractor, EnhancedDocumentMetadata
from .crossref_client import CrossrefClient

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class DocumentMetadata:
    """Rich metadata for documents (backward compatibility)."""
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


class SemanticDocumentLoader(BaseLoader):
    """Enhanced loader with semantic chunking by markdown headers and DOI extraction."""
    
    def __init__(
        self, 
        file_path: str, 
        save_markdown: bool = True,
        extract_metadata: bool = True,
        extract_doi: bool = True,
        crossref_email: Optional[str] = None
    ) -> None:
        self.file_path = Path(file_path)
        self.save_markdown = save_markdown
        self.extract_metadata = extract_metadata
        self.extract_doi = extract_doi
        
        # Create document ID from file hash
        self.document_id = self._create_document_id()
        
        # Setup DOI extraction
        if extract_doi:
            self.doi_extractor = DOIExtractor()
            self.crossref_client = CrossrefClient(email=crossref_email)
            logger.info("DOI extraction enabled")
        else:
            self.doi_extractor = None
            self.crossref_client = None
        
        # Setup Docling converter
        self.converter = self._setup_converter()
        
        # Setup semantic chunking
        self.header_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=[
                ("#", "Title"),
                ("##", "Section"), 
                ("###", "Subsection"),
                ("####", "Subsubsection"),
            ],
            strip_headers=False
        )
        
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.MAX_CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""]
        )
    
    def _create_document_id(self) -> str:
        """Create unique document ID from file content hash (not path-dependent)."""
        import hashlib
        
        # Create hash based on file content, not path/metadata
        # This ensures same file content = same ID regardless of file location
        try:
            with open(self.file_path, 'rb') as f:
                # Read file in chunks to handle large files efficiently
                file_hash = hashlib.md5()
                for chunk in iter(lambda: f.read(8192), b""):
                    file_hash.update(chunk)
                content_hash = file_hash.hexdigest()[:12]
            
            return f"doc_{content_hash}"
        except Exception as e:
            # Fallback to old method if file reading fails
            file_stat = self.file_path.stat()
            content_hash = hashlib.md5(
                f"{self.file_path.name}_{file_stat.st_size}_{file_stat.st_mtime}".encode()
            ).hexdigest()[:12]
            return f"doc_{content_hash}"
    
    def _setup_converter(self) -> DocumentConverter:
        """Setup Docling converter with optimized settings."""
        accelerator_options = AcceleratorOptions(
            num_threads=config.DOCLING_NUM_THREADS, 
            device=AcceleratorDevice.AUTO
        )

        pipeline_options = PdfPipelineOptions()
        pipeline_options.accelerator_options = accelerator_options
        pipeline_options.do_ocr = config.DOCLING_DO_OCR
        pipeline_options.do_table_structure = config.DOCLING_DO_TABLE_STRUCTURE
        pipeline_options.table_structure_options.do_cell_matching = config.DOCLING_DO_CELL_MATCHING

        return DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_options=pipeline_options,
                )
            }
        )
    
    def _extract_document_info(self, markdown_text: str) -> Dict[str, Any]:
        """Extract title, authors, and other metadata from document."""
        lines = markdown_text.split('\n')
        
        title = ""
        authors = []
        
        # Look for title (first ## heading)
        for line in lines[:20]:  # Check first 20 lines
            line = line.strip()
            if line.startswith('## ') and not title:
                title = line[3:].strip()
                break
            elif line.startswith('# ') and not title:
                title = line[2:].strip()
                break
        
        # Look for authors (usually after title)
        for i, line in enumerate(lines[:30]):
            line = line.strip()
            # Common author patterns
            if any(indicator in line.lower() for indicator in ['author', 'et al.', '*']):
                # Extract potential author names
                if ',' in line or '.' in line:
                    # Clean up the line
                    author_line = line.replace('*', '').strip()
                    if author_line and not author_line.startswith('#'):
                        authors.append(author_line)
                        break
        
        return {
            "title": title or self.file_path.stem,
            "authors": authors or ["Unknown"],
        }
    
    def _extract_enhanced_metadata(self, markdown_text: str, doc_info: Dict[str, Any]) -> Dict[str, Any]:
        """Extract DOI and enhanced metadata from document."""
        enhanced_metadata = doc_info.copy()
        
        # Initialize DOI-related fields
        enhanced_metadata.update({
            "doi": None,
            "journal": None,
            "publication_date": None,
            "volume": None,
            "issue": None,
            "pages": None,
            "publisher": None,
            "keywords": [],
            "abstract": None,
            "citation_count": None,
            "url": None,
            "doi_extraction_method": None,
            "crossref_metadata_retrieved": False,
            "metadata_confidence": 0.0,
        })
        
        if not self.extract_doi or not self.doi_extractor:
            logger.info("DOI extraction disabled, using basic metadata only")
            return enhanced_metadata
        
        # Step 1: Extract DOI from PDF
        logger.info("🔍 Extracting DOI from PDF...")
        
        # First try extracting from original PDF
        doi = self.doi_extractor.extract_doi_from_pdf(str(self.file_path))
        
        if not doi:
            # Fallback: try extracting from markdown text
            doi = self.doi_extractor.extract_doi_from_text(markdown_text)
            enhanced_metadata["doi_extraction_method"] = "markdown_text"
        else:
            enhanced_metadata["doi_extraction_method"] = "pdf_direct"
        
        if doi:
            logger.info(f"✅ DOI found: {doi}")
            enhanced_metadata["doi"] = doi
            enhanced_metadata["metadata_confidence"] = 0.8
            
            # Step 2: Get enhanced metadata from Crossref
            if self.crossref_client:
                logger.info("📚 Fetching metadata from Crossref API...")
                try:
                    crossref_metadata = self.crossref_client.get_metadata_by_doi(doi)
                    
                    if crossref_metadata:
                        logger.info("✅ Crossref metadata retrieved successfully")
                        
                        # Update with Crossref data (prefer Crossref over extracted data)
                        if crossref_metadata.title:
                            enhanced_metadata["title"] = crossref_metadata.title
                        if crossref_metadata.authors:
                            enhanced_metadata["authors"] = crossref_metadata.authors
                        
                        # Add new Crossref-only fields
                        enhanced_metadata.update({
                            "journal": crossref_metadata.journal,
                            "publication_date": crossref_metadata.publication_date,
                            "volume": crossref_metadata.volume,
                            "issue": crossref_metadata.issue,
                            "pages": crossref_metadata.pages,
                            "publisher": crossref_metadata.publisher,
                            "keywords": crossref_metadata.keywords or [],
                            "abstract": crossref_metadata.abstract,
                            "citation_count": crossref_metadata.citation_count,
                            "url": crossref_metadata.url,
                            "crossref_metadata_retrieved": True,
                            "metadata_confidence": 1.0,
                        })
                        
                        # Log key metadata
                        logger.info(f"📖 Enhanced title: {enhanced_metadata['title']}")
                        if enhanced_metadata['journal']:
                            logger.info(f"📰 Journal: {enhanced_metadata['journal']}")
                        if enhanced_metadata['publication_date']:
                            logger.info(f"📅 Publication: {enhanced_metadata['publication_date'].year}")
                        if enhanced_metadata['citation_count']:
                            logger.info(f"📊 Citations: {enhanced_metadata['citation_count']}")
                    else:
                        logger.warning("❌ No metadata found in Crossref")
                        enhanced_metadata["metadata_confidence"] = 0.6
                        
                except Exception as e:
                    logger.error(f"❌ Crossref API error: {e}")
                    enhanced_metadata["metadata_confidence"] = 0.5
        else:
            logger.warning("❌ No DOI found in document")
            enhanced_metadata["metadata_confidence"] = 0.3
        
        return enhanced_metadata
    
    def _create_semantic_chunks(self, markdown_text: str, doc_info: Dict[str, Any]) -> List[LCDocument]:
        """Create semantically-aware chunks based on markdown structure with enhanced metadata."""
        
        # First split by headers
        header_chunks = self.header_splitter.split_text(markdown_text)
        
        all_chunks = []
        chunk_index = 0
        
        for header_chunk in header_chunks:
            # Get header information
            section = header_chunk.metadata.get("Section", "")
            subsection = header_chunk.metadata.get("Subsection", "")
            subsubsection = header_chunk.metadata.get("Subsubsection", "")
            
            # Create header hierarchy
            headers = []
            if header_chunk.metadata.get("Title"):
                headers.append(header_chunk.metadata["Title"])
            if section:
                headers.append(section)
            if subsection:
                headers.append(subsection)
            if subsubsection:
                headers.append(subsubsection)
            
            # If chunk is too large, split it further
            if len(header_chunk.page_content) > config.MAX_CHUNK_SIZE:
                sub_chunks = self.text_splitter.split_text(header_chunk.page_content)
                
                for sub_chunk in sub_chunks:
                    chunk_metadata = {
                        # Core metadata
                        "source_file": str(self.file_path),
                        "document_id": self.document_id,
                        "title": doc_info["title"],
                        "authors": doc_info["authors"],
                        "file_size": self.file_path.stat().st_size,
                        "chunk_index": chunk_index,
                        "section": section,
                        "subsection": subsection,
                        "headers": headers,
                        "chunk_type": "semantic_sub_chunk",
                        
                        # Enhanced DOI metadata
                        "doi": doc_info.get("doi"),
                        "journal": doc_info.get("journal"),
                        "publication_date": doc_info.get("publication_date"),
                        "volume": doc_info.get("volume"),
                        "issue": doc_info.get("issue"),
                        "pages": doc_info.get("pages"),
                        "publisher": doc_info.get("publisher"),
                        "keywords": doc_info.get("keywords", []),
                        "abstract": doc_info.get("abstract"),
                        "citation_count": doc_info.get("citation_count"),
                        "url": doc_info.get("url"),
                        "doi_extraction_method": doc_info.get("doi_extraction_method"),
                        "crossref_metadata_retrieved": doc_info.get("crossref_metadata_retrieved", False),
                        "metadata_confidence": doc_info.get("metadata_confidence", 0.0),
                    }
                    
                    all_chunks.append(LCDocument(
                        page_content=sub_chunk,
                        metadata=chunk_metadata
                    ))
                    chunk_index += 1
            else:
                # Keep the chunk as is
                chunk_metadata = {
                    # Core metadata
                    "source_file": str(self.file_path),
                    "document_id": self.document_id,
                    "title": doc_info["title"],
                    "authors": doc_info["authors"],
                    "file_size": self.file_path.stat().st_size,
                    "chunk_index": chunk_index,
                    "section": section,
                    "subsection": subsection,
                    "headers": headers,
                    "chunk_type": "semantic_chunk",
                    
                    # Enhanced DOI metadata
                    "doi": doc_info.get("doi"),
                    "journal": doc_info.get("journal"),
                    "publication_date": doc_info.get("publication_date"),
                    "volume": doc_info.get("volume"),
                    "issue": doc_info.get("issue"),
                    "pages": doc_info.get("pages"),
                    "publisher": doc_info.get("publisher"),
                    "keywords": doc_info.get("keywords", []),
                    "abstract": doc_info.get("abstract"),
                    "citation_count": doc_info.get("citation_count"),
                    "url": doc_info.get("url"),
                    "doi_extraction_method": doc_info.get("doi_extraction_method"),
                    "crossref_metadata_retrieved": doc_info.get("crossref_metadata_retrieved", False),
                    "metadata_confidence": doc_info.get("metadata_confidence", 0.0),
                }
                
                all_chunks.append(LCDocument(
                    page_content=header_chunk.page_content,
                    metadata=chunk_metadata
                ))
                chunk_index += 1
        
        # Add total chunks info to all chunks
        for chunk in all_chunks:
            chunk.metadata["total_chunks"] = len(all_chunks)
        
        return all_chunks
    
    def lazy_load(self) -> Iterator[LCDocument]:
        """Load and process document with semantic chunking and enhanced metadata."""
        print(f"\n📚 Processing document: {self.file_path.name}")
        print(f"🔖 Document ID: {self.document_id}")

        # Convert PDF to Docling document
        process_start = time.time()
        docling_doc = self.converter.convert(str(self.file_path)).document
        process_time = time.time() - process_start
        print(f"✅ PDF processed in {process_time:.2f} seconds")

        # Convert to markdown
        convert_start = time.time()
        markdown_text = docling_doc.export_to_markdown()
        convert_time = time.time() - convert_start
        print(f"✅ Markdown conversion in {convert_time:.2f} seconds")

        # Save markdown if requested
        if self.save_markdown:
            markdown_file = config.MARKDOWN_DIR / f"{self.document_id}_{self.file_path.stem}.md"
            with open(markdown_file, 'w', encoding='utf-8') as f:
                f.write(markdown_text)
            print(f"💾 Markdown saved: {markdown_file.name}")

        # Extract basic document metadata
        basic_doc_info = self._extract_document_info(markdown_text)
        
        # Extract enhanced metadata (including DOI and Crossref data)
        enhanced_doc_info = self._extract_enhanced_metadata(markdown_text, basic_doc_info)
        
        print(f"📖 Title: {enhanced_doc_info['title']}")
        print(f"✍️  Authors: {', '.join(enhanced_doc_info['authors'])}")
        
        # Print enhanced metadata if available
        if enhanced_doc_info.get('doi'):
            print(f"🔗 DOI: {enhanced_doc_info['doi']}")
        if enhanced_doc_info.get('journal'):
            print(f"📰 Journal: {enhanced_doc_info['journal']}")
        if enhanced_doc_info.get('publication_date'):
            print(f"📅 Published: {enhanced_doc_info['publication_date'].year}")
        if enhanced_doc_info.get('citation_count'):
            print(f"📊 Citations: {enhanced_doc_info['citation_count']}")
        
        print(f"🎯 Metadata Confidence: {enhanced_doc_info.get('metadata_confidence', 0.0):.1%}")

        # Create semantic chunks
        print("🔪 Creating semantic chunks by markdown structure...")
        chunk_start = time.time()
        chunks = self._create_semantic_chunks(markdown_text, enhanced_doc_info)
        chunk_time = time.time() - chunk_start
        
        print(f"✅ Created {len(chunks)} semantic chunks in {chunk_time:.2f} seconds")
        
        # Add processing times to metadata
        for chunk in chunks:
            chunk.metadata.update({
                "process_time": process_time,
                "convert_time": convert_time,
                "chunk_time": chunk_time
            })

        # Yield all chunks
        for chunk in chunks:
            yield chunk