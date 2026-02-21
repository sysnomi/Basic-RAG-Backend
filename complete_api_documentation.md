# RAG Chatbot API Documentation

## Base URL
```
http://localhost:5000
```

## Overview
This API provides endpoints for a Retrieval-Augmented Generation (RAG) chatbot that can process documents, store them in a vector database, and provide intelligent responses based on the stored knowledge.

---

## 📋 Table of Contents
1. [Health & Status](#health--status)
2. [Document Management](#document-management)
3. [Chat & Conversation](#chat--conversation)
4. [File Upload & Processing](#file-upload--processing)
5. [Retrieval & Search](#retrieval--search)
6. [File Serving](#file-serving)
7. [Error Handling](#error-handling)
8. [Response Formats](#response-formats)

---

## 🔍 Health & Status

### GET /health
Check if the API is running and healthy.

**Request:**
- **Method:** GET
- **Headers:** None required

**Response:**
```json
{
    "status": "healthy",
    "timestamp": "2025-07-28T12:30:45.123456",
    "service": "RAG Chatbot API"
}
```

**cURL Example:**
```bash
curl -X GET http://localhost:5000/health
```

---

### GET /collection_info
Get information about the document collection in the vector database.

**Request:**
- **Method:** GET
- **Headers:** None required

**Response:**
```json
{
    "collection_name": "documents",
    "document_count": 157,
    "database_path": "./data/chroma_db"
}
```

**cURL Example:**
```bash
curl -X GET http://localhost:5000/collection_info
```

---

## 📄 Document Management

### POST /add_document
Add a single document to the vector store.

**Request:**
- **Method:** POST
- **Headers:** `Content-Type: application/json`
- **Body:**
```json
{
    "text": "Your document content here",
    "metadata": {
        "source": "manual_input",
        "category": "information",
        "author": "John Doe",
        "tags": "important, reference"
    }
}
```

**Response:**
```json
{
    "success": true,
    "doc_id": "550e8400-e29b-41d4-a716-446655440000",
    "message": "Document added successfully"
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/add_document \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Python is a programming language known for its simplicity.",
    "metadata": {
        "source": "tutorial",
        "language": "Python",
        "difficulty": "beginner"
    }
  }'
```

---

### POST /add_documents
Add multiple documents to the vector store in batch.

**Request:**
- **Method:** POST
- **Headers:** `Content-Type: application/json`
- **Body:**
```json
{
    "documents": [
        "First document content",
        "Second document content",
        "Third document content"
    ],
    "metadatas": [
        {"source": "doc1", "category": "tech"},
        {"source": "doc2", "category": "business"},
        {"source": "doc3", "category": "research"}
    ]
}
```

**Response:**
```json
{
    "success": true,
    "doc_ids": [
        "550e8400-e29b-41d4-a716-446655440001",
        "550e8400-e29b-41d4-a716-446655440002",
        "550e8400-e29b-41d4-a716-446655440003"
    ],
    "count": 3,
    "message": "Added 3 documents successfully"
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/add_documents \
  -H "Content-Type: application/json" \
  -d '{
    "documents": [
        "JavaScript is used for web development",
        "SQL is used for database queries"
    ],
    "metadatas": [
        {"language": "JavaScript", "domain": "web"},
        {"language": "SQL", "domain": "database"}
    ]
  }'
```

---

## 💬 Chat & Conversation

### POST /chat
Chat with the RAG bot (non-streaming).

**Request:**
- **Method:** POST
- **Headers:** `Content-Type: application/json`
- **Body:**
```json
{
    "query": "What is Python programming?",
    "conversation_id": "optional-conversation-uuid",
    "n_results": 5
}
```

**Parameters:**
- `query` (required): The user's question or prompt
- `conversation_id` (optional): UUID for conversation context
- `n_results` (optional): Number of relevant documents to retrieve (default: 5)

**Response:**
```json
{
    "success": true,
    "response": "Python is a high-level programming language known for its simplicity and readability. It was created by Guido van Rossum and first released in 1991. Python supports multiple programming paradigms and is widely used in web development, data science, and automation.\n\n---\n**Sources:**\n- [python_guide.pdf](http://localhost:5000/files/a1b2c3d4/python_guide.pdf)",
    "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
    "retrieved_docs_count": 3,
    "context_used": [
        "Python is a high-level programming language...",
        "Python was created by Guido van Rossum..."
    ],
    "source_urls": [
        "[python_guide.pdf](http://localhost:5000/files/a1b2c3d4/python_guide.pdf)"
    ]
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is machine learning?",
    "n_results": 5
  }'
```

---

### POST /chat_stream
Chat with streaming response (real-time word-by-word).

**Request:**
- **Method:** POST
- **Headers:** `Content-Type: application/json`
- **Body:**
```json
{
    "query": "Explain artificial intelligence",
    "conversation_id": "optional-conversation-uuid",
    "n_results": 5
}
```

**Response Format:**
Streaming response with multiple chunks:

```
data: {"type": "metadata", "conversation_id": "uuid", "retrieved_docs_count": 3}

data: {"type": "content", "content": "Artificial"}

data: {"type": "content", "content": " intelligence"}

data: {"type": "content", "content": " is"}

data: {"type": "done", "full_response": "Artificial intelligence is..."}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/chat_stream \
  -H "Content-Type: application/json" \
  -d '{"query": "What is deep learning?"}' \
  --no-buffer
```

---

### POST /chat_sse
Server-Sent Events streaming chat.

**Request:**
- **Method:** POST
- **Headers:** `Content-Type: application/json`
- **Response Type:** `text/event-stream`

Same request/response format as `/chat_stream` but with proper SSE headers.

---

### GET /conversation/{conversation_id}
Get conversation history by ID.

**Request:**
- **Method:** GET
- **URL:** `/conversation/550e8400-e29b-41d4-a716-446655440000`

**Response:**
```json
{
    "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
    "message_count": 4,
    "history": [
        {
            "role": "user",
            "content": "What is Python?"
        },
        {
            "role": "assistant",
            "content": "Python is a programming language..."
        },
        {
            "role": "user",
            "content": "What are its main uses?"
        },
        {
            "role": "assistant",
            "content": "Python is used for web development..."
        }
    ]
}
```

**cURL Example:**
```bash
curl -X GET http://localhost:5000/conversation/550e8400-e29b-41d4-a716-446655440000
```

---

### GET /conversations
List all conversation IDs.

**Request:**
- **Method:** GET

**Response:**
```json
{
    "conversation_ids": [
        "550e8400-e29b-41d4-a716-446655440000",
        "550e8400-e29b-41d4-a716-446655440001"
    ],
    "count": 2
}
```

**cURL Example:**
```bash
curl -X GET http://localhost:5000/conversations
```

---

## 📁 File Upload & Processing

### POST /upload_file
Upload and process a single file.

**Request:**
- **Method:** POST
- **Headers:** None (multipart/form-data)
- **Body:** Form data with file and optional metadata

**Form Fields:**
- `file` (required): File to upload
- `category` (optional): File category
- `tags` (optional): File tags
- `description` (optional): File description

**Supported File Types:**
- PDF (.pdf)
- Word Documents (.docx, .doc)
- Text Files (.txt, .md)
- Excel Files (.xlsx, .xls)
- CSV Files (.csv)

**Response:**
```json
{
    "success": true,
    "message": "File document.pdf processed successfully",
    "file_info": {
        "filename": "document.pdf",
        "file_extension": ".pdf",
        "file_size": 1048576,
        "file_hash": "a1b2c3d4e5f6...",
        "source_url": "http://localhost:5000/files/a1b2c3d4/document.pdf",
        "upload_timestamp": "2025-07-28T12:30:45.123456",
        "total_chunks": 15,
        "processing_status": "completed"
    },
    "chunks_created": 15,
    "documents_added": 15,
    "source_url": "http://localhost:5000/files/a1b2c3d4/document.pdf"
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/upload_file \
  -F "file=@/path/to/document.pdf" \
  -F "category=research" \
  -F "description=Research paper on AI"
```

---

### POST /upload_files
Upload and process multiple files.

**Request:**
- **Method:** POST
- **Headers:** None (multipart/form-data)
- **Body:** Form data with multiple files

**Form Fields:**
- `files` (required): Multiple files to upload
- `category` (optional): Category for all files
- `tags` (optional): Tags for all files

**Response:**
```json
{
    "success": true,
    "total_files_processed": 3,
    "total_chunks_created": 45,
    "total_documents_added": 45,
    "results": [
        {
            "success": true,
            "message": "File doc1.pdf processed successfully",
            "chunks_created": 12,
            "documents_added": 12
        },
        {
            "success": true,
            "message": "File doc2.docx processed successfully",
            "chunks_created": 18,
            "documents_added": 18
        },
        {
            "success": false,
            "filename": "invalid.xyz",
            "error": "File type not allowed"
        }
    ]
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/upload_files \
  -F "files=@/path/to/doc1.pdf" \
  -F "files=@/path/to/doc2.docx" \
  -F "category=research"
```

---

### POST /upload_large_file
Upload large files (same as upload_file but optimized for larger files).

**Request/Response:** Same as `/upload_file`

---

### GET /uploaded_files
Get list of all uploaded files.

**Request:**
- **Method:** GET

**Response:**
```json
{
    "success": true,
    "files": [
        {
            "filename": "document.pdf",
            "file_hash": "a1b2c3d4e5f6...",
            "file_size": 1048576,
            "upload_timestamp": "2025-07-28T12:30:45.123456",
            "total_chunks": 15,
            "source_url": "http://localhost:5000/files/a1b2c3d4/document.pdf"
        }
    ],
    "count": 1
}
```

**cURL Example:**
```bash
curl -X GET http://localhost:5000/uploaded_files
```

---

### GET /file_stats
Get file upload statistics.

**Request:**
- **Method:** GET

**Response:**
```json
{
    "success": true,
    "stats": {
        "total_files": 25,
        "total_chunks": 487,
        "total_size_bytes": 52428800,
        "total_size_mb": 50.0,
        "file_types": {
            ".pdf": 15,
            ".docx": 8,
            ".txt": 2
        }
    }
}
```

**cURL Example:**
```bash
curl -X GET http://localhost:5000/file_stats
```

---

### DELETE /delete_file/{file_hash}
Delete all documents associated with a file.

**Request:**
- **Method:** DELETE
- **URL:** `/delete_file/a1b2c3d4e5f6...`

**Response:**
```json
{
    "success": true,
    "message": "File documents deleted successfully"
}
```

**cURL Example:**
```bash
curl -X DELETE http://localhost:5000/delete_file/a1b2c3d4e5f6abcd1234567890
```

---

## 🔍 Retrieval & Search

### POST /retrieve
Retrieve relevant documents for a query without generating a response.

**Request:**
- **Method:** POST
- **Headers:** `Content-Type: application/json`
- **Body:**
```json
{
    "query": "machine learning algorithms",
    "n_results": 10
}
```

**Response:**
```json
{
    "success": true,
    "query": "machine learning algorithms",
    "results": {
        "documents": [
            "Machine learning is a subset of artificial intelligence...",
            "Common algorithms include decision trees, neural networks..."
        ],
        "metadatas": [
            {
                "source_url": "http://localhost:5000/files/a1b2c3d4/ml_guide.pdf",
                "source_filename": "ml_guide.pdf",
                "chunk_index": 0,
                "total_chunks": 20,
                "category": "education"
            }
        ],
        "distances": [0.25, 0.35]
    }
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/retrieve \
  -H "Content-Type: application/json" \
  -d '{
    "query": "python programming",
    "n_results": 5
  }'
```

---

## 📂 File Serving

### GET /files/{file_hash}/{filename}
Serve/view uploaded files.

**Request:**
- **Method:** GET
- **URL:** `/files/a1b2c3d4/document.pdf`

**Response:** File content (PDF, image, etc.)

**Browser Example:**
```
http://localhost:5000/files/a1b2c3d4/document.pdf
```

---

### GET /download/{file_hash}/{filename}
Force download uploaded files.

**Request:**
- **Method:** GET
- **URL:** `/download/a1b2c3d4/document.pdf`

**Response:** File download

**Browser Example:**
```
http://localhost:5000/download/a1b2c3d4/document.pdf
```

---

## ❌ Error Handling

### Error Response Format
All errors follow this format:

```json
{
    "error": "Description of the error",
    "success": false
}
```

### HTTP Status Codes
- **200**: Success
- **400**: Bad Request (validation error, missing required fields)
- **404**: Not Found (resource doesn't exist)
- **409**: Conflict (duplicate file)
- **413**: Request Entity Too Large (file too big)
- **500**: Internal Server Error

### Common Errors

**400 - Validation Error:**
```json
{
    "error": "Query is required"
}
```

**404 - Not Found:**
```json
{
    "error": "File not found"
}
```

**413 - File Too Large:**
```json
{
    "error": "413 Request Entity Too Large: The data value transmitted exceeds the capacity limit"
}
```

**500 - Internal Server Error:**
```json
{
    "error": "Internal server error"
}
```

---

## 📝 Response Formats

### Success Response
```json
{
    "success": true,
    "data": "...",
    "message": "Operation completed successfully"
}
```

### Error Response
```json
{
    "success": false,
    "error": "Error description"
}
```

### Streaming Response
```
data: {"type": "metadata", "conversation_id": "uuid"}

data: {"type": "content", "content": "text chunk"}

data: {"type": "done", "full_response": "complete response"}
```

---

## 🧪 Testing with Postman

### Environment Setup
Create a Postman environment with:
- **Variable**: `base_url`
- **Value**: `http://localhost:5000`

### Collection Structure
```
RAG Chatbot API/
├── Health & Status/
│   ├── GET Health Check
│   └── GET Collection Info
├── Document Management/
│   ├── POST Add Document
│   └── POST Add Documents Batch
├── Chat & Conversation/
│   ├── POST Chat
│   ├── POST Chat Stream
│   ├── GET Conversation History
│   └── GET All Conversations
├── File Upload/
│   ├── POST Upload File
│   ├── POST Upload Multiple Files
│   ├── GET Uploaded Files
│   ├── GET File Stats
│   └── DELETE Delete File
├── Retrieval/
│   └── POST Retrieve Documents
└── File Serving/
    ├── GET View File
    └── GET Download File
```

### Testing Workflow
1. **Health Check**: Test `/health` endpoint
2. **Add Documents**: Test document addition
3. **Upload Files**: Test file upload
4. **Chat**: Test conversation functionality
5. **Retrieve**: Test document retrieval
6. **File Serving**: Test file access

---

## 🔧 Configuration

### Environment Variables (.env)
```env
OPENAI_API_KEY=sk-your-openai-api-key
CHROMA_DB_PATH=./data/chroma_db
COLLECTION_NAME=documents
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
FLASK_DEBUG=True
MAX_FILE_SIZE=100
BASE_FILE_URL=http://localhost:5000/files/
ENABLE_SOURCE_URLS=True
SERVE_UPLOADED_FILES=True
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
```

### Default Limits
- **Max file size**: 100MB
- **Max conversation history**: 10 messages
- **Default n_results**: 5
- **Default chunk size**: 1000 characters
- **Chunk overlap**: 200 characters

---

## 🚀 Quick Start Testing Script

**Python Test Script:**
```python
import requests
import json

BASE_URL = "http://localhost:5000"

def test_health():
    response = requests.get(f"{BASE_URL}/health")
    print("Health:", response.json())

def test_add_document():
    data = {
        "text": "Python is a programming language",
        "metadata": {"source": "test", "category": "programming"}
    }
    response = requests.post(f"{BASE_URL}/add_document", json=data)
    print("Add Document:", response.json())

def test_chat():
    data = {"query": "What is Python?"}
    response = requests.post(f"{BASE_URL}/chat", json=data)
    print("Chat:", response.json())

def test_all():
    test_health()
    test_add_document()
    test_chat()

if __name__ == "__main__":
    test_all()
```

This comprehensive documentation covers all endpoints with examples, error handling, and testing instructions! 🎯




📋 Complete Coverage:
✅ All Endpoints Documented:

Health & Status (2 endpoints)
Document Management (2 endpoints)
Chat & Conversation (5 endpoints)
File Upload & Processing (6 endpoints)
Retrieval & Search (1 endpoint)
File Serving (2 endpoints)


🧪 Testing Ready:

Complete request/response examples
cURL commands for every endpoint
Postman collection structure
Python test script
Error handling guide

📊 Key Features:

Real examples with actual JSON payloads
Expected responses for each endpoint
HTTP status codes and error formats
File upload examples with form-data
Streaming response formats
Environment configuration

🎯 Quick Testing:

Use the cURL examples - Copy/paste ready
Import into Postman - Follow the collection structure
Run the Python script - Automated testing
Check error scenarios - Complete error handling

git rm -r --cached myFolder

