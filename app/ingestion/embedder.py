"""Embedder module - stores documents for retrieval"""
import json
from pathlib import Path

# Simple in-memory document store
DOCUMENT_STORE = []

def embed_and_store(chunks, metadata_base):
    """Store document chunks without embedding (simplified for now)"""
    for text in chunks:
        doc_entry = {
            "text": text,
            "metadata": metadata_base
        }
        DOCUMENT_STORE.append(doc_entry)
    
    print(f"✓ Stored {len(chunks)} chunks to document store")


def search_documents(query, top_k=5):
    """Improved text search with scoring in stored documents"""
    if not DOCUMENT_STORE:
        return []
    
    results = []
    query_lower = query.lower()
    query_words = set(word.lower() for word in query_lower.split() if len(word) > 2)
    
    # Score each document
    scored_results = []
    for doc in DOCUMENT_STORE:
        text = doc.get("text", "").lower()
        
        # Calculate relevance score
        score = 0
        
        # Exact phrase match (highest priority)
        if query_lower in text:
            score += 10
        
        # Individual word matches
        text_words = set(word.lower() for word in text.split())
        matching_words = query_words.intersection(text_words)
        score += len(matching_words) * 2
        
        # Proximity scoring - how close words are together
        if matching_words:
            # Find positions of matching words and check proximity
            text_lower = text.lower()
            positions = []
            for word in matching_words:
                pos = text_lower.find(word)
                if pos >= 0:
                    positions.append(pos)
            
            if positions:
                # Higher score if matching words are close together
                max_distance = max(positions) - min(positions)
                if max_distance < 100:  # Words within 100 chars
                    score += 5
        
        # Length bonus - prefer longer, more detailed chunks
        if score > 0:
            score += min(len(text) // 100, 3)
        
        if score > 0:
            scored_results.append((score, doc))
    
    # Sort by score descending and return top_k
    scored_results.sort(key=lambda x: x[0], reverse=True)
    return [doc for _, doc in scored_results[:top_k]]


