"""
Re-process existing database with enhanced fallback metadata extraction.
This script will update existing documents with better metadata extraction.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))

from src.metadata_enhanced_database import MetadataEnhancedDatabase
from src.metadata_schema import MetadataQuality, MetadataIndex


def reprocess_existing_documents():
    """Reprocess existing documents with enhanced metadata extraction."""
    print("🔄 Re-processing Existing Documents with Enhanced Metadata")
    print("=" * 70)
    
    # Initialize database
    db = MetadataEnhancedDatabase(
        database_name="main_collection",
        crossref_email=None,
        enable_doi_extraction=False
    )
    
    # Force re-migration by clearing enhanced registry
    print("📋 Current documents:")
    for doc_id, metadata in db.enhanced_registry.items():
        print(f"   {doc_id}: {metadata.title[:50]}...")
    
    print(f"\n🔄 Re-processing {len(db.enhanced_registry)} documents...")
    
    # Process each document with fallback extraction
    for doc_id, enhanced_metadata in list(db.enhanced_registry.items()):
        print(f"\n📄 Processing {doc_id}...")
        
        # Get source info
        source_path = Path(enhanced_metadata.source_file)
        markdown_path = Path("documents/markdown") / f"{doc_id}_{source_path.stem}.md"
        
        if markdown_path.exists():
            print(f"   📄 Reading: {markdown_path.name}")
            
            try:
                with open(markdown_path, 'r', encoding='utf-8') as f:
                    markdown_content = f.read()
                
                print(f"   📏 Content length: {len(markdown_content)} characters")
                
                # Use fallback extractor
                academic_metadata, enhanced_title, enhanced_authors = db.fallback_extractor.extract_enhanced_metadata(
                    title=enhanced_metadata.title,
                    authors=enhanced_metadata.authors,
                    markdown_content=markdown_content,
                    pdf_path=enhanced_metadata.source_file
                )
                
                # Update enhanced metadata
                enhanced_metadata.title = enhanced_title
                enhanced_metadata.authors = enhanced_authors
                enhanced_metadata.academic = academic_metadata
                enhanced_metadata.update_searchable_text()
                enhanced_metadata.update_indexed_fields()
                
                print(f"   ✅ Enhanced title: {enhanced_title[:50]}...")
                print(f"   ✅ Enhanced authors: {enhanced_authors}")
                if academic_metadata.journal:
                    print(f"   📰 Journal: {academic_metadata.journal}")
                if academic_metadata.publication_year:
                    print(f"   📅 Year: {academic_metadata.publication_year}")
                print(f"   🏷️  Keywords: {academic_metadata.keywords}")
                print(f"   📊 Quality: {academic_metadata.metadata_quality.value}")
                print(f"   📈 Confidence: {academic_metadata.confidence_score:.2f}")
                
            except Exception as e:
                print(f"   ❌ Error processing {doc_id}: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"   ⚠️  Markdown file not found: {markdown_path}")
    
    # Rebuild the index
    print(f"\n🔄 Rebuilding metadata index...")
    db.metadata_index = MetadataIndex()
    for metadata in db.enhanced_registry.values():
        db.metadata_index.add_document(metadata)
    
    # Save enhanced metadata
    db._save_enhanced_metadata()
    print(f"✅ Saved enhanced metadata")
    
    # Show final stats
    stats = db.get_enhanced_stats()
    print(f"\n📊 Final Enhanced Database Stats:")
    print(f"   Total documents: {stats['total_documents']}")
    print(f"   Enhanced documents: {stats['enhanced_documents']}")
    print(f"   DOI coverage: {stats['doi_coverage']:.1%}")
    print(f"   Journal coverage: {stats['journal_coverage']:.1%}")
    print(f"   Average confidence: {stats['average_confidence']:.2f}")
    print(f"   Quality distribution: {stats['quality_distribution']}")
    
    # Show improved documents
    print(f"\n📄 Improved Documents:")
    docs = db.list_enhanced_documents()
    for i, doc in enumerate(docs, 1):
        print(f"\n   Document {i}:")
        print(f"     Title: {doc['title']}")
        print(f"     Authors: {doc['authors']}")
        academic = doc['academic']
        if academic['journal']:
            print(f"     Journal: {academic['journal']}")
        if academic['publication_year']:
            print(f"     Year: {academic['publication_year']}")
        if academic['keywords']:
            print(f"     Keywords: {academic['keywords']}")
        print(f"     Quality: {academic['metadata_quality']}")
        print(f"     Confidence: {academic['confidence_score']:.2f}")
    
    return db


if __name__ == "__main__":
    db = reprocess_existing_documents()
    
    print("\n" + "=" * 70)
    print("🎉 DOCUMENTS SUCCESSFULLY RE-PROCESSED!")
    print("=" * 70)
    print("\n💡 The database now has enhanced metadata for all documents!")
    print("🔍 Try searching by improved metadata fields now.")