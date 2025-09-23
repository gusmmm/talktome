"""
Test script for enhanced DOI extraction and metadata functionality.
"""

import logging
from pathlib import Path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from document_loader import SemanticDocumentLoader
from doi_extractor import DOIExtractor
from crossref_client import CrossrefClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_doi_extraction():
    """Test the DOI extraction components."""
    print("=" * 60)
    print("🧪 TESTING DOI EXTRACTION COMPONENTS")
    print("=" * 60)
    
    # Test 1: DOI Extractor
    print("\n1️⃣ Testing DOIExtractor...")
    extractor = DOIExtractor()
    
    test_texts = [
        "This paper discusses advanced techniques. DOI: 10.1038/nature12373",
        "Published in Nature journal, doi:10.1016/j.cell.2019.02.029",
        "Available at https://doi.org/10.1126/science.abc1234",
        "No DOI in this text",
    ]
    
    for i, text in enumerate(test_texts, 1):
        doi = extractor.extract_doi_from_text(text)
        status = "✅" if doi else "❌"
        print(f"  Test {i}: {status} Text: '{text[:50]}...' -> DOI: {doi}")
    
    print(f"  📊 Extraction Stats: {extractor.get_extraction_stats()}")
    
    # Test 2: Crossref Client
    print("\n2️⃣ Testing CrossrefClient...")
    client = CrossrefClient(email="test@example.com")
    
    test_doi = "10.1038/nature12373"
    print(f"  Testing with DOI: {test_doi}")
    
    metadata = client.get_metadata_by_doi(test_doi)
    if metadata:
        print("  ✅ Crossref metadata retrieved!")
        print(f"    Title: {metadata.title}")
        print(f"    Journal: {metadata.journal}")
        print(f"    Authors: {len(metadata.authors) if metadata.authors else 0} authors")
        print(f"    Citation Count: {metadata.citation_count}")
    else:
        print("  ❌ Failed to retrieve Crossref metadata")
    
    print(f"  📊 API Stats: {client.get_stats()}")

def test_document_loader():
    """Test the enhanced document loader (requires sample PDF)."""
    print("\n" + "=" * 60)
    print("🧪 TESTING ENHANCED DOCUMENT LOADER")
    print("=" * 60)
    
    # Look for sample PDFs in the documents directory
    pdf_dir = Path("documents/pdfs")
    if not pdf_dir.exists():
        print("❌ No documents/pdfs directory found. Skipping document loader test.")
        return
    
    pdf_files = list(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        print("❌ No PDF files found in documents/pdfs/. Skipping document loader test.")
        return
    
    # Test with the first PDF found
    test_pdf = pdf_files[0]
    print(f"📄 Testing with: {test_pdf.name}")
    
    try:
        # Create enhanced loader with DOI extraction enabled
        loader = SemanticDocumentLoader(
            file_path=str(test_pdf),
            save_markdown=True,
            extract_metadata=True,
            extract_doi=True,
            crossref_email="test@example.com"
        )
        
        print("\n🔄 Loading document with enhanced metadata...")
        
        # Load the first few chunks to test
        chunks = []
        chunk_count = 0
        for chunk in loader.lazy_load():
            chunks.append(chunk)
            chunk_count += 1
            if chunk_count >= 3:  # Just test first 3 chunks
                break
        
        if chunks:
            print(f"\n✅ Successfully loaded {len(chunks)} chunks")
            
            # Examine metadata from first chunk
            sample_chunk = chunks[0]
            metadata = sample_chunk.metadata
            
            print("\n📋 Sample Chunk Metadata:")
            print(f"  Document ID: {metadata.get('document_id')}")
            print(f"  Title: {metadata.get('title')}")
            print(f"  Authors: {metadata.get('authors')}")
            print(f"  DOI: {metadata.get('doi', 'Not found')}")
            print(f"  Journal: {metadata.get('journal', 'Not found')}")
            print(f"  Publication Date: {metadata.get('publication_date', 'Not found')}")
            print(f"  Citation Count: {metadata.get('citation_count', 'Not found')}")
            print(f"  Metadata Confidence: {metadata.get('metadata_confidence', 0):.1%}")
            print(f"  Crossref Retrieved: {metadata.get('crossref_metadata_retrieved', False)}")
            
            print("\n✅ Enhanced document loader test completed successfully!")
        else:
            print("❌ No chunks loaded from document")
            
    except Exception as e:
        print(f"❌ Document loader test failed: {e}")
        logger.exception("Detailed error:")

def main():
    """Run all tests."""
    print("🚀 TALKTOME DOI EXTRACTION TESTING SUITE")
    print("=" * 60)
    
    try:
        # Test core components
        test_doi_extraction()
        
        # Test full integration (if PDFs available)
        test_document_loader()
        
        print("\n" + "=" * 60)
        print("🎉 TESTING COMPLETE!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Testing failed with error: {e}")
        logger.exception("Detailed error:")

if __name__ == "__main__":
    main()