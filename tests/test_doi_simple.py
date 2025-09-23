"""
Simplified test for DOI extraction from existing markdown files.
"""

import logging
from pathlib import Path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from doi_extractor import DOIExtractor
from crossref_client import CrossrefClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_doi_from_markdown():
    """Test DOI extraction from existing markdown files."""
    print("=" * 60)
    print("🧪 TESTING DOI EXTRACTION FROM MARKDOWN FILES")
    print("=" * 60)
    
    # Look for markdown files in documents directory
    markdown_dir = Path("documents/markdown")
    if not markdown_dir.exists():
        print("❌ No documents/markdown directory found.")
        return
    
    markdown_files = list(markdown_dir.glob("*.md"))
    if not markdown_files:
        print("❌ No markdown files found in documents/markdown/.")
        return
    
    # Initialize extractors
    doi_extractor = DOIExtractor()
    crossref_client = CrossrefClient(email="test@example.com", enable_cache=False)  # Disable cache to avoid SQLite issues
    
    # Test with available markdown files
    for md_file in markdown_files[:3]:  # Test first 3 files
        print(f"\n📄 Testing: {md_file.name}")
        
        try:
            # Read markdown content
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            print(f"  📏 Content length: {len(content):,} characters")
            
            # Extract DOI from text
            doi = doi_extractor.extract_doi_from_text(content)
            
            if doi:
                print(f"  ✅ DOI found: {doi}")
                
                # Get enhanced metadata from Crossref
                print("  🔍 Fetching Crossref metadata...")
                try:
                    metadata = crossref_client.get_metadata_by_doi(doi)
                    
                    if metadata:
                        print("  ✅ Enhanced metadata retrieved:")
                        print(f"    📖 Title: {metadata.title}")
                        print(f"    📰 Journal: {metadata.journal}")
                        if metadata.authors and len(metadata.authors) > 0:
                            authors_str = ', '.join(metadata.authors[:3])
                            if len(metadata.authors) > 3:
                                authors_str += f" (and {len(metadata.authors) - 3} more)"
                            print(f"    ✍️  Authors: {authors_str}")
                        print(f"    📅 Date: {metadata.publication_date}")
                        print(f"    📊 Citations: {metadata.citation_count}")
                        print(f"    🏛️ Publisher: {metadata.publisher}")
                    else:
                        print("  ❌ No Crossref metadata found")
                        
                except Exception as e:
                    print(f"  ❌ Crossref lookup failed: {e}")
            else:
                print("  ❌ No DOI found in document")
                # Show first few lines to understand content
                lines = content.split('\n')[:10]
                print("  📝 First 10 lines:")
                for i, line in enumerate(lines, 1):
                    print(f"    {i:2}: {line[:80]}")
        
        except Exception as e:
            print(f"  ❌ Error processing {md_file.name}: {e}")
    
    # Show extraction stats
    print(f"\n📊 DOI Extractor Stats: {doi_extractor.get_extraction_stats()}")
    print(f"📊 Crossref Client Stats: {crossref_client.get_stats()}")

def test_pdf_doi_extraction():
    """Test DOI extraction directly from PDF files."""
    print("\n" + "=" * 60)
    print("🧪 TESTING DIRECT PDF DOI EXTRACTION")
    print("=" * 60)
    
    # Look for PDFs
    pdf_dir = Path("documents/pdfs")
    if not pdf_dir.exists():
        print("❌ No documents/pdfs directory found.")
        return
    
    pdf_files = list(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        print("❌ No PDF files found.")
        return
    
    # Initialize extractor
    doi_extractor = DOIExtractor()
    
    # Test with first PDF
    test_pdf = pdf_files[0]
    print(f"📄 Testing direct PDF extraction: {test_pdf.name}")
    
    try:
        # Extract DOI directly from PDF
        doi = doi_extractor.extract_doi_from_pdf(str(test_pdf))
        
        if doi:
            print(f"✅ DOI extracted from PDF: {doi}")
            
            # Validate the DOI
            is_valid = doi_extractor.validate_doi_format(doi)
            print(f"📋 DOI validation: {'✅ Valid' if is_valid else '❌ Invalid'}")
            
        else:
            print("❌ No DOI found in PDF")
            
    except Exception as e:
        print(f"❌ PDF extraction failed: {e}")
        logger.exception("Detailed error:")
    
    print(f"📊 PDF Extraction Stats: {doi_extractor.get_extraction_stats()}")

def main():
    """Run all tests."""
    print("🚀 SIMPLIFIED DOI EXTRACTION TESTS")
    print("=" * 60)
    
    try:
        # Test with existing markdown files
        test_doi_from_markdown()
        
        # Test direct PDF extraction
        test_pdf_doi_extraction()
        
        print("\n" + "=" * 60)
        print("🎉 SIMPLIFIED TESTING COMPLETE!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Testing failed with error: {e}")
        logger.exception("Detailed error:")

if __name__ == "__main__":
    main()