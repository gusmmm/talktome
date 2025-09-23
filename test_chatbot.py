#!/usr/bin/env python3
"""
Test script to verify chatbot functionality with specific queries.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from document_loader import SemanticDocumentLoader
from database import DocumentDatabase
from qa_system import DocumentQASystem
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def main():
    print("🤖 Testing Chatbot Functionality")
    print("=" * 50)
    
    # Initialize QA system
    qa_system = DocumentQASystem(
        database_name="main_collection",
        model_name="llama3.2"
    )
    
    # Test queries
    test_queries = [
        "What are the main risk factors for mortality in burn patients?",
        "What is the recommended treatment for sepsis?",
        "Compare the findings between the two papers",
        "What are the key differences in management approaches?"
    ]
    
    print(f"📚 Database loaded with documents:")
    print(f"Total documents: {qa_system.database.get_document_count()}")
    print(f"Total chunks: {qa_system.database.get_vector_count()}")
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n🔍 Query {i}: {query}")
        print("-" * 50)
        try:
            response = qa_system.ask(query, k=5)
            print(f"💬 Response: {response.response}")
            print(f"📊 Sources used: {len(response.sources)}")
            for j, source in enumerate(response.sources[:3], 1):
                print(f"   {j}. {source.metadata.get('title', 'Unknown')} - {source.metadata.get('section', 'N/A')}")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print(f"\n✅ Chatbot testing complete!")

if __name__ == "__main__":
    main()