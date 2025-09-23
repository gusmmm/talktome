#!/usr/bin/env python3
"""
Simple test to manually verify chatbot with a single query.
"""

import subprocess
import sys
import time

def test_single_query():
    print("🤖 Testing Single Query via Chatbot")
    print("=" * 50)
    
    # Test query
    query = "What are the main risk factors for mortality in burn patients?"
    
    print(f"🔍 Testing query: {query}")
    
    # Use expect-like approach to send input to the chatbot
    cmd = [
        "bash", "-c", 
        f'echo "{query}" | PYTHONPATH=/home/gusmmm/Desktop/talktome uv run python examples/main_enhanced.py --query --database main_collection'
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        print("📤 Command output:")
        print(result.stdout)
        
        if result.stderr:
            print("⚠️ Stderr:")
            print(result.stderr)
            
    except subprocess.TimeoutExpired:
        print("⏰ Command timed out")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_single_query()