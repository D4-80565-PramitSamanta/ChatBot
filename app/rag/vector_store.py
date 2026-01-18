"""Simple in-memory vector store for RAG"""
from typing import List, Dict, Any, Tuple

class VectorStore:
    """Simple in-memory document store for RAG"""
    
    def __init__(self):
        self.documents: List[Dict[str, Any]] = []
    
    def add_document(self, text: str, metadata: Dict[str, Any] = None):
        """Add a document to the store"""
        doc_entry = {
            'text': text,
            'metadata': metadata or {}
        }
        self.documents.append(doc_entry)
    
    def search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Enhanced keyword-based search with better scoring"""
        results = []
        query_lower = query.lower()
        query_words = query_lower.split()
        
        # Enhanced matching with better scoring
        for doc in self.documents:
            text = doc.get('text', '').lower()
            metadata = doc.get('metadata', {})
            score = 0
            
            # Score based on keyword matches
            for word in query_words:
                if word in text:
                    # Higher score for exact matches
                    score += text.count(word)
            
            # Boost score for title matches
            title = metadata.get('title', '').lower()
            for word in query_words:
                if word in title:
                    score += 3  # Title matches are more important
            
            # Boost score for key matches
            key = metadata.get('key', '').lower()
            for word in query_words:
                if word in key:
                    score += 2  # Key matches are important
            
            # Special scoring for common API terms
            api_terms = {
                'search': ['search', 'availability', 'init', 'results'],
                'book': ['book', 'booking', 'reservation'],
                'cancel': ['cancel', 'cancellation'],
                'room': ['room', 'rate', 'roomsandrates'],
                'hotel': ['hotel', 'content', 'static'],
                'flow': ['workflow', 'process', 'step', 'integration']
            }
            
            for term_group, keywords in api_terms.items():
                if term_group in query_lower:
                    for keyword in keywords:
                        if keyword in text:
                            score += 2
            
            if score > 0:
                results.append({
                    'text': doc['text'],
                    'metadata': metadata,
                    'score': score
                })
        
        # Sort by relevance score (descending)
        results.sort(key=lambda x: x['score'], reverse=True)
        
        # Return top k results without score
        return [{'text': r['text'], 'metadata': r['metadata']} for r in results[:k]]


# Global instance
vector_store = VectorStore()

