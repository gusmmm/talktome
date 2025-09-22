"""
Configuration settings for the TalkToMe document QA system.
"""

from pathlib import Path
from dataclasses import dataclass
from typing import Optional

@dataclass
class Config:
    """Configuration for the TalkToMe system."""
    
    # Paths
    PROJECT_ROOT: Path = Path(__file__).parent.parent
    DOCUMENTS_DIR: Path = PROJECT_ROOT / "documents"
    PDFS_DIR: Path = DOCUMENTS_DIR / "pdfs"
    MARKDOWN_DIR: Path = DOCUMENTS_DIR / "markdown"
    DATABASES_DIR: Path = PROJECT_ROOT / "databases"
    
    # Database settings
    MAIN_DATABASE_NAME: str = "main_collection"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Docling settings
    DOCLING_NUM_THREADS: int = 8
    DOCLING_DO_OCR: bool = True
    DOCLING_DO_TABLE_STRUCTURE: bool = True
    DOCLING_DO_CELL_MATCHING: bool = True
    
    # Chunking settings - semantic chunking by headers
    MIN_CHUNK_SIZE: int = 500
    MAX_CHUNK_SIZE: int = 2000
    CHUNK_OVERLAP: int = 200
    
    # LLM settings
    DEFAULT_LLM_MODEL: str = "llama3.2"
    LLM_TEMPERATURE: float = 0.0
    
    # QA settings
    DEFAULT_SEARCH_K: int = 5
    SEARCH_TYPE: str = "mmr"  # Maximum Marginal Relevance
    
    def __post_init__(self):
        """Create directories if they don't exist."""
        for path in [self.PDFS_DIR, self.MARKDOWN_DIR, self.DATABASES_DIR]:
            path.mkdir(parents=True, exist_ok=True)

# Global config instance
config = Config()