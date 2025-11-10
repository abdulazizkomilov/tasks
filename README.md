# Python Developer Tasks

---

### 1. Build a Log Analyzer
Write a script that reads a large web server log file, counts unique IPs, finds the top 10 requested endpoints, and computes requests per hour. Optimize for memory efficiency and handle streaming input.

---

### 2. REST API for Currency Conversion
Create a Django or FastAPI service with one endpoint /convert that converts amounts between currencies using an external API (e.g., exchangeratesapi.io). Cache responses for 30 minutes and handle API downtime gracefully.


---

### 3. JSON Data Validator and Transformer
Write a Python function that validates nested JSON structures against a schema and transforms them into a flat CSV format. Implement custom validation errors and recursion handling.


---

### 4. Asynchronous Web Scraper
Build an async Python script using aiohttp and asyncio that scrapes 1000+ URLs, extracts titles and metadata, and stores results in SQLite or PostgreSQL. Implement concurrency limiters and retry logic.


---

### 5. Transactional Order Processor
Design Django models for Order, Customer, and Payment. Implement a REST API to process orders atomically — either all steps succeed or rollback. Use select_for_update to avoid race conditions.


---

### 6. Celery Task Queue Challenge
Implement a Django background task that processes files asynchronously. Track task progress in DB, allow cancel/retry, and expose API endpoints to monitor status.


---

### 7. Performance Optimization – N+1 Killer
Given existing Django views that load related models inefficiently, analyze query count and optimize using select_related, prefetch_related, and annotations. Demonstrate query count reduction with django-debug-toolbar.


---

### 8. File Upload Service with Chunking
Implement a REST API that allows large file uploads in chunks (e.g., 10MB). Support resumable uploads, file integrity validation (checksum), and background merge task.


---

### 9. HMAC-Signed Webhook Receiver
Build a secure endpoint that verifies HMAC signatures for incoming webhook events, ensuring idempotent writes and logging of duplicate or invalid signatures.


---

### 10. Complex SQL Reporting Task
Write an ORM query (or raw SQL) that produces a monthly revenue breakdown per customer, including total orders, average check, and returning customer ratio. Use annotate, aggregate, and conditional expressions efficiently.
