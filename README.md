# TalkToMe - AI Document QA System 🚀

Transform your PDF research papers into an intelligent, conversational assistant! TalkToMe uses advanced AI to help you quickly extract insights from academic documents.

## ✨ **Key Features**

- **📚 Multi-Document Support** - Process multiple research papers simultaneously
- **🔍 DOI Extraction & Metadata** - Automatic academic metadata enhancement via Crossref
- **💬 Smart Citations** - All answers include proper source citations
- **⚡ Dual LLM Support** - Choose between local Ollama or cloud Gemini (5-10x faster!)
- **🎯 Semantic Search** - Find relevant information across all your documents
- **📊 Enhanced Bibliography** - Export citations in BibTeX, RIS, and standard formats

## 🚀 **Quick Start**

### **Prerequisites**
- Python 3.8+
- [uv](https://docs.astral.sh/uv/) package manager
- **Choose your LLM:**
  - **Local:** [Ollama](https://ollama.ai/) with `llama3.2` model
  - **Cloud:** [Gemini API key](https://ai.google.dev/) (much faster!)

### **Installation**
```bash
# Clone and install
cd talktome
uv sync
```

### **Your First Document**
```bash
# 1. Add a PDF document
uv run python examples/main_enhanced.py "./documents/pdfs/research-paper.pdf"

# 2. Start asking questions!
❓ Ask a question: What are the main findings of this study?

# 3. For faster responses, use Gemini:
# First add your API key to .env file
echo "GEMINI_API_KEY=your-api-key-here" >> .env

# Then use --gemini flag
uv run python examples/main_enhanced.py "./documents/pdfs/research-paper.pdf" --gemini
```

## 💡 **Quick Commands**

```bash
# Chat with existing documents
uv run python tools/quick_chat.py "your question"
uv run python tools/quick_chat.py "your question" --gemini  # Faster!

# Interactive chat session  
uv run python tools/search_chat.py
uv run python tools/search_chat.py --gemini  # 5-10x speed boost

# Manage your document database
uv run python tools/manage_db.py add "document.pdf"
uv run python tools/manage_db.py list
uv run python tools/manage_db.py stats
```

## 🎯 **Why TalkToMe?**

- **Academic-Ready**: Built for researchers with DOI extraction and proper citations
- **Speed Options**: Local privacy with Ollama OR cloud speed with Gemini  
- **Multi-Document**: Handle entire literature reviews in one system
- **Source Traceability**: Every answer shows exactly where information came from
- **Professional Output**: Export bibliography in standard academic formats

## 📚 **Full Documentation**

For complete features, advanced usage, and technical details:
- **📖 [Enhanced README](README_Enhanced.md)** - Complete feature documentation
- **⚡ [Quick Reference](docs/QUICK_REFERENCE.md)** - Commands and troubleshooting
- **🔧 [Technical Docs](docs/TECHNICAL_DOCS.md)** - Implementation details

## 🆚 **Ollama vs Gemini**

| Feature | Ollama (Local) | Gemini (Cloud) |
|---------|---------------|----------------|
| **Speed** | 2-5 minutes per query | 10-30 seconds per query |
| **Privacy** | 100% local | Sent to Google API |
| **Cost** | Free (uses your CPU) | Pay per API call |
| **Quality** | Good | Excellent |
| **Setup** | Requires model download | Just API key |

**💡 Recommendation**: Start with Gemini for speed, switch to Ollama if privacy is critical.

## 🏁 **Get Started Now!**

```bash
# Quick test with Gemini (fastest way to try it)
echo "GEMINI_API_KEY=your-key" >> .env
uv run python tools/quick_chat.py "What is machine learning?" --gemini
```

**Happy Researching! 🎉**

---

*Built with ❤️ for researchers who want their documents to be as smart as they are.*
