import json
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.rbac import get_current_user
from app.core.security import verify_media_token
from app.integrations.media_processor import media_processor
from app.integrations.storage import storage_service
from app.integrations.vector_store import vector_store
from app.models.auth import User
from app.models.memory_echo import DocumentIndex, MediaAsset, Memory, SemanticChunk, Transcript


router = APIRouter(prefix="/echo", tags=["EchoArchive"])


class MemoryUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    personal_collection: Optional[str] = None
    location_label: Optional[str] = None
    people_labels: Optional[List[str]] = None
    topics: Optional[List[str]] = None
    private_notes: Optional[str] = None
    visibility: Optional[str] = None  # private, shared_link


def _serialize_memory(m: Memory, asset: Optional[MediaAsset], transcript: Optional[Transcript], current_user_id: str) -> dict:
    signed_url = storage_service.build_signed_url(asset.id, current_user_id) if asset else None
    return {
        "id": m.id,
        "title": m.title,
        "description": m.description,
        "personal_collection": m.personal_collection,
        "captured_at": m.captured_at,
        "location_label": m.location_label,
        "people_labels": json.loads(m.people_labels_json or "[]"),
        "topics": json.loads(m.topics_json or "[]"),
        "ai_caption": m.ai_caption,
        "ai_summary": m.ai_summary,
        "ocr_text": m.ocr_text,
        "visibility": m.visibility,
        "private_notes": m.private_notes,
        "created_at": m.created_at,
        "asset": (
            {
                "id": asset.id,
                "original_filename": asset.original_filename,
                "mime_type": asset.mime_type,
                "media_kind": asset.media_kind,
                "file_size_bytes": asset.file_size_bytes,
                "processing_status": asset.processing_status,
                "processing_notes": asset.processing_notes,
                "width": asset.width,
                "height": asset.height,
                "duration_seconds": asset.duration_seconds,
                "signed_url": signed_url,
            }
            if asset
            else None
        ),
        "transcript": (
            {
                "id": transcript.id,
                "full_text": transcript.full_text,
                "segments": json.loads(transcript.segments_json or "[]"),
                "transcription_engine": transcript.transcription_engine,
            }
            if transcript
            else None
        ),
    }


@router.get("/capabilities")
def echo_capabilities(current_user: User = Depends(get_current_user)):
    return {
        "storage": storage_service.status_info(),
        "media_processing": media_processor.capabilities(),
        "vector_search": vector_store.status_info(),
    }


