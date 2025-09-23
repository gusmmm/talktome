"""
Enhanced QA system with source citations and multi-document support.
"""

# Suppress Google/gRPC warnings before any imports
import os
os.environ['GRPC_VERBOSITY'] = 'ERROR'
os.environ['GLOG_minloglevel'] = '2'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import time
from typing import List, Dict, Any
from pathlib import Path

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from langchain_ollama import ChatOllama
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain.chains import ConversationalRetrievalChain
from langchain_core.messages import HumanMessage, AIMessage

from config.settings import config
from database import DocumentDatabase
from document_loader import SemanticDocumentLoader


class DocumentQASystem:
    """Enhanced QA system with source citations."""
    
    def __init__(self, database_name: str = None, llm_model: str = None, use_gemini: bool = False):
        self.database = DocumentDatabase(database_name)
        
        # Initialize LLM based on provider
        self.use_gemini = use_gemini
        llm_model = llm_model or config.DEFAULT_LLM_MODEL
        
        if use_gemini:
            print(f"🤖 Initializing Gemini model: gemini-2.5-flash")
            self._init_gemini_llm()
        else:
            print(f"🤖 Initializing Ollama model: {llm_model}")
            self._init_ollama_llm(llm_model)
        
        # Create enhanced prompt with source citations
        self.prompt = self._create_citation_prompt()
        
        # Create QA chain
        retriever = self.database.get_retriever()
        if retriever:
            # Create conversational retrieval chain with improved search diversity
            self.qa_chain = ConversationalRetrievalChain.from_llm(
                llm=self.llm,
                retriever=self.database.get_retriever({
                    "k": config.DEFAULT_SEARCH_K,  # Use normal number of chunks
                    "search_type": "mmr",  # Use MMR for diversity
                }),
                return_source_documents=True,
                combine_docs_chain_kwargs={
                    "prompt": self.prompt,
                    "document_variable_name": "context",
                },
                verbose=False
            )
        else:
            self.qa_chain = None
            print("⚠️  No documents in database - add documents first")
    
    def _init_ollama_llm(self, llm_model: str):
        """Initialize Ollama LLM."""
        self.llm = ChatOllama(
            model=llm_model,
            temperature=config.LLM_TEMPERATURE,
        )
    
    def _init_gemini_llm(self):
        """Initialize Gemini LLM with thinking budget configuration."""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required for Gemini")
        
        # Configure thinking budget through model kwargs
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=config.LLM_TEMPERATURE,
            google_api_key=api_key,
            model_kwargs={
                "generation_config": {
                    "thinking_config": {
                        "thinking_budget": 1024
                    }
                }
            }
        )
    
    def _create_citation_prompt(self) -> PromptTemplate:
        """Create a prompt that enforces source citations with real metadata."""
        
        template = """You are a helpful research assistant analyzing academic papers and documents.

Use the following context from research papers to answer the question. Each chunk contains TITLE, AUTHORS, and SECTION information.

You MUST cite sources for EVERY factual claim using this EXACT format from the chunk metadata:

[TITLE, AUTHORS, Section: "SECTION"]

RULES:
1. EVERY factual statement must include a citation in square brackets
2. Use the EXACT TITLE and AUTHORS from each chunk's metadata
3. Use the EXACT SECTION from each chunk's metadata
4. If multiple chunks support a claim, cite ALL relevant sources
5. Do not make any claims without proper citations from the provided chunks
6. Never use generic placeholders - always use the real metadata from each chunk

Context from research papers:
{context}

Question: {question}

Answer with proper citations using the exact metadata from each chunk:"""

        return PromptTemplate(
            input_variables=["context", "question"], 
            template=template
        )
    
    def _format_context_with_metadata(self, source_docs: List) -> str:
        """Format context with actual metadata for each chunk."""
        context_parts = []
        
        for i, doc in enumerate(source_docs, 1):
            metadata = doc.metadata
            
            # Get document info
            doc_id = metadata.get("document_id", "unknown")
            doc_info = self.database.get_document_info(doc_id)
            
            # Extract real metadata
            title = doc_info.get("title", "Unknown Title") if doc_info else metadata.get("title", "Unknown Title")
            authors = doc_info.get("authors", ["Unknown Author"]) if doc_info else metadata.get("authors", ["Unknown Author"])
            section = metadata.get("section", "")
            headers = metadata.get("headers", [])
            
            # Create section path
            if headers:
                section_path = " > ".join(headers)
            elif section:
                section_path = section
            else:
                section_path = "Document content"
            
            # Format authors list
            authors_str = ", ".join(authors) if isinstance(authors, list) else str(authors)
            
            # Create formatted chunk with metadata
            chunk_text = f"""CHUNK {i}:
TITLE: {title}
AUTHORS: {authors_str}
SECTION: {section_path}

CONTENT:
{doc.page_content}

---
"""
            
            context_parts.append(chunk_text)
        
        return "\n".join(context_parts)
    
    def add_document(self, pdf_path: str, force_reprocess: bool = False) -> bool:
        """Add a document to the database."""
        success = self.database.add_document(pdf_path, force_reprocess)
        
        if success and not self.qa_chain:
            # Reinitialize QA chain if this was the first document
            retriever = self.database.get_retriever()
            if retriever:
                self.qa_chain = ConversationalRetrievalChain.from_llm(
                    llm=self.llm,
                    retriever=retriever,
                    return_source_documents=True,
                    combine_docs_chain_kwargs={
                        "prompt": self.prompt,
                        "document_variable_name": "context",
                    },
                )
                print("✅ QA system ready!")
        
        return success
    
    def ask_question(
        self, 
        question: str, 
        chat_history: List = None,
        return_sources: bool = True,
        k: int = None
    ) -> Dict[str, Any]:
        """Ask a question and get an answer with sources."""
        
        if not self.qa_chain:
            return {
                "answer": "❌ No documents available. Please add documents first.",
                "sources": [],
                "error": "No documents in database"
            }
        
        chat_history = chat_history or []
        k = k or config.DEFAULT_SEARCH_K
        
        print(f"🔄 Processing question: {question}")
        start_time = time.time()
        
        try:
            # Get relevant documents first using retriever with specified k
            retriever = self.database.get_retriever({"k": k})
            if not retriever:
                return {
                    "answer": "❌ No retriever available. Database may be empty.",
                    "sources": [],
                    "error": "No retriever available"
                }
            
            source_docs = retriever.invoke(question)
            
            # Format context with real metadata
            context_with_metadata = self._format_context_with_metadata(source_docs)
            
            # Create the prompt with our formatted context
            prompt_text = self.prompt.format(
                context=context_with_metadata,
                question=question
            )
            
            # Get answer directly from LLM with our custom formatted prompt
            response = self.llm.invoke(prompt_text)
            answer = response.content if hasattr(response, 'content') else str(response)
            
            response_time = time.time() - start_time
            
            # Process and enrich source documents
            enriched_sources = self._enrich_sources(source_docs)
            
            return {
                "answer": answer,
                "sources": enriched_sources if return_sources else [],
                "response_time": response_time,
                "question": question,
                "total_sources": len(source_docs)
            }
            
        except Exception as e:
            return {
                "answer": f"❌ Error processing question: {str(e)}",
                "sources": [],
                "error": str(e)
            }
    
    def _enrich_sources(self, source_docs: List) -> List[Dict[str, Any]]:
        """Enrich source documents with better formatting."""
        enriched = []
        
        for i, doc in enumerate(source_docs, 1):
            metadata = doc.metadata
            
            # Get document info
            doc_id = metadata.get("document_id", "unknown")
            doc_info = self.database.get_document_info(doc_id)
            
            source = {
                "source_number": i,
                "title": doc_info.get("title", "Unknown") if doc_info else metadata.get("title", "Unknown"),
                "authors": doc_info.get("authors", ["Unknown"]) if doc_info else metadata.get("authors", ["Unknown"]),
                "file_name": Path(metadata.get("source_file", "")).name,
                "content": doc.page_content,
                "section": metadata.get("section", ""),
                "subsection": metadata.get("subsection", ""),
                "headers": metadata.get("headers", []),
                "chunk_index": metadata.get("chunk_index", 0),
                "chunk_type": metadata.get("chunk_type", "unknown"),
            }
            
            # Create readable section path
            if source["headers"]:
                source["section_path"] = " > ".join(source["headers"])
            elif source["section"]:
                path_parts = [source["section"]]
                if source["subsection"]:
                    path_parts.append(source["subsection"])
                source["section_path"] = " > ".join(path_parts)
            else:
                source["section_path"] = "Document content"
            
            enriched.append(source)
        
        return enriched
    
    def search_documents(self, query: str, k: int = None) -> List[Dict[str, Any]]:
        """Search documents and return enriched results."""
        return self.database.search_with_sources(query, k)
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """List all documents in the database."""
        return self.database.list_documents()
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        return self.database.get_stats()
    
    def remove_document(self, document_id: str) -> bool:
        """Remove a document from the database."""
        return self.database.remove_document(document_id)


def print_qa_result(result: Dict[str, Any]):
    """Pretty print QA results with sources."""
    
    print("\n" + "=" * 80)
    print("🤖 ANSWER:")
    print("=" * 80)
    print(result["answer"])
    
    if result.get("sources"):
        print("\n" + "=" * 80)
        print("📚 SOURCES:")
        print("=" * 80)
        
        for source in result["sources"]:
            print(f"\n📄 SOURCE {source['source_number']}:")
            print(f"📖 Title: {source['title']}")
            print(f"✍️  Authors: {', '.join(source['authors'])}")
            print(f"📂 Section: {source['section_path']}")
            print(f"📄 File: {source['file_name']}")
            print("-" * 60)
            print(source['content'][:500] + "..." if len(source['content']) > 500 else source['content'])
            print("-" * 60)
    
    if result.get("response_time"):
        print(f"\n⏱️  Response time: {result['response_time']:.2f} seconds")
    
    print("\n" + "=" * 80)