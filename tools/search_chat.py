#!/usr/bin/env python3
"""
Conversational chatbot using search results as context.
Combines search functionality with chat memory.
"""

import sys
import argparse
import os
from pathlib import Path
from typing import List, Dict, Optional, Any

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
# Add root to path for config
sys.path.insert(0, str(Path(__file__).parent.parent))

from langchain_ollama import ChatOllama
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage

from database import DocumentDatabase
from config.settings import config


class SearchBasedChatbot:
    """Chatbot that uses search results as context with conversation memory."""
    
    def __init__(self, database_name: Optional[str] = None, llm_model: Optional[str] = None, use_gemini: bool = False):
        # Initialize database
        self.database = DocumentDatabase(database_name)
        
        # Initialize LLM
        self.use_gemini = use_gemini
        llm_model = llm_model or config.DEFAULT_LLM_MODEL
        
        if use_gemini:
            print(f"🤖 Initializing Gemini model: gemini-2.0-flash-exp")
            self._init_gemini_llm()
        else:
            print(f"🤖 Initializing Ollama model: {llm_model}")
            self._init_ollama_llm(llm_model)
        
        # Create context-aware prompt
        self.prompt_template = self._create_context_prompt()
        
        # Chat memory
        self.conversation_history: List[Dict[str, Any]] = []
    
    def _init_ollama_llm(self, llm_model: str):
        """Initialize Ollama LLM."""
        self.llm = ChatOllama(
            model=llm_model,
            temperature=config.LLM_TEMPERATURE,
        )
    
    def _init_gemini_llm(self):
        """Initialize Gemini LLM."""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required for Gemini")
        
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            temperature=config.LLM_TEMPERATURE,
            google_api_key=api_key
        )
        
    def _create_context_prompt(self) -> PromptTemplate:
        """Create prompt template that uses search context."""
        
        template = """You are a helpful research assistant with access to academic papers and documents.

CONTEXT DOCUMENTS:
{context}

CONVERSATION HISTORY:
{chat_history}

USER QUESTION: {question}

Instructions:
1. Use the provided context documents to answer the user's question
2. Always cite sources using [Title, Authors] format for each claim
3. Reference specific sections when available: [Title, Section: "Section Name"]
4. Consider the conversation history to provide contextual responses
5. If the context doesn't contain relevant information, say so clearly
6. Be conversational but accurate - this is an ongoing discussion

Response:"""

        return PromptTemplate(
            input_variables=["context", "chat_history", "question"],
            template=template
        )
    
    def search_and_format_context(self, query: str, k: int = 5) -> str:
        """Search documents and format results as context."""
        results = self.database.search_with_sources(query, k)
        
        if not results:
            return "No relevant documents found."
        
        context_parts = []
        for i, result in enumerate(results, 1):
            source_info = result['source_info']
            
            context_part = f"""
DOCUMENT {i}:
Title: {source_info['title']}
Authors: {', '.join(source_info['authors'])}
Section: {source_info.get('section_path', 'Document content')}
File: {source_info['file_name']}

Content:
{result['content']}
---
"""
            context_parts.append(context_part)
        
        return "\n".join(context_parts)
    
    def format_chat_history(self) -> str:
        """Format conversation history for prompt."""
        if not self.conversation_history:
            return "No previous conversation."
        
        history_parts = []
        for exchange in self.conversation_history[-5:]:  # Last 5 exchanges
            history_parts.append(f"Human: {exchange['question']}")
            history_parts.append(f"Assistant: {exchange['answer']}")
        
        return "\n".join(history_parts)
    
    def chat(self, question: str, search_k: int = 5) -> Dict[str, Any]:
        """Process a chat message with search context."""
        print(f"🔍 Searching for relevant context...")
        
        # Search for relevant context
        context = self.search_and_format_context(question, search_k)
        
        # Format chat history
        chat_history = self.format_chat_history()
        
        # Create prompt
        prompt = self.prompt_template.format(
            context=context,
            chat_history=chat_history,
            question=question
        )
        
        print(f"🤖 Generating response...")
        
        try:
            # Get response from LLM
            response = self.llm.invoke(prompt)
            answer = response.content if hasattr(response, 'content') else str(response)
            
            # Add to conversation history
            self.conversation_history.append({
                "question": question,
                "answer": answer,
                "context_chunks": len(context.split("DOCUMENT")) - 1 if context != "No relevant documents found." else 0
            })
            
            return {
                "answer": answer,
                "context_chunks": len(context.split("DOCUMENT")) - 1 if context != "No relevant documents found." else 0,
                "success": True
            }
            
        except Exception as e:
            return {
                "answer": f"❌ Error generating response: {str(e)}",
                "context_chunks": 0,
                "success": False,
                "error": str(e)
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get chatbot statistics."""
        db_stats = self.database.get_stats()
        return {
            "database_docs": db_stats['total_documents'],
            "database_chunks": db_stats['total_chunks'],
            "conversation_exchanges": len(self.conversation_history),
            "database_name": db_stats['database_name']
        }


def main():
    parser = argparse.ArgumentParser(
        description="Conversational chatbot using document search as context",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                                    # Start interactive chat
  %(prog)s --database my_collection          # Use specific database
  %(prog)s --model llama3.1                  # Use different LLM model
  %(prog)s --search-results 10               # Use more search results
        """
    )
    
    parser.add_argument(
        "--database", 
        help="Database name to use (default: main_collection)"
    )
    
    parser.add_argument(
        "--model", 
        help="LLM model to use (default: llama3.2)"
    )
    
    parser.add_argument(
        "--search-results", "-k",
        type=int,
        default=5,
        help="Number of search results to use as context (default: 5)"
    )
    
    parser.add_argument(
        "--gemini",
        action="store_true",
        help="Use Gemini (cloud) instead of Ollama (local)"
    )
    
    args = parser.parse_args()
    
    print("🚀 Initializing Search-Based Chatbot...")
    
    # Initialize chatbot
    try:
        chatbot = SearchBasedChatbot(
            database_name=args.database,
            llm_model=args.model,
            use_gemini=args.gemini
        )
    except Exception as e:
        print(f"❌ Error initializing chatbot: {e}")
        return
    
    # Check if database has documents
    stats = chatbot.get_stats()
    if stats['database_docs'] == 0:
        print("❌ No documents in database. Add documents first using:")
        print("   uv run python main_enhanced.py your_document.pdf")
        return
    
    print(f"✅ Chatbot ready!")
    print(f"📚 Database: {stats['database_docs']} documents, {stats['database_chunks']} chunks")
    print(f"🔍 Search results per query: {args.search_results}")
    
    print("\n" + "="*80)
    print("💬 CONVERSATIONAL DOCUMENT CHAT")
    print("="*80)
    print("Each question will search your documents and use results as context.")
    print("The conversation has memory - refer to previous answers!")
    print("\n💡 Commands:")
    print("   • Ask any question about your documents")
    print("   • Type 'stats' to see chatbot statistics")
    print("   • Type 'history' to see conversation history")
    print("   • Type 'clear' to clear conversation memory")
    print("   • Type 'quit' to exit")
    print("="*80)
    
    # Interactive chat loop
    while True:
        try:
            question = input(f"\n💬 You: ").strip()
            
            if not question:
                continue
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if question.lower() == 'stats':
                show_stats(chatbot)
                continue
            
            if question.lower() == 'history':
                show_history(chatbot)
                continue
            
            if question.lower() == 'clear':
                chatbot.conversation_history = []
                print("🗑️  Conversation history cleared!")
                continue
            
            # Process chat message
            result = chatbot.chat(question, args.search_results)
            
            if result['success']:
                print(f"\n🤖 Assistant (using {result['context_chunks']} document chunks):")
                print("-" * 60)
                print(result['answer'])
                print("-" * 60)
            else:
                print(f"\n❌ Error: {result['answer']}")
        
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")