@router.post("/upload", status_code=status.HTTP_201_CREATED)
def upload_memory(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(""),
    personal_collection: str = Form("Family Archive"),
    location_label: str = Form(""),
    people_labels: str = Form(""),
    topics: str = Form(""),
    captured_at: str = Form(""),
    transcript_text: str = Form(""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stored_path, mime_type, media_kind, file_size, sha256_hash = storage_service.validate_and_save(
        file, current_user.id
    )

    proc = media_processor.process_file(stored_path, media_kind, title, description)

    asset = MediaAsset(
        owner_id=current_user.id,
        original_filename=file.filename or "memory_file",
        stored_path=stored_path,
        mime_type=mime_type,
        media_kind=media_kind,
        file_size_bytes=file_size,
        sha256_hash=sha256_hash,
        visibility="private",
        processing_status=proc["status"],
        processing_notes=" ".join(proc["notes"]),
        width=proc["width"],
        height=proc["height"],
        duration_seconds=proc["duration_seconds"],
    )
    db.add(asset)
    db.flush()

    parsed_date = None
    if captured_at.strip():
        try:
            parsed_date = datetime.fromisoformat(captured_at.strip().replace("Z", "+00:00"))
        except ValueError:
            parsed_date = None

    people_list = [p.strip() for p in people_labels.split(",") if p.strip()]
    topic_list = [t.strip() for t in topics.split(",") if t.strip()]

    memory = Memory(
        owner_id=current_user.id,
        media_asset_id=asset.id,
        title=title.strip(),
        description=description.strip(),
        personal_collection=personal_collection.strip() or "Family Archive",
        captured_at=parsed_date,
        location_label=location_label.strip(),
        people_labels_json=json.dumps(people_list),
        topics_json=json.dumps(topic_list),
        ai_caption=proc["caption"],
        ai_summary=proc["summary"],
        ocr_text=proc["ocr_text"],
        visibility="private",
    )
    db.add(memory)
    db.flush()

    if proc["extracted_text"]:
        doc = DocumentIndex(
            memory_id=memory.id,
            extracted_text=proc["extracted_text"],
            page_count=proc["page_count"],
        )
        db.add(doc)

    transcript_obj = None
    if transcript_text.strip():
        segments = [{"start_sec": 0.0, "end_sec": 30.0, "speaker": "Self / Recorded", "text": transcript_text.strip()}]
        transcript_obj = Transcript(
            owner_id=current_user.id,
            memory_id=memory.id,
            full_text=transcript_text.strip(),
            segments_json=json.dumps(segments),
            transcription_engine="user_supplied_transcript",
            is_ai_generated=False,
        )
        db.add(transcript_obj)

    index_parts = [
        title,
        description,
        personal_collection,
        location_label,
        " ".join(people_list),
        " ".join(topic_list),
        proc["extracted_text"][:4000],
        transcript_text,
    ]
    combined_index = " | ".join(p for p in index_parts if p and p.strip())
    vector_store.index_chunk(
        db,
        module="echo",
        ref_id=memory.id,
        text=combined_index,
        visibility="private",
        owner_id=current_user.id,
        timestamp_sec=0.0 if media_kind in ("audio", "video") else None,
        metadata={
            "title": memory.title,
            "media_kind": media_kind,
            "collection": memory.personal_collection,
            "location": memory.location_label,
        },
    )

    record_audit_event(
        db,
        actor_id=current_user.id,
        action="echo_memory.uploaded",
        entity_type="memory",
        entity_id=memory.id,
        summary=f"Uploaded private {media_kind} memory '{memory.title}'",
    )
    db.commit()
    db.refresh(memory)
    return _serialize_memory(memory, asset, transcript_obj, current_user.id)


@router.get("/memories")
def list_my_memories(
    media_kind: Optional[str] = None,
    collection: Optional[str] = None,
    location: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Memory).filter(Memory.owner_id == current_user.id)
    if collection:
        q = q.filter(Memory.personal_collection == collection)
    if location:
        q = q.filter(Memory.location_label.ilike(f"%{location}%"))
    memories = q.order_by(Memory.created_at.desc()).all()
    results = []
    for m in memories:
        asset = db.query(MediaAsset).filter(MediaAsset.id == m.media_asset_id).first()
        if media_kind and asset and asset.media_kind != media_kind:
            continue
        transcript = db.query(Transcript).filter(Transcript.memory_id == m.id).first()
        results.append(_serialize_memory(m, asset, transcript, current_user.id))
    return {"items": results}


@router.get("/search")
def semantic_memory_search(
    q: str = Query(..., min_length=1),
    media_kind: Optional[str] = None,
    collection: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Strictly restrict search to chunks owned by current_user
    chunks = (
        db.query(SemanticChunk)
        .filter(SemanticChunk.module == "echo", SemanticChunk.owner_id == current_user.id)
        .all()
    )
    if not chunks:
        return {"query": q, "results": []}

    hits = vector_store.search(
        db,
        query=q,
        current_user_id=current_user.id,
        modules=["echo"],
        include_private_owned=True,
        limit=20,
    )
    # Double-enforce ownership boundary
    results = []
    for hit in hits:
        mem = db.query(Memory).filter(Memory.id == hit["ref_id"], Memory.owner_id == current_user.id).first()
        if not mem:
            continue
        asset = db.query(MediaAsset).filter(MediaAsset.id == mem.media_asset_id).first()
        if media_kind and asset and asset.media_kind != media_kind:
            continue
        if collection and mem.personal_collection != collection:
            continue
        transcript = db.query(Transcript).filter(Transcript.memory_id == mem.id).first()
        results.append(
            {
                "score": hit["score"],
                "matched_excerpt": hit["text"][:280],
                "timestamp_sec": hit["timestamp_sec"],
                "memory": _serialize_memory(mem, asset, transcript, current_user.id),
            }
        )
    return {"query": q, "results": results}


@router.get("/timeline")
def memory_timeline(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    memories = (
        db.query(Memory)
        .filter(Memory.owner_id == current_user.id)
        .order_by(Memory.captured_at.desc().nullslast(), Memory.created_at.desc())
        .all()
    )
    timeline = []
    for m in memories:
        asset = db.query(MediaAsset).filter(MediaAsset.id == m.media_asset_id).first()
        dt = m.captured_at or m.created_at
        timeline.append(
            {
                "id": m.id,
                "title": m.title,
                "year": dt.year,
                "month": dt.strftime("%B %Y"),
                "personal_collection": m.personal_collection,
                "location_label": m.location_label,
                "media_kind": asset.media_kind if asset else "unknown",
                "signed_url": storage_service.build_signed_url(asset.id, current_user.id) if asset else None,
            }
        )
    return {"timeline": timeline}


@router.put("/memories/{memory_id}")
def update_memory(
    memory_id: str,
    payload: MemoryUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mem = db.query(Memory).filter(Memory.id == memory_id, Memory.owner_id == current_user.id).first()
    if not mem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")
    if payload.title is not None:
        mem.title = payload.title.strip()
    if payload.description is not None:
        mem.description = payload.description
    if payload.personal_collection is not None:
        mem.personal_collection = payload.personal_collection
    if payload.location_label is not None:
        mem.location_label = payload.location_label
    if payload.people_labels is not None:
        mem.people_labels_json = json.dumps(payload.people_labels)
    if payload.topics is not None:
        mem.topics_json = json.dumps(payload.topics)
    if payload.private_notes is not None:
        mem.private_notes = payload.private_notes
    if payload.visibility in ("private", "shared_link"):
        mem.visibility = payload.visibility
    db.commit()
    asset = db.query(MediaAsset).filter(MediaAsset.id == mem.media_asset_id).first()
    transcript = db.query(Transcript).filter(Transcript.memory_id == mem.id).first()
    return _serialize_memory(mem, asset, transcript, current_user.id)


@router.delete("/memories/{memory_id}")
def delete_memory(memory_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mem = db.query(Memory).filter(Memory.id == memory_id, Memory.owner_id == current_user.id).first()
    if not mem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")
    asset = db.query(MediaAsset).filter(MediaAsset.id == mem.media_asset_id).first()
    db.query(SemanticChunk).filter(SemanticChunk.module == "echo", SemanticChunk.ref_id == mem.id).delete()
    db.delete(mem)
    if asset:
        storage_service.delete_file(asset.stored_path)
        db.delete(asset)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="echo_memory.deleted",
        entity_type="memory",
        entity_id=memory_id,
        summary="Owner permanently deleted private memory and media asset",
    )
    db.commit()
    return {"deleted": True}


@router.get("/media/{asset_id}")
def stream_private_media(asset_id: str, token: str = Query(...), db: Session = Depends(get_db)):
    owner_id = verify_media_token(token, expected_asset_id=asset_id)
    if not owner_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired signed media URL.")
    asset = db.query(MediaAsset).filter(MediaAsset.id == asset_id, MediaAsset.owner_id == owner_id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media asset not found.")
    return FileResponse(asset.stored_path, media_type=asset.mime_type, filename=asset.original_filename)
