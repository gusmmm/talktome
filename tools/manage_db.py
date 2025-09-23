#!/usr/bin/env python3
"""
Database management utility for TalkToMe system.
Add, remove, and manage documents in the database.
"""

import sys
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
# Add root to path for config
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import DocumentDatabase


def main():
    parser = argparse.ArgumentParser(
        description="Manage documents in TalkToMe database",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Add document command
    add_parser = subparsers.add_parser('add', help='Add PDF document to database')
    add_parser.add_argument('pdf_path', help='Path to PDF file')
    add_parser.add_argument('--force', action='store_true', help='Force reprocessing')
    add_parser.add_argument('--database', help='Database name')
    
    # Remove document command
    remove_parser = subparsers.add_parser('remove', help='Remove document from database')
    remove_parser.add_argument('document_id', help='Document ID to remove')
    remove_parser.add_argument('--database', help='Database name')
    
    # List documents command
    list_parser = subparsers.add_parser('list', help='List all documents')
    list_parser.add_argument('--database', help='Database name')
    
    # Search command
    search_parser = subparsers.add_parser('search', help='Search documents')
    search_parser.add_argument('query', help='Search query')
    search_parser.add_argument('-k', type=int, default=5, help='Number of results')
    search_parser.add_argument('--database', help='Database name')
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show database statistics')
    stats_parser.add_argument('--database', help='Database name')
    
    # Info command
    info_parser = subparsers.add_parser('info', help='Show document information')
    info_parser.add_argument('document_id', help='Document ID')
    info_parser.add_argument('--database', help='Database name')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Initialize database
    db = DocumentDatabase(args.database)
    
    if args.command == 'add':
        add_document(db, args)
    elif args.command == 'remove':
        remove_document(db, args)
    elif args.command == 'list':
        list_documents(db)
    elif args.command == 'search':
        search_documents(db, args)
    elif args.command == 'stats':
        show_stats(db)
    elif args.command == 'info':
        show_document_info(db, args)


def add_document(db: DocumentDatabase, args):
    """Add a document to the database."""
    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        print(f"❌ File not found: {pdf_path}")
        return
    
    success = db.add_document(str(pdf_path), args.force)
    if success:
        print("✅ Document added successfully!")
    else:
        print("❌ Failed to add document")


def remove_document(db: DocumentDatabase, args):
    """Remove a document from the database."""
    success = db.remove_document(args.document_id)
    if not success:
        print("❌ Failed to remove document")


def list_documents(db: DocumentDatabase):
    """List all documents."""
    docs = db.list_documents()
    
    if not docs:
        print("📭 No documents in database")
        return
    
    print(f"\n📚 Documents in database ({len(docs)} total):")
    print("=" * 100)
    
    for i, doc in enumerate(docs, 1):
        print(f"\n📄 DOCUMENT {i}:")
        print(f"🔖 ID: {doc['document_id']}")
        print(f"📖 Title: {doc['title']}")
        print(f"✍️  Authors: {', '.join(doc['authors'])}")
        print(f"📁 File: {Path(doc['source_file']).name}")
        print(f"📊 Chunks: {doc['total_chunks']}")
        print(f"💾 Size: {doc['file_size']:,} bytes")
        print(f"📅 Added: {doc['added_date']}")
        print(f"⚡ Process time: {doc.get('process_time', 0):.1f}s")
        print("-" * 50)


def search_documents(db: DocumentDatabase, args):
    """Search documents."""
    results = db.search_with_sources(args.query, args.k)
    
    if not results:
        print(f"❌ No results found for: {args.query}")
        return
    
    print(f"\n🔍 Found {len(results)} results for: {args.query}")
    print("=" * 80)
    
    for i, result in enumerate(results, 1):
        source_info = result['source_info']
        print(f"\n📄 RESULT {i}:")
        print(f"📖 Title: {source_info['title']}")
        print(f"✍️  Authors: {', '.join(source_info['authors'])}")
        print(f"📂 Section: {source_info.get('section_path', 'Document content')}")
        print(f"📁 File: {source_info['file_name']}")
        print("-" * 50)
        content = result['content']
        print(content[:400] + "..." if len(content) > 400 else content)
        print("-" * 50)


def show_stats(db: DocumentDatabase):
    """Show database statistics."""
    stats = db.get_stats()
    
    print("\n📊 DATABASE STATISTICS:")
    print("=" * 50)
    print(f"📚 Total documents: {stats['total_documents']}")
    print(f"📄 Total chunks: {stats['total_chunks']}")
    print(f"🔢 Vector count: {stats['vector_count']}")
    print(f"🏷️  Database name: {stats['database_name']}")
    print(f"🤖 Embedding model: {stats['embedding_model']}")
    print(f"💾 Database path: {stats['database_path']}")


def show_document_info(db: DocumentDatabase, args):
    """Show detailed information about a document."""
    doc_info = db.get_document_info(args.document_id)
    
    if not doc_info:
        print(f"❌ Document not found: {args.document_id}")
        return
    
    print(f"\n📄 DOCUMENT INFORMATION:")
    print("=" * 50)
    print(f"🔖 ID: {doc_info['document_id']}")
    print(f"📖 Title: {doc_info['title']}")
    print(f"✍️  Authors: {', '.join(doc_info['authors'])}")
    print(f"📁 Source file: {Path(doc_info['source_file']).name}")
    print(f"📊 Total chunks: {doc_info['total_chunks']}")
    print(f"💾 File size: {doc_info['file_size']:,} bytes")
    print(f"📅 Added: {doc_info['added_date']}")
    print(f"⚡ Process time: {doc_info.get('process_time', 0):.1f}s")
    print(f"🔄 Convert time: {doc_info.get('convert_time', 0):.1f}s")
    
    # Show some sample chunks
    sample_results = db.search("", k=3)  # Get some sample chunks from this doc
    doc_chunks = [r for r in sample_results if r.metadata.get('document_id') == args.document_id]
    
    if doc_chunks:
        print(f"\n📝 SAMPLE CONTENT ({len(doc_chunks)} chunks shown):")
        print("-" * 50)
        for i, chunk in enumerate(doc_chunks[:3], 1):
            section = chunk.metadata.get('section', 'Document content')
            print(f"\nChunk {i} ({section}):")
            content = chunk.page_content
            print(content[:200] + "..." if len(content) > 200 else content)
            print("-" * 30)


if __name__ == "__main__":
    main()