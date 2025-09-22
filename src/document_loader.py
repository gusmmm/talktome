"""
Enhanced document loader with semantic chunking and rich metadata.
"""

from typing import Iterator, List, Dict, Any, Optional
import time
import hashlib
from pathlib import Path
from dataclasses import dataclass

from langchain_core.documents import Document as LCDocument
from langchain_core.document_loaders import BaseLoader
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.pipeline_options import PdfPipelineOptions

from config.settings import config


@dataclass
class DocumentMetadata:
    """Rich metadata for documents."""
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
    """Enhanced loader with semantic chunking by markdown headers."""
    
    def __init__(
        self, 
        file_path: str, 
        save_markdown: bool = True,
        extract_metadata: bool = True
    ) -> None:
        self.file_path = Path(file_path)
        self.save_markdown = save_markdown
        self.extract_metadata = extract_metadata
        
        # Create document ID from file hash
        self.document_id = self._create_document_id()
        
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
    
    def _create_semantic_chunks(self, markdown_text: str, doc_info: Dict[str, Any]) -> List[LCDocument]:
        """Create semantically-aware chunks based on markdown structure."""
        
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
                        "source_file": str(self.file_path),
                        "document_id": self.document_id,
                        "title": doc_info["title"],
                        "authors": doc_info["authors"],
                        "file_size": self.file_path.stat().st_size,
                        "chunk_index": chunk_index,
                        "section": section,
                        "subsection": subsection,
                        "headers": headers,
                        "chunk_type": "semantic_sub_chunk"
                    }
                    
                    all_chunks.append(LCDocument(
                        page_content=sub_chunk,
                        metadata=chunk_metadata
                    ))
                    chunk_index += 1
            else:
                # Keep the chunk as is
                chunk_metadata = {
                    "source_file": str(self.file_path),
                    "document_id": self.document_id,
                    "title": doc_info["title"],
                    "authors": doc_info["authors"],
                    "file_size": self.file_path.stat().st_size,
                    "chunk_index": chunk_index,
                    "section": section,
                    "subsection": subsection,
                    "headers": headers,
                    "chunk_type": "semantic_chunk"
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
        """Load and process document with semantic chunking."""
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

        # Extract document metadata
        doc_info = self._extract_document_info(markdown_text)
        print(f"📖 Title: {doc_info['title']}")
        print(f"✍️  Authors: {', '.join(doc_info['authors'])}")

        # Create semantic chunks
        print("🔪 Creating semantic chunks by markdown structure...")
        chunk_start = time.time()
        chunks = self._create_semantic_chunks(markdown_text, doc_info)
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