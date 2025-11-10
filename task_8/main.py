import hashlib
import json
import shutil

from typing import Optional
from pathlib import Path
from datetime import datetime
from pydantic import BaseModel
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks

app = FastAPI(title="File Upload Service with Chunking", version="1.0.0")


UPLOAD_DIR = Path("uploads")
CHUNKS_DIR = UPLOAD_DIR / "chunks"
METADATA_DIR = UPLOAD_DIR / "metadata"
CHUNK_SIZE = 10 * 1024 * 1024  # 10MB


UPLOAD_DIR.mkdir(exist_ok=True)
CHUNKS_DIR.mkdir(exist_ok=True)
METADATA_DIR.mkdir(exist_ok=True)

executor = ThreadPoolExecutor(max_workers=4)


class UploadMetadata(BaseModel):
    upload_id: str
    filename: str
    total_size: int
    total_chunks: int
    chunk_size: int
    uploaded_chunks: list[int]
    checksum: Optional[str] = None
    status: str  # "uploading", "merging", "completed", "failed"
    created_at: str
    updated_at: str


def get_metadata_path(upload_id: str) -> Path:
    """Get path to metadata file for an upload"""
    return METADATA_DIR / f"{upload_id}.json"


def load_metadata(upload_id: str) -> Optional[UploadMetadata]:
    """Load upload metadata from file"""
    metadata_path = get_metadata_path(upload_id)
    if not metadata_path.exists():
        return None
    
    with open(metadata_path, "r") as f:
        data = json.load(f)
    return UploadMetadata(**data)


def save_metadata(metadata: UploadMetadata):
    """Save upload metadata to file"""
    metadata_path = get_metadata_path(upload_id=metadata.upload_id)
    with open(metadata_path, "w") as f:
        json.dump(metadata.dict(), f, indent=2)


def get_chunk_path(upload_id: str, chunk_index: int) -> Path:
    """Get path to a specific chunk file"""
    return CHUNKS_DIR / f"{upload_id}_chunk_{chunk_index}"


