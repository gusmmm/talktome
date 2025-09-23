#!/usr/bin/env python3
"""
TalkToMe - Enhanced Multi-Document QA System
A research assistant for PDF documents with semantic chunking and source citations.
"""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
# Add root to path for config
sys.path.insert(0, str(Path(__file__).parent.parent))

from qa_system import DocumentQASystem, print_qa_result


def main():
    parser = argparse.ArgumentParser(
        description="Enhanced multi-document QA system for PDF research papers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  main_enhanced.py document.pdf                    # Add document and start QA
  main_enhanced.py document.pdf --add-only         # Just add document to database
  main_enhanced.py document.pdf --gemini           # Use Gemini instead of Ollama
  main_enhanced.py --query                         # Query existing database
  main_enhanced.py --query --gemini                # Query with Gemini
  main_enhanced.py --list                          # List documents in database
  main_enhanced.py --stats                         # Show database statistics"""
    )
    
    parser.add_argument(
        "pdf_path", 
        nargs="?",
        help="Path to PDF file to add to the database"
    )
    
    parser.add_argument(
        "--add-only", 
        action="store_true",
        help="Add document to database but don't start QA session"
    )
    
    parser.add_argument(
        "--query", 
        action="store_true",
        help="Start QA session with existing database"
    )
    
    parser.add_argument(
        "--list", 
        action="store_true",
        help="List all documents in the database"
    )
    
    parser.add_argument(
        "--stats", 
        action="store_true",
        help="Show database statistics"
    )
    
    parser.add_argument(
        "--force", 
        action="store_true",
        help="Force reprocessing of document if it already exists"
    )
    
    parser.add_argument(
        "--database", 
        default=None,
        help="Database name to use (default: main_collection)"
    )
    
    parser.add_argument(
        "--model", 
        default=None,
        help="LLM model to use (default: llama3.2)"
    )
    
    parser.add_argument(
        "--gemini", 
        action="store_true",
        help="Use Gemini instead of Ollama (requires GEMINI_API_KEY in .env)"
    )
    
    args = parser.parse_args()
    
    # Initialize QA system
    print("🚀 Initializing Enhanced TalkToMe System...")
    qa_system = DocumentQASystem(
        database_name=args.database,
        llm_model=args.model,
        use_gemini=args.gemini
    )
    
    # Handle different modes
    if args.list:
        list_documents(qa_system)
        return
    
    if args.stats:
        show_stats(qa_system)
        return
    
    if args.pdf_path:
        # Add document
        pdf_path = Path(args.pdf_path)
        if not pdf_path.exists():
            print(f"❌ Error: File '{pdf_path}' not found")
            return
        
        success = qa_system.add_document(str(pdf_path), args.force)
        if not success:
            print("❌ Failed to add document")
            return
        
        if args.add_only:
            print("✅ Document added successfully!")
            return
    
    # Start QA session
    if args.query or args.pdf_path:
        start_qa_session(qa_system)
    else:
        parser.print_help()


def list_documents(qa_system: DocumentQASystem):
    """List all documents in the database."""
    docs = qa_system.list_documents()
    
    if not docs:
        print("📭 No documents in database")
        return
    
    print(f"\n📚 Documents in database ({len(docs)} total):")
    print("=" * 80)
    
    for i, doc in enumerate(docs, 1):
        print(f"\n📄 DOCUMENT {i}:")
        print(f"🔖 ID: {doc['document_id']}")
        print(f"📖 Title: {doc['title']}")
        print(f"✍️  Authors: {', '.join(doc['authors'])}")
        print(f"📁 File: {Path(doc['source_file']).name}")
        print(f"📊 Chunks: {doc['total_chunks']}")
        print(f"📅 Added: {doc['added_date']}")
        print("-" * 40)


def show_stats(qa_system: DocumentQASystem):
    """Show database statistics."""
    stats = qa_system.get_database_stats()
    
    print("\n📊 DATABASE STATISTICS:")
    print("=" * 50)
    print(f"📚 Total documents: {stats['total_documents']}")
    print(f"📄 Total chunks: {stats['total_chunks']}")
    print(f"🔢 Vector count: {stats['vector_count']}")
    print(f"🏷️  Database name: {stats['database_name']}")
    print(f"🤖 Embedding model: {stats['embedding_model']}")
    print(f"💾 Database path: {stats['database_path']}")


def start_qa_session(qa_system: DocumentQASystem):
    """Start interactive QA session."""
    docs = qa_system.list_documents()
    
    if not docs:
        print("❌ No documents in database. Add documents first.")
        return
    
    print(f"\n📚 Ready to answer questions about {len(docs)} documents!")
    print("💡 Available commands:")
    print("   • Ask any question about your documents")
    print("   • Type 'list' to see all documents")
    print("   • Type 'stats' to see database statistics") 
    print("   • Type 'search <query>' to search without asking a question")
    print("   • Type 'quit' to exit")
    print("\n" + "=" * 80)
    
    chat_history = []
    
    while True:
        try:
            question = input("\n❓ Ask a question: ").strip()
            
            if not question:
                continue
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if question.lower() == 'list':
                list_documents(qa_system)
                continue
            
            if question.lower() == 'stats':
                show_stats(qa_system)
                continue
            
            if question.lower().startswith('search '):
                search_query = question[7:].strip()
                if search_query:
                    print(f"\n🔍 Searching for: {search_query}")
                    results = qa_system.search_documents(search_query)
                    
                    if results:
                        print(f"\n📋 Found {len(results)} relevant chunks:")
                        for i, result in enumerate(results, 1):
                            source_info = result['source_info']
                            print(f"\n📄 RESULT {i}:")
                            print(f"📖 {source_info['title']}")
                            print(f"📂 {source_info.get('section_path', 'Document content')}")
                            print("-" * 50)
                            content = result['content']
                            print(content[:400] + "..." if len(content) > 400 else content)
                            print("-" * 50)
                    else:
                        print("❌ No results found")
                continue
            
            # Ask question
            print("\n🔄 Processing your question...")
            result = qa_system.ask_question(question, chat_history)
            
            # Print result
            print_qa_result(result)
            
            # Update chat history
            if not result.get("error"):
                chat_history.append((question, result["answer"]))
        
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    main()