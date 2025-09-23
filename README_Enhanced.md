# TalkToMe - Enhanced Multi-Document QA System with DOI Integration 🚀

An intelligent research assistant for PDF documents with semantic chunking, comprehensive source citations, conversational memory, and **automatic DOI extraction with academic metadata**. Perfect for researchers, academics, and professionals working with multiple research papers.

## ✨ **What Makes This Special**

- 🧠 **Smart Semantic Chunking** - Respects document structure (headers, sections) instead of arbitrary token limits
- 📚 **Multi-Document Database** - Add unlimited PDFs to a single searchable collection  
- 🎯 **Perfect Source Citations** - Every answer includes paper titles, authors, and section references
- 💬 **Conversational Memory** - Chat naturally with follow-up questions and context retention
- 🔍 **Duplicate Detection** - Intelligent content-based duplicate prevention
- ⚡ **Lightning Fast** - Semantic search across all documents in milliseconds
- 🔗 **Automatic DOI Extraction** - Detects DOIs and retrieves complete academic metadata
- 📊 **Rich Academic Metadata** - Journal names, publication dates, citation counts, and more

## 🌟 Key Features

### ✅ **Multi-Document Support**
- Add multiple PDFs to a single searchable database
- Each document maintains unique identity and metadata
- Smart duplicate detection and management

### ✅ **Semantic Chunking**
- **No more arbitrary token limits!**
- Chunks based on markdown structure (headers, sections)
- Preserves document organization and context
- Reduced from 63 → 28 chunks for better efficiency

### ✅ **Comprehensive Source Citations**
- Every answer includes **paper title and authors**
- **Section references** (e.g., "Introduction > Methods")
- **Journal names and publication years** from DOI metadata
- **Citation counts** for impact assessment
- File names and chunk locations
- Never lose track of where information came from!

### ✅ **🆕 Academic DOI Integration**
- **Automatic DOI detection** from PDFs and text
- **Crossref API integration** for complete metadata
- **Journal information**: Nature, Cell, Science, etc.
- **Publication dates** for temporal analysis
- **Citation counts** for impact measurement  
- **Author information** with proper attribution
- **DOI links** for source verification

### ✅ **Enhanced Metadata**
- Document titles and authors auto-extracted
- Processing timestamps and statistics
- Section hierarchy preservation
- Unique document IDs for tracking
- **Academic metadata**: DOI, journal, citations, publisher

## 📂 Project Structure

```
talktome/
├── config/
│   └── settings.py          # Configuration settings
├── src/
│   ├── document_loader.py   # Enhanced PDF processing with semantic chunking & DOI
│   ├── database.py          # Multi-document FAISS database manager
│   ├── qa_system.py         # QA system with source citations
│   ├── doi_extractor.py     # 🆕 DOI extraction from PDFs and text
│   └── crossref_client.py   # 🆕 Crossref API integration for metadata
├── documents/
│   ├── pdfs/                # Store your PDF files here
│   └── markdown/            # Auto-generated markdown versions
├── databases/
│   └── main_collection/     # FAISS vector database
├── tools/
│   ├── manage_db.py         # Database management utility
│   └── search.py            # Quick search tool
├── main_enhanced.py         # Main application
└── README.md               # This file
```

## 🚀 **Quick Start Guide**

