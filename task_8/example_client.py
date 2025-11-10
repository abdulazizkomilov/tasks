"""
Example client for testing the chunked file upload service
"""
import requests
import hashlib
import os
from pathlib import Path


def calculate_checksum(file_path):
    """Calculate SHA256 checksum of a file"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def upload_file_in_chunks(file_path, base_url="http://localhost:8000", chunk_size=10*1024*1024):
    """
    Upload a file in chunks to the upload service
    
    Args:
        file_path: Path to the file to upload
        base_url: Base URL of the upload service
        chunk_size: Size of each chunk in bytes (default: 10MB)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    
    filename = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)
    
    print(f"Preparing to upload: {filename} ({file_size} bytes)")
    
    # Calculate file checksum
    print("Calculating file checksum...")
    file_checksum = calculate_checksum(file_path)
    print(f"File checksum: {file_checksum}")
    
    # Initialize upload
    print("\n1. Initializing upload...")
    init_response = requests.post(
        f"{base_url}/upload/init",
        data={
            "filename": filename,
            "total_size": file_size,
            "checksum": file_checksum,
            "chunk_size": chunk_size
        }
    )
    init_response.raise_for_status()
    init_data = init_response.json()
    upload_id = init_data["upload_id"]
    total_chunks = init_data["total_chunks"]
    
    print(f"   Upload ID: {upload_id}")
    print(f"   Total chunks: {total_chunks}")
    
    # Upload chunks
    print(f"\n2. Uploading {total_chunks} chunks...")
    with open(file_path, "rb") as f:
        for chunk_index in range(total_chunks):
            chunk_data = f.read(chunk_size)
            chunk_checksum = hashlib.sha256(chunk_data).hexdigest()
            
            response = requests.post(
                f"{base_url}/upload/chunk",
                data={
                    "upload_id": upload_id,
                    "chunk_index": chunk_index,
                    "chunk_checksum": chunk_checksum
                },
                files={"file": (f"chunk_{chunk_index}", chunk_data)}
            )
            response.raise_for_status()
            result = response.json()
            
            progress = (chunk_index + 1) / total_chunks * 100
            print(f"   Chunk {chunk_index + 1}/{total_chunks} ({progress:.1f}%): {result['message']}")
    
    # Wait a bit for merge to start
    import time
    time.sleep(1)
    
    # Check final status
    print("\n3. Checking final status...")
    max_attempts = 30
    for attempt in range(max_attempts):
        status_response = requests.get(f"{base_url}/upload/status/{upload_id}")
        status_response.raise_for_status()
        status = status_response.json()
        
        print(f"   Status: {status['status']}, Progress: {status['progress']:.1f}%")
        
        if status['status'] == 'completed':
            print(f"\n✓ Upload completed successfully!")
            print(f"  File: {status['filename']}")
            print(f"  Checksum: {status['checksum']}")
            break
        elif status['status'] == 'failed':
            print(f"\n✗ Upload failed!")
            break
        
        if attempt < max_attempts - 1:
            time.sleep(1)
    else:
        print(f"\n⚠ Upload still in progress after {max_attempts} seconds")
    
    return upload_id


def resume_upload(upload_id, base_url="http://localhost:8000", chunk_size=10*1024*1024):
    """
    Resume an interrupted upload
    
    Args:
        upload_id: The upload ID to resume
        base_url: Base URL of the upload service
        chunk_size: Size of each chunk in bytes
    """
    print(f"Resuming upload: {upload_id}")
    
    # Get resume information
    resume_response = requests.get(f"{base_url}/upload/resume/{upload_id}")
    resume_response.raise_for_status()
    resume_data = resume_response.json()
    
    if resume_data['status'] == 'completed':
        print("Upload already completed!")
        return
    
    print(f"Missing chunks: {resume_data['missing_chunks']}")
    print(f"File: {resume_data['filename']}")
    
    # Note: In a real scenario, you would need to re-read the file
    # and upload only the missing chunks. This is a simplified example.
    print("To resume, you need to re-upload the missing chunks using the original file.")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python example_client.py <file_path> [chunk_size_mb]")
        print("Example: python example_client.py large_file.zip 10")
        sys.exit(1)
    
    file_path = sys.argv[1]
    chunk_size_mb = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    chunk_size = chunk_size_mb * 1024 * 1024
    
    try:
        upload_id = upload_file_in_chunks(file_path, chunk_size=chunk_size)
        print(f"\nUpload ID: {upload_id}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

