#!/usr/bin/env python3
"""
Quick document search utility for TalkToMe system.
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
        description="Quick search in TalkToMe database",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('query', help='Search query')
    parser.add_argument('-k', type=int, default=5, help='Number of results (default: 5)')
    parser.add_argument('--database', help='Database name')
    parser.add_argument('--verbose', '-v', action='store_true', help='Show detailed results')
    
    args = parser.parse_args()
    
    # Initialize database
    db = DocumentDatabase(args.database)
    
    # Perform search
    results = db.search_with_sources(args.query, args.k)
    
    if not results:
        print(f"❌ No results found for: {args.query}")
        return
    
    print(f"🔍 Found {len(results)} results for: '{args.query}'")
    print("=" * 80)
    
    for i, result in enumerate(results, 1):
        source_info = result['source_info']
        
        print(f"\n📄 RESULT {i}:")
        print(f"📖 {source_info['title']}")
        print(f"✍️  {', '.join(source_info['authors'])}")
        
        if args.verbose:
            print(f"📂 Section: {source_info.get('section_path', 'Document content')}")
            print(f"📁 File: {source_info['file_name']}")
            print(f"🔢 Chunk: {source_info['chunk_index']+1}/{source_info['total_chunks']}")
        
        print("-" * 60)
        content = result['content']
        
        if args.verbose:
            print(content)
        else:
            print(content[:300] + "..." if len(content) > 300 else content)
        
        print("-" * 60)


if __name__ == "__main__":
    main()