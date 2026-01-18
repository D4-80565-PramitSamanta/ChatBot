from typing import Dict
from datetime import datetime

# In-memory registry (hackathon-safe)
INGESTION_REGISTRY: Dict[str, dict] = {}

def register_document(document_id: str, metadata: dict):
    INGESTION_REGISTRY[document_id] = {
        "document_id": document_id,
        "document_name": metadata.get("source_name"),
        "source_type": metadata.get("source_type"),
        "doc_type": metadata.get("doc_type"),
        "client_id": metadata.get("client_id"),
        "status": "processing",
        "chunks_created": 0,
        "version": metadata.get("version", "v1"),
        "ingested_at": metadata.get("ingested_at"),
        "updated_at": datetime.utcnow().isoformat(),
        "error": None
    }

def mark_completed(document_id: str, chunks_created: int):
    INGESTION_REGISTRY[document_id]["status"] = "completed"
    INGESTION_REGISTRY[document_id]["chunks_created"] = chunks_created
    INGESTION_REGISTRY[document_id]["updated_at"] = datetime.utcnow().isoformat()

def mark_failed(document_id: str, error: str):
    INGESTION_REGISTRY[document_id]["status"] = "failed"
    INGESTION_REGISTRY[document_id]["error"] = error
    INGESTION_REGISTRY[document_id]["updated_at"] = datetime.utcnow().isoformat()

def list_documents():
    return list(INGESTION_REGISTRY.values())

def get_document(document_id: str):
    return INGESTION_REGISTRY.get(document_id)
