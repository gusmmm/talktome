#!/usr/bin/env python3
"""
Quick search-to-chat utility - search and immediately chat about results.
"""

import sys
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
# Add tools to path for SearchBasedChatbot
sys.path.insert(0, str(Path(__file__).parent))

from qa_system import DocumentQASystem
from search_chat import SearchBasedChatbot


def main():
    parser = argparse.ArgumentParser(
        description="Quick search and chat - get context from search, then ask questions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "burn mortality factors"           # Search and start chat
  %(prog)s "BOBI score" -k 10                # Search with more results
        """
    )
    
    parser.add_argument(
        "initial_search", 
        help="Initial search query to get context"
    )
    
    parser.add_argument(
        "-k", "--results",
        type=int,
        default=5,
        help="Number of search results for context (default: 5)"
    )
    
    parser.add_argument(
        "--database", 
        help="Database name to use"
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
    
    print(f"🔍 Initial search: '{args.initial_search}'")
    
    # Initialize QA system
    print("🚀 Initializing chatbot...")
    qa_system = DocumentQASystem(
        database_name=args.database,
        llm_model=args.model,
        use_gemini=args.gemini
    )
    
    # Perform initial search and chat
    print(f"\n🤖 Processing initial search...")
    result = chatbot.chat(args.initial_search, args.results)
    
    if result['success']:
        print(f"\n🔍 Found context from {result['context_chunks']} document chunks")
        print("="*80)
        print(f"Initial Question: {args.initial_search}")
        print("="*80)
        print(result['answer'])
        print("="*80)
    else:
        print(f"❌ Error: {result['answer']}")
        return
    
    # Continue with interactive chat
    print(f"\n💡 Continue the conversation! The context is loaded.")
    print("Type 'quit' to exit, 'clear' to reset memory.")
    
    while True:
        try:
            question = input(f"\n💬 Follow-up question: ").strip()
            
            if not question:
                continue
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if question.lower() == 'clear':
                chatbot.conversation_history = []
                print("🗑️  Memory cleared!")
                continue
            
            # Process follow-up
            result = chatbot.chat(question, args.results)
            
            if result['success']:
                print(f"\n🤖 Assistant (using {result['context_chunks']} chunks):")
                print("-"*60)
                print(result['answer'])
                print("-"*60)
            else:
                print(f"❌ Error: {result['answer']}")
        
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break


if __name__ == "__main__":
    main()