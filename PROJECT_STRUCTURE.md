# TalkToMe - Organized Project Structure 📁

## 📂 **New Project Organization**

The TalkToMe project has been reorganized for better maintainability, modularity, and development experience.

```
talktome/
├── README.md                    # Main project documentation
├── README_Enhanced.md           # Detailed user guide  
├── setup.py                     # Package setup configuration
├── pyproject.toml              # Modern Python project config
├── uv.lock                     # Dependency lock file
├── .python-version             # Python version specification
├── .gitignore                  # Git ignore rules
│
├── src/                        # 🎯 Core source code
│   ├── __init__.py            # Package initialization
│   ├── enhanced_processor.py  # Main integration layer
│   ├── bibliography_manager.py # Bibliography & citation management
│   ├── doi_extractor.py      # DOI extraction from PDFs
│   ├── crossref_client.py    # Crossref API integration
│   ├── document_loader.py    # Enhanced PDF processing
│   ├── database.py           # FAISS vector database
│   └── qa_system.py          # Question-answering system
│
├── tests/                      # 🧪 Test suite
│   ├── __init__.py            # Test package setup
│   ├── test_doi_extraction.py # DOI extraction tests
│   ├── test_bibliography.py   # Bibliography management tests
│   ├── test_complete_integration.py # Full system tests
│   ├── demo_doi_pipeline.py   # DOI pipeline demo
│   └── test_doi_simple.py     # Simple DOI tests
│
├── docs/                       # 📚 Documentation
│   ├── DOI_IMPLEMENTATION_COMPLETE.md
│   ├── BIBLIOGRAPHY_IMPLEMENTATION_COMPLETE.md
│   ├── TECHNICAL_DOCS.md
│   ├── TODO_Phase2.md
│   └── QUICK_REFERENCE.md
│
├── examples/                   # 📖 Usage examples
│   ├── main.py                # Basic usage example
│   └── main_enhanced.py       # Enhanced features demo
│
├── tools/                      # 🔧 Command-line utilities
│   ├── manage_db.py           # Database management
│   ├── search_chat.py         # Interactive chat
│   ├── quick_chat.py          # Quick search & chat
│   └── search.py              # Document search
│
├── scripts/                    # 🛠️ Utility scripts
│   ├── extract_markdown.py    # Markdown extraction
│   ├── inspect_faiss.py       # Database inspection
│   └── query_faiss.py         # Direct FAISS queries
│
├── config/                     # ⚙️ Configuration
│   └── settings.py            # System settings
│
├── documents/                  # 📄 Document storage
│   ├── pdfs/                  # Source PDF files
│   └── markdown/              # Converted markdown
│
├── databases/                  # 🗄️ Vector databases
│   └── main_collection/       # Default database
│
└── .github/                    # 🤖 GitHub configuration
    └── copilot-instructions.md # AI assistant instructions
```

## 🚀 **Key Improvements**

### **1. Modular Architecture**
- **`src/`**: All core Python modules in one place
- **`tests/`**: Comprehensive test suite with proper imports
- **`docs/`**: Centralized documentation
- **`examples/`**: Usage demonstrations
- **`tools/`**: Command-line utilities
- **`scripts/`**: Development/maintenance scripts

### **2. Proper Python Packaging**
- **`__init__.py`** files for proper package structure
- **`setup.py`** for installation and distribution
- **Import paths** fixed throughout the project
- **Entry points** defined for command-line tools

### **3. Clean Import Structure**
```python
# Before (messy)
from src.bibliography_manager import BibliographyManager
from src.doi_extractor import DOIExtractor

# After (clean)
from talktome import BibliographyManager, DOIExtractor
# or when developing:
from bibliography_manager import BibliographyManager
from doi_extractor import DOIExtractor
```

### **4. Better Development Experience**
- **Tests isolated**: All in `tests/` with proper setup
- **Documentation organized**: All docs in `docs/` folder  
- **Examples separated**: Clear usage examples in `examples/`
- **Tools centralized**: All CLI tools in `tools/`

## 🧪 **Running Tests**

All tests have been moved to the `tests/` folder with fixed imports:

```bash
# Run all tests
uv run python -m pytest tests/

# Run specific test categories
uv run python tests/test_doi_extraction.py
uv run python tests/test_bibliography.py
uv run python tests/test_complete_integration.py

# Run demo
uv run python tests/demo_doi_pipeline.py
```

## 🔧 **Using Tools**

Command-line tools are now properly organized:

```bash
# Database management
uv run python tools/manage_db.py add "paper.pdf"
uv run python tools/manage_db.py list

# Interactive chat
uv run python tools/search_chat.py

# Quick search and chat
uv run python tools/quick_chat.py "burn mortality"

# Document search
uv run python tools/search.py "BOBI score" -k 5
```

## 📖 **Using Examples**

Usage examples are in the `examples/` folder:

```bash
# Enhanced main application
uv run python examples/main_enhanced.py "path/to/paper.pdf"

# Basic application  
uv run python examples/main.py "path/to/paper.pdf"
```

## 📚 **Documentation Structure**

All documentation is now organized in `docs/`:

- **`DOI_IMPLEMENTATION_COMPLETE.md`** - Complete DOI extraction guide
- **`BIBLIOGRAPHY_IMPLEMENTATION_COMPLETE.md`** - Bibliography management guide
- **`TECHNICAL_DOCS.md`** - Technical architecture details
- **`TODO_Phase2.md`** - Development roadmap
- **`QUICK_REFERENCE.md`** - Quick command reference

## 🔄 **Migration Guide**

If you have existing code using the old structure:

### **Old Import Style:**
```python
from src.enhanced_processor import EnhancedDocumentProcessor
from src.bibliography_manager import BibliographyManager
```

### **New Import Style:**
```python
# For development (direct imports)
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from enhanced_processor import EnhancedDocumentProcessor
from bibliography_manager import BibliographyManager

# For installed package (future)
from talktome import EnhancedDocumentProcessor, BibliographyManager
```

### **Test Execution:**
```bash
# Old way (scattered)
python test_bibliography.py
python demo_doi_pipeline.py

# New way (organized) 
python tests/test_bibliography.py
python tests/demo_doi_pipeline.py
```

## 🎯 **Benefits of New Structure**

### **For Developers**
- ✅ **Clear separation of concerns**
- ✅ **Proper Python packaging structure**
- ✅ **Easy to find and modify code**
- ✅ **Clean import paths**
- ✅ **Isolated test environment**

### **For Users**
- ✅ **Clear examples and documentation**
- ✅ **Organized command-line tools**
- ✅ **Easy installation process**
- ✅ **Professional project structure**

### **For Maintainers**
- ✅ **Modular codebase**
- ✅ **Comprehensive test coverage**
- ✅ **Centralized documentation**
- ✅ **Clear development workflows**

## 📦 **Future Package Installation**

With this structure, the project can be easily packaged and distributed:

```bash
# Development installation
pip install -e .

# Using console scripts
talktome "paper.pdf"
talktome-manage add "paper.pdf"
talktome-chat
```

---

## ✅ **Project Reorganization Complete!**

The TalkToMe project now has a **professional, maintainable structure** that follows Python best practices and makes development, testing, and deployment much easier.

**All imports have been fixed, tests moved to proper location, and documentation organized for better project management.**