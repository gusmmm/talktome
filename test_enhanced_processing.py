#!/usr/bin/env python3
"""
Test script to verify enhanced database processing with DOI extraction.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from metadata_enhanced_database import MetadataEnhancedDatabase
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def main():
    print("🔬 Testing Enhanced Database Processing")
    print("=" * 50)
    
    # Create enhanced database
    db = MetadataEnhancedDatabase(
        database_name="test_enhanced",
        crossref_email="test@example.com",
        enable_doi_extraction=True
    )
    
    # Test PDFs
    pdf_files = [
        "documents/pdfs/PREDICTING MORTALITY IN BURN PATIENTS.pdf",
        "documents/pdfs/2023 Update on Sepsis and Septic Shock in Adult Patients.pdf"
    ]
    
    for pdf_file in pdf_files:
        if Path(pdf_file).exists():
            print(f"\n📄 Processing: {pdf_file}")
            try:
                db.add_document(pdf_file)
                print(f"✅ Successfully processed: {pdf_file}")
            except Exception as e:
                print(f"❌ Error processing {pdf_file}: {e}")
        else:
            print(f"❌ File not found: {pdf_file}")
    
    # Show enhanced stats
    print(f"\n📊 Enhanced Database Statistics:")
    print("=" * 30)
    stats = db.get_enhanced_stats()
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    # List documents with enhanced info
    print(f"\n📚 Enhanced Document List:")
    print("=" * 30)
    docs = db.list_enhanced_documents()
    for i, doc in enumerate(docs, 1):
        print(f"\n📄 Document {i}:")
        print(f"  🔖 ID: {doc['document_id']}")
        print(f"  📖 Title: {doc.get('title', 'N/A')}")
        print(f"  ✍️ Authors: {', '.join(doc.get('authors', []))}")
        if doc.get('doi'):
            print(f"  🔗 DOI: {doc['doi']}")
            print(f"  📰 Journal: {doc.get('journal', 'N/A')}")
            print(f"  📅 Year: {doc.get('publication_year', 'N/A')}")
            print(f"  📊 Citations: {doc.get('citation_count', 'N/A')}")
        print(f"  🎯 Quality: {doc.get('metadata_quality', 'N/A')}")

if __name__ == "__main__":
    main()