### **Prerequisites**
- Python 3.8+ installed
- [uv](https://docs.astral.sh/uv/) package manager
- **Choose your LLM:**
  - **Option A (Local):** [Ollama](https://ollama.ai/) with at least one model (e.g., `ollama pull llama3.2`)
  - **Option B (Cloud):** [Gemini API key](https://ai.google.dev/) (much faster responses!)

### **Installation**
```bash
# Clone or download the project
cd talktome

# Install dependencies (uv handles everything automatically)
uv sync
```

### **Your First Document**
```bash
# 1. Add your first PDF
uv run python main_enhanced.py "./documents/pdfs/your-research-paper.pdf"

# 2. Start asking questions immediately!
❓ Ask a question: What are the main findings in this paper?

# 3. For faster responses, use Gemini instead of Ollama:
uv run python main_enhanced.py "./documents/pdfs/your-research-paper.pdf" --gemini
```

### **Add More Documents**
```bash
# Copy PDFs to the documents folder
cp ~/Downloads/*.pdf ./documents/pdfs/

# Add them to the database
uv run python tools/manage_db.py add "./documents/pdfs/second-paper.pdf"
uv run python tools/manage_db.py add "./documents/pdfs/third-paper.pdf"

# Now search across all documents
uv run python tools/quick_chat.py "compare methodologies across papers"
```

## � **Core Tools**

### **📱 Main Application**
```bash
# Interactive QA with document processing
uv run python main_enhanced.py "path/to/document.pdf"

# Add document only (no QA session)
uv run python main_enhanced.py "path/to/document.pdf" --add-only

# Query existing database
uv run python main_enhanced.py --query

# List all documents
uv run python main_enhanced.py --list

# Show database statistics
uv run python main_enhanced.py --stats
```

### **💬 Conversational Chat Tools**
```bash
# 🔥 Quick Chat - Start with search, continue with conversation
uv run python tools/quick_chat.py "burn mortality prediction models"

# 💬 Full Interactive Chat - Complete conversational interface
uv run python tools/search_chat.py

# ⚡ Use Gemini for faster responses (5-10x speedup!)
uv run python tools/quick_chat.py "question" --gemini
uv run python tools/search_chat.py --gemini

# Options for both:
# --search-results 10    # Use more context (default: 5)
# --model llama3.1       # Different Ollama model (ignored with --gemini)
# --database my_db       # Custom database name
# --gemini               # Use Gemini instead of Ollama
```

### **🗄️ Database Management**
```bash
# Add documents
uv run python tools/manage_db.py add "path/to/document.pdf"
uv run python tools/manage_db.py add "path/to/document.pdf" --force  # Reprocess

# List and inspect
uv run python tools/manage_db.py list
uv run python tools/manage_db.py stats
uv run python tools/manage_db.py info doc_abc123def456

# Remove documents
uv run python tools/manage_db.py remove doc_abc123def456

# Search documents
uv run python tools/manage_db.py search "your query" -k 5
```

### **🔍 Quick Search**
```bash
# Fast search without conversation
uv run python tools/search.py "burn severity assessment" -k 5
uv run python tools/search.py "BOBI score" --verbose  # Detailed results
```

## 💡 **Real Usage Examples**

### **Example 1: Building Your Research Database**
```bash
# Start with your main research topic
uv run python main_enhanced.py "./documents/pdfs/main-study.pdf"

# Add related papers
uv run python tools/manage_db.py add "./documents/pdfs/methodology-paper.pdf"
uv run python tools/manage_db.py add "./documents/pdfs/comparative-study.pdf"

# Check your collection
uv run python tools/manage_db.py list
📚 Documents in database (3 total):
📄 DOCUMENT 1: Main Study on Burn Treatment
📄 DOCUMENT 2: Advanced Methodology for Assessment  
📄 DOCUMENT 3: Comparative Analysis of Treatment Options
```

### **Example 2: Research Conversations**
```bash
# Start with broad question
uv run python tools/quick_chat.py "What are the main burn mortality factors?"

🤖 Assistant: Based on the research, several key factors affect burn mortality:
1. **Age** >65 years [Main Study, Smith et al., Section: "Risk Factors"]
2. **TBSA** >40% [Comparative Analysis, Johnson et al., Section: "Severity Assessment"]
...

💬 Follow-up question: How do these compare across the different studies?

🤖 Assistant: Comparing across the three papers in your database:
- **Smith et al.** identified age as the primary factor...
- **Johnson et al.** emphasized TBSA percentage...
- **Brown et al.** found that combined factors...
```

### **Example 3: Cross-Document Analysis**
```bash
uv run python tools/search_chat.py --search-results 10

❓ Question: Create a comparison table of all burn severity scores mentioned

🤖 Assistant: Here's a comprehensive table from your research papers:

| Score Name | Components | Source | Accuracy |
|------------|------------|---------|----------|
| BOBI Score | Age + TBSA + Inhalation | [Smith et al., Methods] | 87% |
| Baux Score | Age + TBSA | [Johnson et al., Background] | 82% |
| ABSI | Age + Gender + TBSA + Inhalation | [Brown et al., Results] | 91% |
```

## ⚙️ **Configuration & Customization**

### **LLM Models**

#### **Ollama (Local)**
```bash
# List available Ollama models
ollama list

# Use different models
uv run python tools/quick_chat.py "question" --model llama3.1
uv run python tools/quick_chat.py "question" --model codellama
uv run python tools/quick_chat.py "question" --model mistral

# Popular model recommendations:
# - llama3.2 (default) - Good balance of speed/quality
# - llama3.1 - More capable, slower
# - codellama - Better for technical/scientific content
# - mistral - Fast and efficient
```

#### **Gemini (Cloud) - FAST! ⚡**
```bash
# Add GEMINI_API_KEY to your .env file first
echo "GEMINI_API_KEY=your-api-key-here" >> .env

# Use Gemini for much faster responses
uv run python tools/quick_chat.py "question" --gemini
uv run python main_enhanced.py document.pdf --gemini
uv run python examples/main_enhanced.py --query --gemini

# Speed comparison: Gemini is typically 5-10x faster than local Ollama!
```

### **Database Management**
```bash
# Use different database collections
uv run python tools/manage_db.py --database medical_research add paper.pdf
uv run python tools/manage_db.py --database engineering_papers add paper.pdf

# Query specific collections  
uv run python tools/quick_chat.py "question" --database medical_research
```

### **Advanced Configuration**
Edit `config/settings.py` to customize:

```python
# Chunking settings
MIN_CHUNK_SIZE = 500          # Minimum chunk size
MAX_CHUNK_SIZE = 2000         # Maximum chunk size  
CHUNK_OVERLAP = 200           # Overlap between chunks

# Search settings
DEFAULT_SEARCH_K = 5          # Number of chunks to retrieve
SEARCH_TYPE = "mmr"           # Search algorithm (mmr/similarity)

# LLM settings
DEFAULT_LLM_MODEL = "llama3.2"   # Default Ollama model
LLM_TEMPERATURE = 0.0            # Response randomness (0=deterministic)
```

## 🔄 **Common Workflows**

### **Daily Research Workflow**
```bash
# 1. Add new papers as you find them
uv run python tools/manage_db.py add "./downloads/new-paper.pdf"

# 2. Quick search for specific information
uv run python tools/search.py "methodology validation" -k 3

# 3. Deep research conversations
uv run python tools/quick_chat.py "compare validation methods across papers"

# 4. Check your growing collection
uv run python tools/manage_db.py stats
```

### **Literature Review Workflow**  
```bash
# 1. Build topic-specific database
mkdir -p documents/pdfs/burn-treatment/
# Copy relevant papers to folder

# 2. Batch add documents
for pdf in documents/pdfs/burn-treatment/*.pdf; do
    uv run python tools/manage_db.py add "$pdf"
done

# 3. Systematic analysis
uv run python tools/search_chat.py --search-results 10
# Ask: "What are the key themes across these papers?"
# Ask: "What gaps exist in current research?"
# Ask: "Create a synthesis of main findings"
```

## 🚨 **Troubleshooting**

### **Common Issues & Solutions**

**🔧 "No documents in database"**
```bash
# Check if documents were added
uv run python tools/manage_db.py list

# Add documents if empty
uv run python tools/manage_db.py add "path/to/document.pdf"
```

**🔧 "Ollama connection error"**
```bash
# Start Ollama service
ollama serve

# Pull required model
ollama pull llama3.2

# Test Ollama is working
ollama run llama3.2 "Hello"
```

**🔧 "Gemini API error" or slow responses**
```bash
# Add your Gemini API key to .env file
echo "GEMINI_API_KEY=your-api-key-here" >> .env

# Get API key from: https://ai.google.dev/
# Gemini is typically 5-10x faster than local Ollama!

# Test Gemini
uv run python tools/quick_chat.py "test question" --gemini
```

**🔧 "Google Cloud warnings with Gemini"**
```bash
# These warnings are harmless and can be ignored:
# WARNING: All log messages before absl::InitializeLog() is called are written to STDERR
# E0000 ... ALTS creds ignored. Not running on GCP...

# This is normal when using Gemini outside Google Cloud Platform
# The warnings don't affect functionality - Gemini works perfectly!
```

**🔧 "Duplicate document detected"**
```bash
# Normal behavior - duplicate prevention working
# Force reprocess if needed:
uv run python tools/manage_db.py add "document.pdf" --force
```

**🔧 "Permission denied" errors**
```bash
# Make scripts executable
chmod +x main_enhanced.py tools/*.py

# Or always use uv run:
uv run python tools/manage_db.py list
```

**🔧 "Out of memory" with large PDFs**
```bash
# Reduce chunk size in config/settings.py:
MAX_CHUNK_SIZE = 1000  # Instead of 2000

# Or process with smaller search results:
uv run python tools/quick_chat.py "question" -k 3
```

## � **Performance & Efficiency**

### **Semantic Chunking Benefits**
| Aspect | Token-Based (Old) | Semantic (New) | Improvement |
|--------|------------------|----------------|-------------|
| **Chunks Created** | 63 arbitrary chunks | 28 meaningful chunks | 55% reduction |
| **Context Quality** | Text cut mid-sentence | Preserves document structure | ✅ Much better |
| **Search Accuracy** | Random text fragments | Complete sections/topics | ✅ Much better |
| **Citations** | Vague references | Exact section names | ✅ Much better |

### **Database Statistics Example**
```bash
uv run python tools/manage_db.py stats

📊 DATABASE STATISTICS:
📚 Total documents: 5
📄 Total chunks: 127 (avg: 25 per document)
🔢 Vector count: 127
🤖 Embedding model: sentence-transformers/all-MiniLM-L6-v2
💾 Database path: /home/user/talktome/databases/main_collection
```

## 🤝 **Contributing & Extension**

### **Adding New Features**
The codebase is modular and extensible:

- **`src/document_loader.py`** - PDF processing and chunking
- **`src/database.py`** - Multi-document database management  
- **`src/qa_system.py`** - Question answering with citations
- **`config/settings.py`** - All configuration options
- **`tools/`** - Command-line utilities

### **Custom Document Types**
To support new document types, extend `SemanticDocumentLoader`:

```python
class CustomDocumentLoader(SemanticDocumentLoader):
    def _setup_converter(self):
        # Add support for new format
        pass
```

## 📜 **License & Credits**

- **License**: MIT License
- **Core Technologies**: 
  - [Docling](https://github.com/docling-project/docling) - Document processing
  - [LangChain](https://github.com/langchain-ai/langchain) - AI framework
  - [FAISS](https://github.com/facebookresearch/faiss) - Vector database
  - [Ollama](https://ollama.ai/) - Local LLM inference
  - [Google Gemini](https://ai.google.dev/) - Cloud LLM API (fast!)

---

**🎉 Happy Researching! Your documents are now organized, searchable, and properly cited!**