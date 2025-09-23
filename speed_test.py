#!/usr/bin/env python3
"""
Speed comparison between Ollama and Gemini for the same query.
"""

import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from qa_system import DocumentQASystem

def speed_test():
    print("⚡ Ollama vs Gemini Speed Comparison")
    print("=" * 50)
    
    test_question = "What are the main risk factors for mortality in burn patients?"
    
    # Test Ollama
    print("1. Testing Ollama...")
    ollama_start = time.time()
    qa_ollama = DocumentQASystem(
        database_name="main_collection",
        use_gemini=False
    )
    print(f"   🔄 Processing with Ollama...")
    result = qa_ollama.ask_question(test_question)
    ollama_time = time.time() - ollama_start
    ollama_answer = result.get('answer', '')[:200] + "..." if len(result.get('answer', '')) > 200 else result.get('answer', '')
    
    print(f"   ✅ Ollama completed in {ollama_time:.2f} seconds")
    print(f"   💬 Answer: {ollama_answer}")
    
    # Test Gemini
    print(f"\n2. Testing Gemini...")
    gemini_start = time.time()
    qa_gemini = DocumentQASystem(
        database_name="main_collection", 
        use_gemini=True
    )
    print(f"   🔄 Processing with Gemini...")
    result = qa_gemini.ask_question(test_question)
    gemini_time = time.time() - gemini_start
    gemini_answer = result.get('answer', '')[:200] + "..." if len(result.get('answer', '')) > 200 else result.get('answer', '')
    
    print(f"   ✅ Gemini completed in {gemini_time:.2f} seconds")
    print(f"   💬 Answer: {gemini_answer}")
    
    # Compare speeds
    print(f"\n📊 Speed Comparison:")
    print(f"   Ollama: {ollama_time:.2f} seconds")
    print(f"   Gemini: {gemini_time:.2f} seconds")
    
    if gemini_time < ollama_time:
        speedup = ollama_time / gemini_time
        print(f"   🚀 Gemini is {speedup:.1f}x FASTER than Ollama!")
    else:
        slowdown = gemini_time / ollama_time
        print(f"   🐌 Gemini is {slowdown:.1f}x slower than Ollama")

if __name__ == "__main__":
    speed_test()