#!/usr/bin/env python3
"""
Script to inspect the contents of a FAISS database created by the main.py script.
"""

import os
import sys
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


def inspect_faiss_database(index_path: str):
    """Inspect and display contents of a FAISS database."""
    
    if not os.path.exists(index_path):
        print(f"❌ Error: FAISS index not found at {index_path}")
        return
    
    print(f"🔍 Inspecting FAISS database at: {index_path}")
    
    # Initialize the same embedding model used to create the index
    print("🔤 Loading embedding model...")
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    
    # Load the FAISS index
    print("📦 Loading FAISS index...")
    try:
        vectorstore = FAISS.load_local(
            index_path, embeddings, allow_dangerous_deserialization=True
        )
        print("✅ FAISS index loaded successfully!")
    except Exception as e:
        print(f"❌ Error loading FAISS index: {e}")
        return
    
    # Get basic information about the index
    print("\n" + "="*60)
    print("📊 DATABASE STATISTICS")
    print("="*60)
    
    # Get the underlying index
    faiss_index = vectorstore.index
    print(f"📈 Number of vectors: {faiss_index.ntotal}")
    print(f"📏 Vector dimension: {faiss_index.d}")
    
    # Try to get some sample documents
    print("\n" + "="*60)
    print("📄 SAMPLE DOCUMENTS")
    print("="*60)
    
    try:
        # Perform a similarity search with a generic query to get some documents
        sample_docs = vectorstore.similarity_search("", k=5)  # Empty query to get any docs
        
        if not sample_docs:
            # Try with a more specific query
            sample_docs = vectorstore.similarity_search("burn", k=5)
            
        if not sample_docs:
            # Try another approach - get all documents if possible
            print("🔄 Trying alternative method to retrieve documents...")
            # This might not work with all FAISS implementations
            sample_docs = vectorstore.similarity_search("the", k=10)
        
        if sample_docs:
            print(f"📋 Found {len(sample_docs)} sample documents:")
            for i, doc in enumerate(sample_docs, 1):
                print(f"\n📝 DOCUMENT {i}:")
                print("-" * 50)
                print(f"Content (first 500 chars): {doc.page_content[:500]}...")
                if doc.metadata:
                    print(f"Metadata: {doc.metadata}")
                print("-" * 50)
        else:
            print("❌ No documents found in the index")
            
    except Exception as e:
        print(f"❌ Error retrieving sample documents: {e}")
    
    # Try to get all documents using docstore if available
    print("\n" + "="*60)
    print("🗂️ DOCUMENT STORE INFORMATION")
    print("="*60)
    
    try:
        if hasattr(vectorstore, 'docstore') and vectorstore.docstore:
            docstore = vectorstore.docstore
            print(f"📚 Document store type: {type(docstore).__name__}")
            
            # Try to get document IDs
            if hasattr(docstore, '_dict') and docstore._dict:
                doc_ids = list(docstore._dict.keys())
                print(f"🔑 Number of document IDs: {len(doc_ids)}")
                print(f"📋 First 5 document IDs: {doc_ids[:5]}")
                
                # Show some actual documents
                print(f"\n📄 FIRST 3 FULL DOCUMENTS:")
                for i, doc_id in enumerate(doc_ids[:3]):
                    doc = docstore._dict[doc_id]
                    print(f"\n📝 DOCUMENT {i+1} (ID: {doc_id}):")
                    print("-" * 60)
                    print(f"Content: {doc.page_content}")
                    if doc.metadata:
                        print(f"Metadata: {doc.metadata}")
                    print("-" * 60)
        else:
            print("📝 Document store not accessible or empty")
            
    except Exception as e:
        print(f"❌ Error accessing document store: {e}")
    
    # Try to search for specific terms related to the PDF
    print("\n" + "="*60)
    print("🔍 CONTENT SEARCH EXAMPLES")
    print("="*60)
    
    search_terms = ["burn", "mortality", "patient", "prediction", "model"]
    
    for term in search_terms:
        try:
            results = vectorstore.similarity_search(term, k=2)
            if results:
                print(f"\n🔍 Search for '{term}' found {len(results)} results:")
                for j, result in enumerate(results):
                    print(f"   Result {j+1}: {result.page_content[:200]}...")
            else:
                print(f"\n🔍 No results found for '{term}'")
        except Exception as e:
            print(f"❌ Error searching for '{term}': {e}")


def main():
    if len(sys.argv) != 2:
        print("Usage: python inspect_faiss.py <path_to_faiss_index>")
        print("Example: python inspect_faiss.py './files/PREDICTING MORTALITY IN BURN PATIENTS.pdf_faiss_index'")
        return
    
    index_path = sys.argv[1]
    inspect_faiss_database(index_path)


if __name__ == "__main__":
    main()