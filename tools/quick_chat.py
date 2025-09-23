#!/usr/bin/env python3
"""
Quick chat tool with initial search and optional follow-up conversation.
Combines search results with conversational AI for context-aware responses.
"""

# Suppress Google/gRPC warnings before any imports
import os
os.environ['GRPC_VERBOSITY'] = 'ERROR'
os.environ['GLOG_minloglevel'] = '2'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import sys
import argparse
from pathlib import Path
from textwrap import fill, indent

try:
    from colorama import init, Fore, Back, Style
    init()  # Initialize colorama
    COLORS_AVAILABLE = True
except ImportError:
    # Fallback if colorama not available
    class MockColor:
        def __getattr__(self, name):
            return ''
    Fore = Back = Style = MockColor()
    COLORS_AVAILABLE = False

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
# Add root to path for config
sys.path.insert(0, str(Path(__file__).parent.parent))
# Add tools to path for SearchBasedChatbot
sys.path.insert(0, str(Path(__file__).parent))

from qa_system import DocumentQASystem


def print_header(title, width=80):
    """Print a beautiful header."""
    print(f"\n{Fore.CYAN}{Style.BRIGHT}{'='*width}{Style.RESET_ALL}")
    centered_title = title.center(width)
    print(f"{Fore.CYAN}{Style.BRIGHT}{centered_title}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{Style.BRIGHT}{'='*width}{Style.RESET_ALL}\n")


def print_section(title, icon="📋"):
    """Print a section header."""
    print(f"\n{Fore.YELLOW}{Style.BRIGHT}{icon} {title}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}{'-' * (len(title) + 4)}{Style.RESET_ALL}")


def print_answer(answer, width=80):
    """Print the answer with proper formatting and word wrapping."""
    print(f"\n{Fore.GREEN}{Style.BRIGHT}🤖 ANSWER:{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{'─' * 60}{Style.RESET_ALL}")
    
    # Format answer with proper line breaks and indentation
    paragraphs = answer.split('\n\n')
    for paragraph in paragraphs:
        if paragraph.strip():
            # Handle bullet points
            if paragraph.strip().startswith('*'):
                lines = paragraph.split('\n')
                for line in lines:
                    if line.strip().startswith('*'):
                        wrapped = fill(line.strip(), width=width-4, subsequent_indent='  ')
                        print(f"  {Fore.WHITE}{wrapped}{Style.RESET_ALL}")
                    else:
                        wrapped = fill(line.strip(), width=width-4, initial_indent='  ', subsequent_indent='    ')
                        print(f"  {Fore.WHITE}{wrapped}{Style.RESET_ALL}")
            else:
                # Regular paragraph
                wrapped = fill(paragraph.strip(), width=width-2)
                print(f"{Fore.WHITE}{wrapped}{Style.RESET_ALL}")
            print()  # Add space between paragraphs
    
    print(f"{Fore.GREEN}{'─' * 60}{Style.RESET_ALL}")


def print_status(message, status_type="info"):
    """Print status messages with appropriate colors."""
    icons = {
        "info": "ℹ️",
        "success": "✅",
        "warning": "⚠️",
        "error": "❌",
        "processing": "⚡"
    }
    colors = {
        "info": Fore.BLUE,
        "success": Fore.GREEN,
        "warning": Fore.YELLOW,
        "error": Fore.RED,
        "processing": Fore.MAGENTA
    }
    
    icon = icons.get(status_type, "ℹ️")
    color = colors.get(status_type, Fore.WHITE)
    print(f"{color}{icon} {message}{Style.RESET_ALL}")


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
    
    parser.add_argument(
        "--one-shot",
        action="store_true",
        help="Exit after first answer (no interactive chat)"
    )
    
    args = parser.parse_args()
    
    print_header("TalkToMe - Quick Research Chat")
    print_status(f"🔍 Searching for: '{args.initial_search}'", "info")
    
    # Initialize QA system
    print_status("🚀 Initializing intelligent research assistant...", "processing")
    qa_system = DocumentQASystem(
        database_name=args.database,
        llm_model=args.model,
        use_gemini=args.gemini
    )
    
    
    # Perform initial search and chat
    print_status("🔍 Searching knowledge base...", "processing")
    print_status("🤖 Generating intelligent response...", "processing")
    
    result = qa_system.ask_question(args.initial_search, k=args.results)
    
    if not result.get('error'):
        sources = result.get('sources', [])
        answer = result.get('answer', 'No answer available')
        response_time = result.get('response_time', 0)
        
        print_status(f"Found context from {len(sources)} document chunks", "success")
        print_header(f"Research Question: {args.initial_search}")
        print_answer(answer)
        
        print_section("📚 Source Information", "📚")
        print(f"{Fore.CYAN}• Response time: {response_time:.2f} seconds{Style.RESET_ALL}")
        print(f"{Fore.CYAN}• Context chunks used: {len(sources)}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}• LLM: {'Gemini 2.5 Flash ⚡' if args.gemini else 'Ollama (Local) 🏠'}{Style.RESET_ALL}")
    else:
        print_status(f"Error: {result['error']}", "error")
        return

    # Continue with interactive chat (unless one-shot mode)
    if args.one_shot:
        print_status("✅ Research complete!", "success")
        print(f"\n{Fore.CYAN}{Style.BRIGHT}💡 Tip: Remove --one-shot flag for interactive follow-up questions!{Style.RESET_ALL}\n")
        return
    
    print_section("💬 Interactive Mode", "�")
    print(f"{Fore.YELLOW}Continue the conversation with follow-up questions!{Style.RESET_ALL}")
    print(f"{Fore.CYAN}Commands: 'quit' to exit, 'clear' to reset memory{Style.RESET_ALL}\n")
    
    chat_history = []
    
    while True:
        try:
            question = input(f"\n{Fore.BLUE}💬 Your question: {Style.RESET_ALL}").strip()
            
            if not question:
                continue
            
            if question.lower() in ['quit', 'exit', 'q']:
                print(f"\n{Fore.GREEN}{Style.BRIGHT}👋 Thank you for using TalkToMe! Happy researching!{Style.RESET_ALL}\n")
                break
            
            if question.lower() == 'clear':
                chat_history = []
                print_status("🗑️ Conversation memory cleared!", "success")
                continue

            # Process follow-up
            print_status("🤖 Thinking...", "processing")
            result = qa_system.ask_question(question, chat_history=chat_history, k=args.results)
            
            if not result.get('error'):
                sources = result.get('sources', [])
                answer = result.get('answer', 'No answer available')
                response_time = result.get('response_time', 0)
                
                print(f"\n{Fore.GREEN}{Style.BRIGHT}🤖 Assistant Response:{Style.RESET_ALL}")
                print(f"{Fore.GREEN}{'─' * 40}{Style.RESET_ALL}")
                
                # Format answer with proper wrapping
                wrapped_answer = fill(answer, width=78)
                print(f"{Fore.WHITE}{wrapped_answer}{Style.RESET_ALL}")
                
                print(f"{Fore.GREEN}{'─' * 40}{Style.RESET_ALL}")
                print(f"{Fore.CYAN}⚡ {response_time:.2f}s | 📄 {len(sources)} sources{Style.RESET_ALL}")
                
                # Add to chat history
                chat_history.append({"question": question, "answer": answer})
            else:
                print_status(f"Error: {result['error']}", "error")
        
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}\n👋 Interrupted by user. Goodbye!{Style.RESET_ALL}")
            break
        except Exception as e:
            print_status(f"Unexpected error: {e}", "error")


if __name__ == "__main__":
    main()