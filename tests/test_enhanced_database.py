"""
Test script for the metadata-enhanced database system.
Tests integration with existing FAISS database and enhanced metadata functionality.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from src.metadata_enhanced_database import MetadataEnhancedDatabase
from src.metadata_schema import DocumentType, MetadataQuality


def test_enhanced_database():
    """Test the enhanced database functionality."""
    print("🧪 Testing Enhanced Database System")
    print("=" * 50)
    
    # Test 1: Initialize enhanced database
    print("\n📋 Test 1: Initializing Enhanced Database")
    
    # Use a test database name to avoid affecting main database
    test_db_name = "test_enhanced_db"
    
    # Initialize with DOI extraction disabled for this test
    db = MetadataEnhancedDatabase(
        database_name=test_db_name,
        crossref_email=None,  # Disable DOI extraction for this test
        enable_doi_extraction=False
    )
    
    print(f"✅ Initialized database: {db.database_name}")
    print(f"✅ Enhanced metadata file: {db.enhanced_metadata_file}")
    
    # Test 2: Check initial stats
    print("\n📋 Test 2: Initial Database Stats")
    stats = db.get_enhanced_stats()
    print(f"✅ Total documents: {stats['total_documents']}")
    print(f"✅ Enhanced documents: {stats['enhanced_documents']}")
    print(f"✅ DOI coverage: {stats['doi_coverage']:.1%}")
    print(f"✅ Journal coverage: {stats['journal_coverage']:.1%}")
    
    # Test 3: Test metadata search (should return empty results initially)
    print("\n📋 Test 3: Metadata Search (Empty Database)")
    
    # Search by journal
    journal_results = db.search_by_metadata(journal="Nature")
    print(f"✅ Journal search results: {len(journal_results)}")
    
    # Search by year
    year_results = db.search_by_metadata(year=2023)
    print(f"✅ Year search results: {len(year_results)}")
    
    # Search by DOI
    doi_results = db.search_by_metadata(doi="10.1234/example")
    print(f"✅ DOI search results: {len(doi_results)}")
    
    # Test 4: Test metadata filtering with semantic search
    print("\n📋 Test 4: Metadata-Filtered Semantic Search")
    
    # This should return empty since we have no documents
    filtered_results = db.search_with_metadata_filter(
        query="machine learning",
        k=5,
        metadata_filters={"year": 2023}
    )
    print(f"✅ Filtered search results: {len(filtered_results)}")
    
    # Test 5: Test enhanced document listing
    print("\n📋 Test 5: Enhanced Document Listing")
    enhanced_docs = db.list_enhanced_documents()
    print(f"✅ Enhanced documents list: {len(enhanced_docs)}")
    
    # Test 6: Test index statistics
    print("\n📋 Test 6: Index Statistics")
    index_stats = db.metadata_index.get_stats()
    print(f"✅ Total DOIs: {index_stats['total_dois']}")
    print(f"✅ Unique journals: {index_stats['unique_journals']}")
    print(f"✅ Unique keywords: {index_stats['unique_keywords']}")
    print(f"✅ Document types: {index_stats['document_types']}")
    print(f"✅ Quality distribution: {index_stats['quality_distribution']}")
    
    print("\n🎉 Enhanced database tests completed successfully!")
    print("💡 To test with real documents, add PDFs using db.add_document()")
    
    return True


def test_with_existing_database():
    """Test integration with existing main database."""
    print("\n" + "=" * 50)
    print("🔄 Testing Integration with Existing Database")
    print("=" * 50)
    
    # Test with main database (if it exists)
    try:
        db = MetadataEnhancedDatabase(
            database_name="main_collection",  # Use existing database
            crossref_email=None,  # Disable DOI extraction
            enable_doi_extraction=False
        )
        
        print(f"✅ Connected to existing database: {db.database_name}")
        
        # Get stats
        stats = db.get_enhanced_stats()
        print(f"📊 Total documents: {stats['total_documents']}")
        print(f"📊 Enhanced documents: {stats['enhanced_documents']}")
        print(f"📊 Vector count: {stats['vector_count']}")
        
        # List documents
        docs = db.list_enhanced_documents()
        if docs:
            print(f"📋 Found {len(docs)} enhanced documents:")
            for doc in docs[:3]:  # Show first 3
                print(f"   - {doc['title'][:50]}...")
                if doc['academic']['doi']:
                    print(f"     DOI: {doc['academic']['doi']}")
                if doc['academic']['journal']:
                    print(f"     Journal: {doc['academic']['journal']}")
                print(f"     Quality: {doc['academic']['metadata_quality']}")
                print()
        
        # Test search functionality
        if docs:
            print("🔍 Testing semantic search with enhanced metadata...")
            results = db.search("mortality", k=3)
            print(f"   Found {len(results)} search results")
            
            # Test metadata filtering
            results_filtered = db.search_with_metadata_filter(
                query="mortality",
                k=3,
                metadata_filters={"min_quality": MetadataQuality.FAIR}
            )
            print(f"   Found {len(results_filtered)} filtered results")
            
            if results_filtered:
                result = results_filtered[0]
                print(f"   Sample result academic info:")
                for key, value in result['academic_info'].items():
                    if value:
                        print(f"     {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"⚠️ Could not test with existing database: {e}")
        return False


if __name__ == "__main__":
    # Run basic tests first
    test_enhanced_database()
    
    # Then test with existing database if available
    test_with_existing_database()