def show_stats(chatbot: SearchBasedChatbot):
    """Show chatbot statistics."""
    stats = chatbot.get_stats()
    
    print("\n📊 CHATBOT STATISTICS:")
    print("="*50)
    print(f"📚 Database documents: {stats['database_docs']}")
    print(f"📄 Database chunks: {stats['database_chunks']}")
    print(f"💬 Conversation exchanges: {stats['conversation_exchanges']}")
    print(f"🏷️  Database name: {stats['database_name']}")


def show_history(chatbot: SearchBasedChatbot):
    """Show conversation history."""
    if not chatbot.conversation_history:
        print("\n📭 No conversation history yet")
        return
    
    print(f"\n💬 CONVERSATION HISTORY ({len(chatbot.conversation_history)} exchanges):")
    print("="*80)
    
    for i, exchange in enumerate(chatbot.conversation_history, 1):
        print(f"\n🔄 EXCHANGE {i}:")
        print(f"👤 You: {exchange['question']}")
        print(f"🤖 Assistant (used {exchange['context_chunks']} chunks):")
        # Show first 200 chars of answer
        answer = exchange['answer']
        if len(answer) > 200:
            print(f"   {answer[:200]}...")
        else:
            print(f"   {answer}")
        print("-" * 40)


if __name__ == "__main__":
    main()