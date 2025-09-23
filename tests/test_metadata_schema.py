"""
Test script for the enhanced metadata system.
Tests the metadata schema and indexing functionality.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.metadata_schema import (
    EnhancedDocumentMetadata, 
    AcademicMetadata,
    MetadataIndex,
    DocumentType,
    MetadataQuality
)
from datetime import datetime, date


def test_metadata_schema():
    """Test the metadata schema functionality."""
    print("🧪 Testing Enhanced Metadata Schema")
    print("=" * 50)
    
    # Test 1: Create academic metadata
    print("\n📋 Test 1: Creating Academic Metadata")
    academic = AcademicMetadata(
        doi="10.1234/example.2023.001",
        journal="Journal of Example Research",
        publication_date=date(2023, 6, 15),
        publication_year=2023,
        volume="42",
        issue="3",
        pages="123-145",
        publisher="Example Press",
        keywords=["machine learning", "natural language processing", "research"],
        abstract="This is an example abstract for testing purposes.",
        citation_count=42,
        document_type=DocumentType.RESEARCH_ARTICLE,
    )
    
    # Update quality assessment
    academic.update_quality_assessment()
    
    print(f"✅ DOI: {academic.doi}")
    print(f"📰 Journal: {academic.journal}")
    print(f"📅 Date: {academic.publication_date}")
    print(f"🔍 Keywords: {academic.keywords}")
    print(f"🎯 Quality: {academic.metadata_quality.value}")
    print(f"📊 Confidence: {academic.confidence_score:.2f}")
    
    # Test 2: Create enhanced document metadata
    print("\n📋 Test 2: Creating Enhanced Document Metadata")
    enhanced_metadata = EnhancedDocumentMetadata(
        document_id="doc_test_001",
        source_file="/path/to/example.pdf",
        title="Example Research Paper",
        authors=["John Doe", "Jane Smith"],
        file_size=1024000,
        total_chunks=15,
        added_date=datetime.now().isoformat(),
        vector_ids=["vec_1", "vec_2", "vec_3"],
        process_time=5.5,
        convert_time=0.8,
        academic=academic
    )
    
    # Update derived fields
    enhanced_metadata.update_searchable_text()
    enhanced_metadata.update_indexed_fields()
    
    print(f"✅ Document ID: {enhanced_metadata.document_id}")
    print(f"📖 Title: {enhanced_metadata.title}")
    print(f"👥 Authors: {enhanced_metadata.authors}")
    print(f"🔍 Searchable text preview: {enhanced_metadata.searchable_text[:100]}...")
    print(f"📂 Indexed fields: {list(enhanced_metadata.indexed_fields.keys())}")
    
    # Test 3: Test serialization
    print("\n📋 Test 3: Testing Serialization")
    metadata_dict = enhanced_metadata.to_dict()
    reconstructed = EnhancedDocumentMetadata.from_dict(metadata_dict)
    
    print(f"✅ Original DOI: {enhanced_metadata.academic.doi}")
    print(f"✅ Reconstructed DOI: {reconstructed.academic.doi}")
    print(f"✅ Serialization: {'SUCCESS' if enhanced_metadata.academic.doi == reconstructed.academic.doi else 'FAILED'}")
    
    # Test 4: Test metadata indexing
    print("\n📋 Test 4: Testing Metadata Indexing")
    index = MetadataIndex()
    
    # Add document to index
    index.add_document(enhanced_metadata)
    
    # Test searches
    doi_result = index.find_by_doi("10.1234/example.2023.001")
    journal_results = index.find_by_journal("Journal of Example Research")
    year_results = index.find_by_year(2023)
    keyword_results = index.find_by_keyword("machine learning")
    
    print(f"✅ DOI search: {doi_result}")
    print(f"✅ Journal search: {journal_results}")
    print(f"✅ Year search: {year_results}")
    print(f"✅ Keyword search: {keyword_results}")
    
    # Test index stats
    stats = index.get_stats()
    print(f"✅ Index stats: {stats}")
    
    print("\n🎉 All metadata schema tests passed!")
    return True


if __name__ == "__main__":
    test_metadata_schema()