def calculate_file_checksum(file_path: Path) -> str:
    """Calculate SHA256 checksum of a file"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def merge_chunks(upload_id: str, filename: str, total_chunks: int, expected_checksum: Optional[str] = None):
    """Merge all chunks into final file"""
    try:
        metadata = load_metadata(upload_id)
        if not metadata:
            raise ValueError(f"Metadata not found for upload_id: {upload_id}")
        
        metadata.status = "merging"
        metadata.updated_at = datetime.utcnow().isoformat()
        save_metadata(metadata)
        
        final_path = UPLOAD_DIR / filename
        
        with open(final_path, "wb") as final_file:
            for chunk_index in range(total_chunks):
                chunk_path = get_chunk_path(upload_id, chunk_index)
                if not chunk_path.exists():
                    raise FileNotFoundError(f"Chunk {chunk_index} not found")
                
                with open(chunk_path, "rb") as chunk_file:
                    shutil.copyfileobj(chunk_file, final_file)
        
        if expected_checksum:
            actual_checksum = calculate_file_checksum(final_path)
            if actual_checksum != expected_checksum:
                final_path.unlink()
                metadata.status = "failed"
                metadata.updated_at = datetime.utcnow().isoformat()
                save_metadata(metadata)
                raise ValueError(f"Checksum mismatch. Expected: {expected_checksum}, Got: {actual_checksum}")
        
        for chunk_index in range(total_chunks):
            chunk_path = get_chunk_path(upload_id, chunk_index)
            if chunk_path.exists():
                chunk_path.unlink()
        
        metadata.status = "completed"
        metadata.updated_at = datetime.utcnow().isoformat()
        if expected_checksum:
            metadata.checksum = expected_checksum
        save_metadata(metadata)
        
        print(f"Successfully merged file: {filename} (upload_id: {upload_id})")
        
    except Exception as e:
        metadata = load_metadata(upload_id)
        if metadata:
            metadata.status = "failed"
            metadata.updated_at = datetime.utcnow().isoformat()
            save_metadata(metadata)
        print(f"Error merging chunks for {upload_id}: {str(e)}")
        raise


@app.post("/upload/init")
async def init_upload(
    filename: str = Form(...),
    total_size: int = Form(...),
    checksum: Optional[str] = Form(None),
    chunk_size: int = Form(CHUNK_SIZE)
):
    """Initialize a new chunked upload"""
    import uuid
    upload_id = str(uuid.uuid4())
    
    total_chunks = (total_size + chunk_size - 1) // chunk_size  # Ceiling division
    
    metadata = UploadMetadata(
        upload_id=upload_id,
        filename=filename,
        total_size=total_size,
        total_chunks=total_chunks,
        chunk_size=chunk_size,
        uploaded_chunks=[],
        checksum=checksum,
        status="uploading",
        created_at=datetime.utcnow().isoformat(),
        updated_at=datetime.utcnow().isoformat()
    )
    
    save_metadata(metadata)
    
    return {
        "upload_id": upload_id,
        "total_chunks": total_chunks,
        "chunk_size": chunk_size
    }


@app.post("/upload/chunk")
async def upload_chunk(
    upload_id: str = Form(...),
    chunk_index: int = Form(...),
    chunk_checksum: Optional[str] = Form(None),
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """Upload a single chunk"""
    metadata = load_metadata(upload_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    if metadata.status not in ["uploading", "failed"]:
        raise HTTPException(status_code=400, detail=f"Cannot upload chunk. Upload status: {metadata.status}")
    
    if chunk_index < 0 or chunk_index >= metadata.total_chunks:
        raise HTTPException(status_code=400, detail=f"Invalid chunk_index. Must be between 0 and {metadata.total_chunks - 1}")
    
    if chunk_index in metadata.uploaded_chunks:
        return {
            "message": "Chunk already uploaded",
            "upload_id": upload_id,
            "chunk_index": chunk_index
        }
    
    chunk_path = get_chunk_path(upload_id, chunk_index)
    
    try:
        with open(chunk_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        if chunk_checksum:
            actual_checksum = calculate_file_checksum(chunk_path)
            if actual_checksum != chunk_checksum:
                chunk_path.unlink()
                raise HTTPException(
                    status_code=400,
                    detail=f"Chunk checksum mismatch. Expected: {chunk_checksum}, Got: {actual_checksum}"
                )
        
        if chunk_index not in metadata.uploaded_chunks:
            metadata.uploaded_chunks.append(chunk_index)
            metadata.uploaded_chunks.sort()
        metadata.updated_at = datetime.utcnow().isoformat()
        save_metadata(metadata)
        
        all_chunks_uploaded = len(metadata.uploaded_chunks) == metadata.total_chunks
        
        response = {
            "message": "Chunk uploaded successfully",
            "upload_id": upload_id,
            "chunk_index": chunk_index,
            "uploaded_chunks": len(metadata.uploaded_chunks),
            "total_chunks": metadata.total_chunks,
            "all_chunks_uploaded": all_chunks_uploaded
        }
        
        if all_chunks_uploaded:
            background_tasks.add_task(
                merge_chunks,
                upload_id=upload_id,
                filename=metadata.filename,
                total_chunks=metadata.total_chunks,
                expected_checksum=metadata.checksum
            )
            response["message"] = "All chunks uploaded. Merge started in background."
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        if chunk_path.exists():
            chunk_path.unlink()
        raise HTTPException(status_code=500, detail=f"Error uploading chunk: {str(e)}")


@app.get("/upload/status/{upload_id}")
async def get_upload_status(upload_id: str):
    """Get the status of an upload"""
    metadata = load_metadata(upload_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    return {
        "upload_id": upload_id,
        "filename": metadata.filename,
        "status": metadata.status,
        "uploaded_chunks": len(metadata.uploaded_chunks),
        "total_chunks": metadata.total_chunks,
        "total_size": metadata.total_size,
        "progress": (len(metadata.uploaded_chunks) / metadata.total_chunks * 100) if metadata.total_chunks > 0 else 0,
        "missing_chunks": [i for i in range(metadata.total_chunks) if i not in metadata.uploaded_chunks],
        "checksum": metadata.checksum,
        "created_at": metadata.created_at,
        "updated_at": metadata.updated_at
    }


@app.get("/upload/resume/{upload_id}")
async def get_resume_info(upload_id: str):
    """Get information needed to resume an upload"""
    metadata = load_metadata(upload_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    if metadata.status == "completed":
        return {
            "upload_id": upload_id,
            "status": "completed",
            "message": "Upload already completed"
        }
    
    missing_chunks = [i for i in range(metadata.total_chunks) if i not in metadata.uploaded_chunks]
    
    return {
        "upload_id": upload_id,
        "filename": metadata.filename,
        "status": metadata.status,
        "uploaded_chunks": metadata.uploaded_chunks,
        "missing_chunks": missing_chunks,
        "total_chunks": metadata.total_chunks,
        "chunk_size": metadata.chunk_size,
        "total_size": metadata.total_size
    }


@app.post("/upload/complete/{upload_id}")
async def complete_upload(upload_id: str, background_tasks: BackgroundTasks):
    """Manually trigger merge if all chunks are uploaded"""
    metadata = load_metadata(upload_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    if metadata.status == "completed":
        return {
            "message": "Upload already completed",
            "upload_id": upload_id
        }
    
    if len(metadata.uploaded_chunks) != metadata.total_chunks:
        missing = [i for i in range(metadata.total_chunks) if i not in metadata.uploaded_chunks]
        raise HTTPException(
            status_code=400,
            detail=f"Not all chunks uploaded. Missing chunks: {missing}"
        )
    
    # Trigger merge
    background_tasks.add_task(
        merge_chunks,
        upload_id=upload_id,
        filename=metadata.filename,
        total_chunks=metadata.total_chunks,
        expected_checksum=metadata.checksum
    )
    
    return {
        "message": "Merge started in background",
        "upload_id": upload_id
    }


@app.delete("/upload/{upload_id}")
async def cancel_upload(upload_id: str):
    """Cancel and clean up an upload"""
    metadata = load_metadata(upload_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    for chunk_index in metadata.uploaded_chunks:
        chunk_path = get_chunk_path(upload_id, chunk_index)
        if chunk_path.exists():
            chunk_path.unlink()
    
    metadata_path = get_metadata_path(upload_id)
    if metadata_path.exists():
        metadata_path.unlink()
    
    final_path = UPLOAD_DIR / metadata.filename
    if final_path.exists():
        final_path.unlink()
    
    return {
        "message": "Upload cancelled and cleaned up",
        "upload_id": upload_id
    }


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "File Upload Service with Chunking",
        "version": "1.0.0",
        "endpoints": {
            "POST /upload/init": "Initialize a new chunked upload",
            "POST /upload/chunk": "Upload a single chunk",
            "GET /upload/status/{upload_id}": "Get upload status",
            "GET /upload/resume/{upload_id}": "Get resume information",
            "POST /upload/complete/{upload_id}": "Manually trigger merge",
            "DELETE /upload/{upload_id}": "Cancel and clean up upload"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

