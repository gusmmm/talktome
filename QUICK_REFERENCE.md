# TalkToMe - Quick Reference Card

## 🚀 **Most Common Commands**

```bash
# 1. ADD DOCUMENTS TO DATABASE
uv run python tools/manage_db.py add "./documents/pdfs/paper.pdf"

# 2. CHAT WITH YOUR DOCUMENTS  
uv run python tools/quick_chat.py "your research question"

# 3. SEARCH DOCUMENTS QUICKLY
uv run python tools/search.py "search terms" -k 5

# 4. LIST ALL DOCUMENTS
uv run python tools/manage_db.py list

# 5. INTERACTIVE CHAT WITH MEMORY
uv run python tools/search_chat.py
```

## 📁 **File Organization**

```
documents/pdfs/          ← Put your PDF files here
databases/               ← Vector database storage  
documents/markdown/      ← Auto-generated markdown files
tools/                   ← All command-line tools
config/settings.py       ← Configuration options
```

## 💬 **Chat Tools Comparison**

| Tool | Best For | Features |
|------|----------|----------|
| `quick_chat.py` | Start with specific topic | Search → Chat → Follow-ups |
| `search_chat.py` | Full conversation | Interactive memory + commands |
| `main_enhanced.py` | Complete workflow | Document management + QA |

## 🔧 **Common Options**

```bash
# Use more search context
--search-results 10

# Different LLM model  
--model llama3.1

# Custom database
--database my_collection

# Force reprocess
--force

# Verbose output
--verbose
```

## 🚨 **Quick Troubleshooting**

| Problem | Solution |
|---------|----------|
| "No documents" | `uv run python tools/manage_db.py add "file.pdf"` |
| "Ollama error" | `ollama serve` then `ollama pull llama3.2` |
| "Permission denied" | `chmod +x tools/*.py` |
| "Duplicate detected" | Add `--force` flag or it's working correctly |

## 📊 **System Status Check**

```bash
# Check your database
uv run python tools/manage_db.py stats

# Test Ollama
ollama list
ollama run llama3.2 "test"

# Check files
ls documents/pdfs/
ls databases/
```

---
**💡 For full documentation see `README_Enhanced.md` and `TECHNICAL_DOCS.md`**