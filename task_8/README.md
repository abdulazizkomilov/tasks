# File Upload Service with Chunking

A FastAPI-based REST API service that supports large file uploads in chunks with resumable uploads, file integrity validation (checksum), and background merge tasks.

## Features

- **Chunked Uploads**: Upload large files in 10MB chunks (configurable)
- **Resumable Uploads**: Resume interrupted uploads by tracking uploaded chunks
- **File Integrity Validation**: SHA256 checksum validation for both individual chunks and final file
- **Background Merge**: Automatic background task to merge chunks into final file
- **Upload Status Tracking**: Monitor upload progress and status

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Service

```bash
python main.py
```

Or using uvicorn directly:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

API documentation (Swagger UI) is available at `http://localhost:8000/docs`

## API Endpoints

### 1. Initialize Upload
**POST** `/upload/init`

Initialize a new chunked upload session.

**Form Data:**
- `filename` (string, required): Name of the file to upload
- `total_size` (integer, required): Total size of the file in bytes
- `checksum` (string, optional): SHA256 checksum of the complete file
- `chunk_size` (integer, optional): Size of each chunk in bytes (default: 10MB)

**Response:**
```json
{
  "upload_id": "uuid-string",
  "total_chunks": 5,
  "chunk_size": 10485760
}
```

### 2. Upload Chunk
**POST** `/upload/chunk`

Upload a single chunk of the file.

**Form Data:**
- `upload_id` (string, required): Upload session ID from init
- `chunk_index` (integer, required): Index of the chunk (0-based)
- `chunk_checksum` (string, optional): SHA256 checksum of the chunk
- `file` (file, required): The chunk file data

**Response:**
```json
{
  "message": "Chunk uploaded successfully",
  "upload_id": "uuid-string",
  "chunk_index": 0,
  "uploaded_chunks": 1,
  "total_chunks": 5,
  "all_chunks_uploaded": false
}
```

### 3. Get Upload Status
**GET** `/upload/status/{upload_id}`

Get the current status and progress of an upload.

**Response:**
```json
{
  "upload_id": "uuid-string",
  "filename": "example.zip",
  "status": "uploading",
  "uploaded_chunks": 3,
  "total_chunks": 5,
  "total_size": 52428800,
  "progress": 60.0,
  "missing_chunks": [1, 4],
  "checksum": "abc123...",
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:05:00"
}
```

**Status values:**
- `uploading`: Chunks are being uploaded
- `merging`: All chunks uploaded, merging in progress
- `completed`: File successfully merged and ready
- `failed`: Upload or merge failed

### 4. Get Resume Information
**GET** `/upload/resume/{upload_id}`

Get information needed to resume an interrupted upload.

**Response:**
```json
{
  "upload_id": "uuid-string",
  "filename": "example.zip",
  "status": "uploading",
  "uploaded_chunks": [0, 2, 3],
  "missing_chunks": [1, 4],
  "total_chunks": 5,
  "chunk_size": 10485760,
  "total_size": 52428800
}
```

### 5. Complete Upload
**POST** `/upload/complete/{upload_id}`

Manually trigger the merge process if all chunks are uploaded.

**Response:**
```json
{
  "message": "Merge started in background",
  "upload_id": "uuid-string"
}
```

### 6. Cancel Upload
**DELETE** `/upload/{upload_id}`

Cancel an upload and clean up all associated files and metadata.

**Response:**
```json
{
  "message": "Upload cancelled and cleaned up",
  "upload_id": "uuid-string"
}
```

## Configuration

You can modify the following constants in `main.py`:

- `CHUNK_SIZE`: Default chunk size (default: 10MB)
- `UPLOAD_DIR`: Directory for uploads (default: "uploads")
- `CHUNKS_DIR`: Directory for chunk files (default: "uploads/chunks")
- `METADATA_DIR`: Directory for metadata files (default: "uploads/metadata")

## Error Handling

The API handles various error scenarios:

- Invalid upload session (404)
- Invalid chunk index (400)
- Checksum mismatch (400)
- Missing chunks during merge (500)
- File system errors (500)

## Notes

- Chunks are stored temporarily and automatically deleted after successful merge
- Failed uploads can be resumed by checking the resume endpoint
- The merge process runs in the background and doesn't block the API response
- All timestamps are in UTC ISO format


---

## 🧪 Testing the Service

### Quick Test with Example Client

The easiest way to test the service is using the provided example client script. It handles the entire upload process automatically, including chunking, checksum calculation, and progress monitoring.

**Prerequisites:**
- Make sure the FastAPI server is running (`python main.py`)
- Have a test file ready (or use the provided example file)

**Run the test:**

```bash
python example_client.py Big-Archive-System-Design.pdf.zip
```

**What the client does:**
1. ✅ Calculates the file's SHA256 checksum
2. ✅ Initializes the upload session
3. ✅ Splits the file into chunks and uploads each one
4. ✅ Validates chunk checksums during upload
5. ✅ Monitors the merge process until completion
6. ✅ Displays real-time progress and final status

**Example output:**
```
Preparing to upload: Big-Archive-System-Design.pdf.zip (234097 bytes)
Calculating file checksum...
File checksum: abc123def456...

1. Initializing upload...
   Upload ID: c88b765f-62ac-4d5b-8385-c3eaab430876
   Total chunks: 1

2. Uploading 1 chunks...
   Chunk 1/1 (100.0%): All chunks uploaded. Merge started in background.

3. Checking final status...
   Status: merging, Progress: 100.0%
   Status: completed, Progress: 100.0%

✓ Upload completed successfully!
  File: Big-Archive-System-Design.pdf.zip
  Checksum: abc123def456...
```

### Custom Chunk Size

You can specify a custom chunk size (in MB) as the second argument:

```bash
python example_client.py your_file.zip 5  # 5MB chunks
python example_client.py your_file.zip 20 # 20MB chunks
```

### Manual Testing with cURL

For more control, you can test individual endpoints manually:

```bash
# 1. Initialize upload
UPLOAD_ID=$(curl -s -X POST "http://localhost:8000/upload/init" \
  -F "filename=test.zip" \
  -F "total_size=52428800" \
  -F "checksum=your_sha256_checksum" | jq -r '.upload_id')

# 2. Upload chunk 0
curl -X POST "http://localhost:8000/upload/chunk" \
  -F "upload_id=$UPLOAD_ID" \
  -F "chunk_index=0" \
  -F "file=@chunk_0.bin"

# 3. Check status
curl "http://localhost:8000/upload/status/$UPLOAD_ID" | jq
```

### Interactive API Documentation

For the best testing experience, visit the interactive Swagger UI:

🌐 **http://localhost:8000/docs**

This provides a user-friendly interface to test all endpoints directly from your browser!
