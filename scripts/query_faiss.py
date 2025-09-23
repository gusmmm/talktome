#!/usr/bin/env python3
"""
Simple query tool for FAISS database - allows you to search and explore content interactively.
"""

import os
import sys
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


def query_faiss_database(index_path: str):
    """Interactive query tool for FAISS database."""
    
    if not os.path.exists(index_path):
        print(f"❌ Error: FAISS index not found at {index_path}")
        return
    
    print(f"🔍 Loading FAISS database from: {index_path}")
    
    # Initialize the same embedding model used to create the index
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    
    # Load the FAISS index
    try:
        vectorstore = FAISS.load_local(
            index_path, embeddings, allow_dangerous_deserialization=True
        )
        print("✅ FAISS index loaded successfully!")
    except Exception as e:
        print(f"❌ Error loading FAISS index: {e}")
        return
    
    print(f"📊 Database contains {vectorstore.index.ntotal} document chunks")
    print("\n🔍 Interactive Query Mode")
    print("Type your search queries, or 'quit' to exit")
    print("Examples: 'burn severity', 'mortality prediction', 'BOBI score', etc.")
    print("-" * 60)
    
    while True:
        query = input("\n🔎 Enter your search query: ").strip()
        
        if query.lower() in ['quit', 'exit', 'q']:
            print("👋 Goodbye!")
            break
            
        if not query:
            print("❌ Please enter a search query")
            continue
            
        try:
            # Perform similarity search
            results = vectorstore.similarity_search(query, k=5)
            
            if results:
                print(f"\n📋 Found {len(results)} relevant documents:")
                print("=" * 80)
                
                for i, doc in enumerate(results, 1):
                    print(f"\n📝 RESULT {i}:")
                    print("-" * 50)
                    print(doc.page_content)
                    print("-" * 50)
                    
            else:
                print(f"❌ No results found for '{query}'")
                print("💡 Try different terms like: 'burn', 'mortality', 'age', 'TBSA', etc.")
                
        except Exception as e:
            print(f"❌ Error searching: {e}")
    

def main():
    if len(sys.argv) != 2:
        print("Usage: python query_faiss.py <path_to_faiss_index>")
        print("Example: python query_faiss.py './files/PREDICTING MORTALITY IN BURN PATIENTS.pdf_faiss_index'")
        return
    
    index_path = sys.argv[1]
    query_faiss_database(index_path)


if __name__ == "__main__":
    main()