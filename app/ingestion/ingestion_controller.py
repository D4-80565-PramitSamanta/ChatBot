from fastapi import APIRouter, UploadFile, File
from app.ingestion.extractors import (
    extract_file_text,
    extract_url_text,
    extract_postman_text
)
from app.ingestion.chunker import chunk_text
from app.ingestion.embedder import embed_and_store
import uuid
from datetime import datetime
from app.ingestion.ingestion_registry import (
    register_document,
    mark_completed,
    mark_failed
)
from app.ingestion.ingestion_registry import list_documents
from fastapi import HTTPException
from app.ingestion.ingestion_registry import get_document

router = APIRouter()
@router.get("/ingest/list")
def list_ingested_documents():
    return {
        "documents": list_documents()
    }

@router.post("/ingest/upload")
async def ingest_upload(
    file: UploadFile = File(...),
    client_id: str = "default",
    doc_type: str = "general"
):
    raw_text = extract_file_text(file)
    chunks = chunk_text(raw_text)

    document_id = f"doc_{uuid.uuid4().hex[:6]}"
    register_document(
        document_id=document_id,
        metadata={
            "client_id": client_id,
            "doc_type": doc_type,
            "source_type": "file",
            "source_name": file.filename,
            "version": "v1",
            "ingested_at": datetime.utcnow().isoformat()
        }
    )
    try:
        raw_text = extract_file_text(file)
        chunks = chunk_text(raw_text)

        embed_and_store(
        chunks,
        metadata_base={
        "client_id": client_id,
        "doc_type": doc_type,
        "source_type": "file",
        "source_name": file.filename,
        "version": "v1",
        "ingested_at": datetime.utcnow().isoformat()
        }
        )

        mark_completed(document_id, len(chunks))

    except Exception as e:
        mark_failed(document_id, str(e))
        raise

    return {
        "document_id": document_id,
        "status": "completed",
        "chunks_created": len(chunks)
    }


@router.post("/ingest/url")
def ingest_url(payload: dict):
    raw_text = extract_url_text(payload["url"])
    chunks = chunk_text(raw_text)

    embed_and_store(
        chunks,
        metadata_base={
            "client_id": payload["client_id"],
            "doc_type": payload.get("doc_type", "general"),
            "source_type": "url",
            "source_name": payload["url"],
            "version": "v1",
            "ingested_at": datetime.utcnow().isoformat()
        }
    )

    return {
        "status": "completed",
        "chunks_created": len(chunks)
    }


@router.post("/ingest/postman")
def ingest_postman(payload: dict):
    chunks = extract_postman_text(payload["collection"])

    embed_and_store(
        chunks,
        metadata_base={
            "client_id": payload["client_id"],
            "doc_type": "api",
            "source_type": "postman",
            "source_name": "postman_collection",
            "version": "v1",
            "ingested_at": datetime.utcnow().isoformat()
        }
    )

    return {
        "status": "completed",
        "chunks_created": len(chunks)
    }


@router.get("/ingest/status/{document_id}")
def get_ingestion_status(document_id: str):
    doc = get_document(document_id)

    if not doc:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return doc