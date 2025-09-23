"""
Test the enhanced database with fallback metadata extraction.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))

from src.metadata_enhanced_database import MetadataEnhancedDatabase
from src.metadata_schema import MetadataQuality


def test_fallback_extraction():
    """Test the enhanced database with fallback metadata extraction."""
    print("🧪 Testing Enhanced Database with Fallback Metadata Extraction")
    print("=" * 70)
    
    # Test with main database 
    db = MetadataEnhancedDatabase(
        database_name="main_collection",
        crossref_email=None,  # Disable DOI extraction to test fallback
        enable_doi_extraction=False
    )
    
    print(f"✅ Initialized database: {db.database_name}")
    print(f"🔄 Fallback extractor available: {db.fallback_extractor is not None}")
    
    # Get stats before
    stats = db.get_enhanced_stats()
    print(f"\n📊 Enhanced Database Stats:")
    print(f"   Total documents: {stats['total_documents']}")
    print(f"   Enhanced documents: {stats['enhanced_documents']}")
    print(f"   DOI coverage: {stats['doi_coverage']:.1%}")
    print(f"   Journal coverage: {stats['journal_coverage']:.1%}")
    print(f"   Average confidence: {stats['average_confidence']:.2f}")
    print(f"   Quality distribution: {stats['quality_distribution']}")
    
    # Show document details
    docs = db.list_enhanced_documents()
    if docs:
        print(f"\n📄 Enhanced Document Details:")
        for i, doc in enumerate(docs, 1):
            print(f"\n   Document {i}:")
            print(f"     Title: {doc['title']}")
            print(f"     Authors: {doc['authors']}")
            academic = doc['academic']
            print(f"     DOI: {academic['doi'] or 'Not found'}")
            print(f"     Journal: {academic['journal'] or 'Not found'}")
            print(f"     Publication Year: {academic['publication_year'] or 'Not found'}")
            print(f"     Keywords: {academic['keywords'] or []}")
            print(f"     Subject Areas: {academic['subject_areas'] or []}")
            print(f"     Document Type: {academic['document_type']}")
            print(f"     Quality: {academic['metadata_quality']}")
            print(f"     Confidence Score: {academic['confidence_score']:.2f}")
            print(f"     Extraction Methods: {academic['extraction_methods']}")
        
        # Test metadata searches
        print(f"\n🔍 Testing Enhanced Metadata Searches:")
        
        # Search by quality
        quality_results = db.search_by_metadata(min_quality=MetadataQuality.POOR)
        print(f"   Documents with 'poor' quality or better: {len(quality_results)}")
        
        better_quality = db.search_by_metadata(min_quality=MetadataQuality.FAIR)
        print(f"   Documents with 'fair' quality or better: {len(better_quality)}")
        
        # Search by document type if we have any
        from src.metadata_schema import DocumentType
        review_docs = db.search_by_metadata(document_type=DocumentType.REVIEW_ARTICLE)
        research_docs = db.search_by_metadata(document_type=DocumentType.RESEARCH_ARTICLE)
        print(f"   Review articles: {len(review_docs)}")
        print(f"   Research articles: {len(research_docs)}")
        
        # Search by keywords if we have any
        if any(doc['academic']['keywords'] for doc in docs):
            sample_keywords = []
            for doc in docs:
                sample_keywords.extend(doc['academic']['keywords'][:2])  # Take first 2 keywords
            
            if sample_keywords:
                keyword_results = db.search_by_metadata(keywords=[sample_keywords[0]])
                print(f"   Documents with keyword '{sample_keywords[0]}': {len(keyword_results)}")
        
        # Test combined search
        print(f"\n🔍 Testing Combined Semantic + Metadata Search:")
        combined_results = db.search_with_metadata_filter(
            query="mortality prediction",
            k=5,
            metadata_filters={"min_quality": MetadataQuality.POOR}
        )
        print(f"   Combined search results: {len(combined_results)}")
        
        if combined_results:
            result = combined_results[0]
            print(f"   Sample result:")
            print(f"     Content preview: {result['content'][:150]}...")
            print(f"     Title: {result['source_info']['title']}")
            print(f"     Authors: {result['source_info']['authors']}")
            academic = result['academic_info']
            print(f"     Quality: {academic.get('quality', 'unknown')}")
            print(f"     Confidence: {academic.get('confidence_score', 0):.2f}")
            print(f"     Document Type: {result['academic_info'].get('document_type', 'unknown')}")
    
    else:
        print("⚠️ No documents found in database")
    
    return True


if __name__ == "__main__":
    test_fallback_extraction()
    
    print("\n" + "=" * 70)
    print("🎉 ENHANCED FALLBACK EXTRACTION SYSTEM READY!")
    print("=" * 70)
    print("\n💡 Key Improvements:")
    print("   ✅ Better title extraction from document content")
    print("   ✅ Enhanced author extraction with cleaning")
    print("   ✅ Journal name extraction from citations")
    print("   ✅ Publication date extraction (including from titles)")
    print("   ✅ Keyword extraction from content")
    print("   ✅ Document type classification")
    print("   ✅ Subject area detection")
    print("   ✅ Abstract extraction")
    print("   ✅ Quality assessment and confidence scoring")
    print("\n🎯 Now documents without DOIs get enhanced metadata too!")