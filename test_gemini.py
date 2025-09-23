#!/usr/bin/env python3
"""
Simple test script to verify Gemini integration.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from qa_system import DocumentQASystem

def test_gemini():
    print("🔬 Testing Gemini Integration")
    print("=" * 40)
    
    try:
        # Test Ollama first
        print("1. Testing Ollama...")
        qa_ollama = DocumentQASystem(
            database_name="main_collection",
            use_gemini=False
        )
        print("   ✅ Ollama QA system initialized")
        
        # Test Gemini
        print("\n2. Testing Gemini...")
        qa_gemini = DocumentQASystem(
            database_name="main_collection", 
            use_gemini=True
        )
        print("   ✅ Gemini QA system initialized")
        
        # Quick test query with Gemini
        print("\n3. Testing Gemini query...")
        test_question = "What are the main risk factors for mortality in burn patients?"
        result = qa_gemini.ask_question(test_question)
        
        if result.get('error'):
            print(f"   ❌ Error: {result['error']}")
        else:
            answer = result.get('answer', 'No answer')
            sources = result.get('sources', [])
            print(f"   ✅ Got answer: {answer[:100]}...")
            print(f"   ✅ Sources: {len(sources)} documents")
        
        print("\n🎉 Gemini integration test complete!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_gemini()