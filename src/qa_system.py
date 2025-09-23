"""
Enhanced QA system with source citations and multi-document support.
"""

import os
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
            print(f"🤖 Initializing Gemini model: gemini-2.0-flash-exp")
            self._init_gemini_llm()
        else:
            print(f"🤖 Initializing Ollama model: {llm_model}")
            self._init_ollama_llm(llm_model)
        
        # Create enhanced prompt with source citations
        self.prompt = self._create_citation_prompt()
        
        # Create QA chain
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
        """Initialize Gemini LLM."""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required for Gemini")
        
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            temperature=config.LLM_TEMPERATURE,
            google_api_key=api_key
        )
    
    def _create_citation_prompt(self) -> PromptTemplate:
        """Create a prompt that enforces source citations."""
        
        template = """You are a helpful research assistant analyzing academic papers and documents.

Use the following context from research papers to answer the question. You MUST:

1. Always cite your sources using the format [Title, Authors] for each claim
2. When referring to specific sections, mention them: [Title, Section: "Section Name"]
3. If information comes from multiple sources, cite all relevant ones
4. If you cannot find information in the provided context, say so clearly
5. Be accurate and precise - do not make claims not supported by the sources

Context from research papers:
{context}

Question: {question}

Provide a comprehensive answer with proper citations for every claim:"""

        return PromptTemplate(
            input_variables=["context", "question"], 
            template=template
        )
    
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
        return_sources: bool = True
    ) -> Dict[str, Any]:
        """Ask a question and get an answer with sources."""
        
        if not self.qa_chain:
            return {
                "answer": "❌ No documents available. Please add documents first.",
                "sources": [],
                "error": "No documents in database"
            }
        
        chat_history = chat_history or []
        
        print(f"🔄 Processing question: {question}")
        start_time = time.time()
        
        try:
            # Get answer from QA chain
            result = self.qa_chain.invoke({
                "question": question,
                "chat_history": chat_history
            })
            
            response_time = time.time() - start_time
            
            # Process and enrich source documents
            source_docs = result.get("source_documents", [])
            enriched_sources = self._enrich_sources(source_docs)
            
            return {
                "answer": result["answer"],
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