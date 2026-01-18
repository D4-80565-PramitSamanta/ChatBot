# app/services/rag_service.py
import json
from typing import List, Dict, Any
from app.config import config
from app.llm.llm_client import LLMClient
from app.services.doc_fetcher import DocumentationFetcher
from app.services.cache_service import CacheService
from app.ingestion.embedder import DOCUMENT_STORE, search_documents


class RAGService:
    """RAG Service - Hybrid mode with caching"""
    
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
        self.doc_fetcher = DocumentationFetcher()
        self.cache_service = CacheService()
        
        # Initialize vector store for knowledge base
        from app.rag.vector_store import vector_store
        self.vector_store = vector_store
        
        # Load documents into vector store at startup
        self._load_documents()
        
        print("✓ RAG Service initialized - HYBRID mode with caching enabled")
    
    def _load_documents(self):
        """Load documents from JSON files into vector store"""
        try:
            # Load main knowledge base
            with open(config.KNOWLEDGE_BASE_PATH, 'r', encoding='utf-8') as f:
                kb = json.load(f)
                for key, value in kb.items():
                    if isinstance(value, dict):
                        title = value.get('title', key)
                        text = f"{title}\n{json.dumps(value, indent=2)}"
                        self.vector_store.add_document(text, {
                            "source": "knowledge_base",
                            "key": key,
                            "title": title
                        })
                    else:
                        text = f"{key}\n{json.dumps(value, indent=2)}"
                        self.vector_store.add_document(text, {
                            "source": "knowledge_base",
                            "key": key,
                            "title": key
                        })
            
            # Load Postman collection knowledge base
            try:
                with open('postman-collection-knowledge.json', 'r', encoding='utf-8') as f:
                    postman_kb = json.load(f)
                    for key, value in postman_kb.items():
                        if isinstance(value, dict):
                            title = value.get('title', key)
                            text = f"{title}\n{json.dumps(value, indent=2)}"
                            self.vector_store.add_document(text, {
                                "source": "postman_collection",
                                "key": key,
                                "title": title
                            })
                        else:
                            text = f"{key}\n{json.dumps(value, indent=2)}"
                            self.vector_store.add_document(text, {
                                "source": "postman_collection",
                                "key": key,
                                "title": key
                            })
            except FileNotFoundError:
                print("⚠️  Postman collection knowledge base not found")
            
            # Load rooms and rates documentation
            try:
                with open('knowledge-base-rooms-rates.json', 'r', encoding='utf-8') as f:
                    rooms_kb = json.load(f)
                    for key, value in rooms_kb.items():
                        if isinstance(value, dict):
                            title = value.get('title', key)
                            text = f"{title}\n{json.dumps(value, indent=2)}"
                            self.vector_store.add_document(text, {
                                "source": "rooms_rates_kb",
                                "key": key,
                                "title": title
                            })
                        else:
                            text = f"{key}\n{json.dumps(value, indent=2)}"
                            self.vector_store.add_document(text, {
                                "source": "rooms_rates_kb",
                                "key": key,
                                "title": key
                            })
            except FileNotFoundError:
                print("⚠️  Rooms and rates knowledge base not found")
            
            # Load extended knowledge base
            try:
                with open(config.KNOWLEDGE_BASE_EXTENDED_PATH, 'r', encoding='utf-8') as f:
                    ext_kb = json.load(f)
                    for key, value in ext_kb.items():
                        if isinstance(value, dict):
                            title = value.get('title', key)
                            text = f"{title}\n{json.dumps(value, indent=2)}"
                            self.vector_store.add_document(text, {
                                "source": "extended_knowledge_base",
                                "key": key,
                                "title": title
                            })
                        else:
                            text = f"{key}\n{json.dumps(value, indent=2)}"
                            self.vector_store.add_document(text, {
                                "source": "extended_knowledge_base",
                                "key": key,
                                "title": key
                            })
            except FileNotFoundError:
                print("⚠️  Extended knowledge base not found")
            
            print(f"✓ Loaded {len(self.vector_store.documents)} documents into vector store")
        except Exception as e:
            print(f"✗ Error loading documents: {e}")
    
    def retrieve_context(self, question: str) -> List[Dict[str, Any]]:
        """Retrieve relevant documents for the question
        
        Priority:
        1. Search in uploaded documents (DOCUMENT_STORE) first
        2. Fall back to knowledge base files
        """
        context_docs = []
        
        # First, check if we have uploaded documents
        if DOCUMENT_STORE:
            # Search in uploaded documents
            uploaded_results = search_documents(question, config.TOP_K_DOCUMENTS)
            for result in uploaded_results:
                doc_text = result.get('text', '')
                metadata = result.get('metadata', {})
                
                # Format the document with metadata context
                formatted_doc = {
                    'text': doc_text,
                    'metadata': {
                        **metadata,
                        'source': 'uploaded_document',
                        'type': metadata.get('doc_type', 'document')
                    },
                    'source': 'uploaded_document'
                }
                context_docs.append(formatted_doc)
            
            print(f"  → Retrieved {len(uploaded_results)} documents from uploaded store")
            
            # If we have enough results from uploaded docs, return them
            if len(context_docs) >= config.TOP_K_DOCUMENTS:
                return context_docs[:config.TOP_K_DOCUMENTS]
        
        # Fall back to knowledge base search
        remaining_needed = config.TOP_K_DOCUMENTS - len(context_docs)
        if remaining_needed > 0:
            kb_results = self.vector_store.search(question, remaining_needed)
            context_docs.extend(kb_results)
            print(f"  → Retrieved {len(kb_results)} documents from knowledge base")
        
        return context_docs
    
    def build_prompt(self, question: str, context_docs: List[Dict[str, Any]]) -> str:
        """Build enhanced prompt for LLM with retrieved context"""
        # Format context WITHOUT source labels - just the raw content
        context_parts = []
        for doc in context_docs:
            doc_text = doc.get('text', '')
            context_parts.append(doc_text)
        
        context = "\n\n---\n\n".join(context_parts)
        
        prompt = f"""You are a helpful assistant. Your role is to provide accurate, detailed answers based on the provided documentation.

CONTEXT - RELEVANT DOCUMENTATION:
{context}

USER QUESTION: {question}

IMPORTANT INSTRUCTIONS:

1. ANSWER NATURALLY:
   - Provide a clear, direct answer to the user's question
   - Do NOT mention sources, document names, or references like "[UPLOADED DOCUMENT]" in your answer
   - Do NOT reference where the information came from
   - Answer as if you are speaking from general knowledge based on the provided documentation
   - Keep the answer focused and conversational

2. ACCURACY & COMPLETENESS:
   - Answer ONLY using information from the documentation above
   - If information is not in the documentation, clearly state: "This information is not available in the provided documentation"
   - Never make assumptions or provide information not explicitly stated in the docs

3. ANSWER FORMAT:
   - Start with a clear, direct answer to the question
   - Provide details, examples, or context as needed
   - Use bullet points for lists
   - Use code blocks for API endpoints and JSON examples
   - Use blockquotes for important notes or warnings
   - Keep the answer well-structured and easy to read

4. TONE:
   - Be professional but conversational
   - Avoid technical jargon unless necessary
   - Be helpful and anticipate follow-up questions

IMPORTANT: Do NOT include any references to document sources, section names, or document IDs in your answer.

ANSWER (provide your response below):"""
        
        return prompt
    
    def build_explain_prompt(self, error_content: str, context_docs: List[Dict[str, Any]]) -> str:
        """Build specialized prompt for error code explanations"""
        context = "\n\n---\n\n".join([
            f"[Document {i + 1}]\n{doc['text']}"
            for i, doc in enumerate(context_docs)
        ])
        
        prompt = f"""You are a ZentrumHub Hotel API error diagnostic expert. Your role is to explain error codes and provide actionable solutions.

CONTEXT - RELEVANT DOCUMENTATION:
{context}

ERROR TO EXPLAIN: {error_content}

CRITICAL INSTRUCTIONS FOR ERROR EXPLANATION:

1. IDENTIFY THE ERROR CODE:
   - Extract the error code number (e.g., 4001, 4004, 5000)
   - Look for the error code in the "Error Codes" section of the documentation
   - Match the exact error code and message

2. PROVIDE STRUCTURED EXPLANATION:
   
   **Summary** (1-2 sentences):
   - What does this error mean?
   - When does it occur?
   
   **Details** (3-5 bullet points):
   - Root cause of the error
   - Common scenarios that trigger this error
   - What went wrong in the API request/response
   - Impact on the booking flow
   - Related error codes if any
   
   **Recommended Actions** (3-5 specific steps):
   - Immediate actions to resolve the error
   - How to prevent this error in future
   - What to check in the request
   - When to contact support
   - Include correlationId usage if mentioned

3. ERROR CODE SPECIFIC GUIDANCE:
   - **4001**: Focus on request validation, check fields[] array
   - **4004**: Explain sold out scenario, suggest alternative dates/hotels
   - **4005**: Price changed, explain re-search requirement
   - **4006**: Rate expired, explain token expiration
   - **4007**: Duplicate booking, explain idempotency
   - **5000-5004**: System/supplier errors, emphasize support contact with correlationId

4. FORMATTING:
   - Use **bold** for error codes and important terms
   - Use `code` for field names and parameters
   - Use bullet points for lists
   - Be concise but comprehensive

5. ALWAYS INCLUDE:
   - The exact error code and message from documentation
   - Whether this is a client error (4xxx) or server error (5xxx)
   - If correlationId should be provided to support

PROVIDE YOUR ERROR EXPLANATION:"""
        
        return prompt
    
    async def generate_answer(self, question: str) -> Dict[str, Any]:
        """
        Complete RAG pipeline - HYBRID mode with caching
        
        Priority:
        1. Check response cache first
        2. If cache miss, check for uploaded documents
        3. If no uploaded documents, fetch from live documentation
        4. Generate answer and cache it
        """
        # Check response cache first
        cached_response = self.cache_service.get_response(question, "question")
        if cached_response:
            return cached_response
        
        # First, try to retrieve from uploaded documents or knowledge base
        context_docs = self.retrieve_context(question)
        
        # If we have documents from uploaded store or knowledge base, use them
        if context_docs:
            print(f"✓ Using {len(context_docs)} retrieved documents")
            
            # Build prompt with retrieved context
            prompt = self.build_prompt(question, context_docs)
            
            # Generate answer using Gemini 2.5 Pro
            answer = await self.llm_client.generate(prompt)
            
            # Prepare response
            response = {
                "answer": answer,
                "confidence": "high",
                "sources": [doc.get("metadata", {}) for doc in context_docs],
                "relevant_docs": len(context_docs),
                "source_type": "uploaded_or_knowledge_base"
            }
            
            # Cache the response
            self.cache_service.set_response(question, response, "question")
            
            return response
        
        # Fallback: Fetch from live documentation if no uploaded documents
        print(f"🔍 No uploaded documents found, fetching from live documentation...")
        
        cached_doc = self.cache_service.get_documentation(question)
        if cached_doc:
            live_doc = cached_doc
        else:
            # Fetch from live documentation
            live_doc = await self.doc_fetcher.fetch_documentation(question)
            if live_doc:
                # Cache the documentation
                self.cache_service.set_documentation(question, live_doc)
        
        if not live_doc:
            response = {
                "answer": "I couldn't fetch the latest documentation. Please ensure the question is about ZentrumHub Hotel API or visit https://docs-hotel.prod.zentrumhub.com/docs directly.",
                "confidence": "low",
                "sources": [],
                "relevant_docs": 0,
                "source_type": "none"
            }
            return response
        
        print(f"✓ Using documentation: {live_doc['title']} from {live_doc['url']}")
        
        # Use documentation as context
        context_docs = [{
            "text": f"{live_doc['title']}\n{live_doc['content']}",
            "metadata": {
                "source": "live_docs",
                "url": live_doc['url'],
                "title": live_doc['title']
            }
        }]
        
        # Build prompt with context
        prompt = self.build_prompt(question, context_docs)
        
        # Generate answer using Gemini 2.5 Pro
        answer = await self.llm_client.generate(prompt)
        
        # Prepare response
        response = {
            "answer": answer,
            "confidence": "high",
            "sources": [doc.get("metadata", {}) for doc in context_docs],
            "relevant_docs": len(context_docs),
            "source_type": "hybrid_cached" if cached_doc else "live_documentation"
        }
        
        # Cache the response
        self.cache_service.set_response(question, response, "question")
        
        return response
    
    async def explain_error(self, error_content: str) -> Dict[str, Any]:
        """
        Explain error codes using live documentation
        
        Args:
            error_content: Error message or code to explain
            
        Returns:
            Dictionary with explanation and metadata
        """
        # Fetch documentation about errors
        print(f"🔍 Fetching error documentation for: {error_content}")
        live_doc = await self.doc_fetcher.fetch_documentation(f"error {error_content}")
        
        if not live_doc:
            return {
                "answer": "Error code not found in documentation. Please check the error code or visit https://docs-hotel.prod.zentrumhub.com/docs",
                "confidence": "low",
                "sources": [],
                "relevant_docs": 0,
                "source_type": "none"
            }
        
        print(f"✓ Fetched error documentation from {live_doc['url']}")
        
        # Use live documentation as context
        context_docs = [{
            "text": f"{live_doc['title']}\n{live_doc['content']}",
            "metadata": {
                "source": "live_docs",
                "url": live_doc['url'],
                "title": live_doc['title']
            }
        }]
        
        # Build specialized error explanation prompt
        prompt = self.build_explain_prompt(error_content, context_docs)
        
        # Generate explanation using Gemini 2.5 Pro
        answer = await self.llm_client.generate(prompt)
        
        # Return response
        return {
            "answer": answer,
            "confidence": "high",
            "sources": [doc.get("metadata", {}) for doc in context_docs],
            "relevant_docs": len(context_docs),
            "source_type": "live_documentation"
        }
