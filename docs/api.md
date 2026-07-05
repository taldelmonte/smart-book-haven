# Smart Book Haven — API Reference

This document comprehensively describes all HTTP endpoints exposed by the FastAPI application gateway defined in `backend/main.py`. The API follows the **CQRS** pattern: read operations use GET routes under `/api/`, and write operations use POST routes that append domain events to the event store.

**Base URL:** `http://localhost:8000` (default Uvicorn development server)

**API Version:** `1.0.0`

**OpenAPI Title:** Smart Book Haven API

---

## 1. General Information

### 1.1 CORS Configuration

The gateway enables Cross-Origin Resource Sharing to allow the PySide6 desktop client to communicate with the backend:

| Setting | Value |
| :--- | :--- |
| **Allowed Origins** | `*` (all origins) |
| **Allowed Methods** | `*` (all HTTP methods) |
| **Allowed Headers** | `*` (all headers) |
| **Allow Credentials** | `true` |

### 1.2 Content Type

All endpoints accept and return **JSON** (`application/json`) unless otherwise noted.

### 1.3 Authentication

No authentication middleware is currently enforced on these endpoints. Future milestones will require session tokens for protected command routes (see `FEATURES.md` §2).

---

## 2. Endpoint Summary

| Method | Path | CQRS Role | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Health check | Returns API gateway status |
| `GET` | `/api/books` | Query (read) | Retrieves the book catalog (placeholder) |
| `POST` | `/api/books` | Command (write) | Creates a new book, appends `BookCreated` event, projects to `BooksView` |

---

## 3. Endpoint Details

### 3.1 Health Check

Returns the operational status of the API gateway. Use this endpoint to verify that the backend service is running before the PySide6 client initiates catalog operations.

#### Request

```
GET /
```

**Path Parameters:** None

**Query Parameters:** None

**Request Body:** None

#### Response

**Status Code:** `200 OK`

**Response Body:**

```json
{
  "status": "healthy",
  "system": "Smart Book Haven Core API",
  "architecture": "CQRS & Event Sourcing Ready"
}
```

| Field | Type | Description |
| :--- | :--- | :--- |
| `status` | string | Health indicator (`"healthy"`) |
| `system` | string | Human-readable system name |
| `architecture` | string | Architectural readiness label |

#### Example

```bash
curl -X GET http://localhost:8000/
```

```json
{
  "status": "healthy",
  "system": "Smart Book Haven Core API",
  "architecture": "CQRS & Event Sourcing Ready"
}
```

---

### 3.2 List Books (Query Pathway)

Placeholder endpoint representing the **Query Pathway** for read operations. In production, this route will query the denormalized `BooksView` table on Somee.com. Currently returns static mock data for frontend integration testing.

#### Request

```
GET /api/books
```

**Path Parameters:** None

**Query Parameters:** None *(future: `title`, `author`, `genre` filters per `SKILLS/book_catalog_management.md`)*

**Request Body:** None

#### Response

**Status Code:** `200 OK`

**Response Body:**

```json
{
  "books": [
    {
      "id": "mock-uuid-1",
      "title": "The Hobbit",
      "author": "J.R.R. Tolkien",
      "available": 5
    },
    {
      "id": "mock-uuid-2",
      "title": "1984",
      "author": "George Orwell",
      "available": 3
    }
  ]
}
```

| Field | Type | Description |
| :--- | :--- | :--- |
| `books` | array | List of book objects |
| `books[].id` | string | Unique book identifier (UUID string) |
| `books[].title` | string | Book title |
| `books[].author` | string | Author name |
| `books[].available` | integer | Number of available copies for borrowing |

#### Example

```bash
curl -X GET http://localhost:8000/api/books
```

---

### 3.3 Create Book (Command Pathway)

Live **Command Pathway** endpoint. Validates input via Pydantic, generates a new aggregate UUID, appends a `BookCreated` event to the `Events` table, and projects the book into `BooksView` within a single SQL transaction.

#### Request

```
POST /api/books
```

**Path Parameters:** None

**Query Parameters:** None

**Request Body:**

A JSON object validated by `CreateBookRequest` (aligned with `docs/database.md` and `FEATURES.md`):

```json
{
  "title": "The Hobbit",
  "author": "J.R.R. Tolkien",
  "genre": "Fantasy",
  "isbn": "9780547928227",
  "publication_year": 1937,
  "total_copies": 5
}
```

| Field | Type | Required | Validation | Description |
| :--- | :--- | :--- | :--- | :--- |
| `title` | string | Yes | 1–255 chars | Book title |
| `author` | string | Yes | 1–255 chars | Author name |
| `genre` | string | Yes | 1–100 chars | Genre category |
| `isbn` | string | Yes | 1–20 chars, unique in `BooksView` | International Standard Book Number |
| `publication_year` | integer | Yes | 1000–2100 | Year of publication (stored in `EventData` only) |
| `total_copies` | integer | Yes | ≥ 1 | Total library copies; `AvailableCopies` initialized to this value |

#### Response

**Status Code:** `201 Created`

**Response Body:**

```json
{
  "status": "success",
  "event_id": 42,
  "aggregate_id": "550e8400-e29b-41d4-a716-446655440000",
  "event_type": "BookCreated",
  "message": "Book 'The Hobbit' created and event appended."
}
```

| Field | Type | Description |
| :--- | :--- | :--- |
| `status` | string | Operation outcome (`"success"`) |
| `event_id` | integer | Auto-generated BIGINT from the `Events` table |
| `aggregate_id` | string (UUID) | Book aggregate identifier (`BookId` in `BooksView`) |
| `event_type` | string | Domain event type (`"BookCreated"`) |
| `message` | string | Human-readable confirmation including the submitted book title |

#### Error Responses

| Status Code | Condition | Response Body |
| :--- | :--- | :--- |
| `422 Unprocessable Entity` | Missing or invalid request fields | FastAPI validation error detail |
| `409 Conflict` | Duplicate ISBN in `BooksView` | `{"detail": "ISBN already exists"}` |
| `503 Service Unavailable` | Database connection or query failure | `{"detail": "Database operation failed"}` |

#### Example

```bash
curl -X POST http://localhost:8000/api/books \
  -H "Content-Type: application/json" \
  -d '{
    "title": "The Hobbit",
    "author": "J.R.R. Tolkien",
    "genre": "Fantasy",
    "isbn": "9780547928227",
    "publication_year": 1937,
    "total_copies": 5
  }'
```

```json
{
  "status": "success",
  "event_id": 42,
  "aggregate_id": "550e8400-e29b-41d4-a716-446655440000",
  "event_type": "BookCreated",
  "message": "Book 'The Hobbit' created and event appended."
}
```

---

## 4. Error Responses

| Status Code | Condition | Applies To |
| :--- | :--- | :--- |
| `422 Unprocessable Entity` | Malformed JSON or failed Pydantic validation | `POST /api/books` |
| `409 Conflict` | Duplicate ISBN constraint violation | `POST /api/books` |
| `503 Service Unavailable` | Database connection/query failure or missing `backend/.env` configuration | `POST /api/books` |
| `405 Method Not Allowed` | Unsupported HTTP method on a defined path | All routes |
| `404 Not Found` | Request to an undefined route | All routes |

Standard error envelope:

```json
{
  "detail": "Error description"
}
```

---

## 5. Interactive Documentation

When the FastAPI server is running, auto-generated interactive documentation is available at:

| URL | Format |
| :--- | :--- |
| `http://localhost:8000/docs` | Swagger UI |
| `http://localhost:8000/redoc` | ReDoc |

---

## 6. Related Documentation

| Document | Description |
| :--- | :--- |
| `backend/main.py` | Source of truth for endpoint definitions |
| `ARCHITECTURE.md` | CQRS command and query pathway architecture |
| `docs/database.md` | Event store and read model schema |
| `SKILLS/book_catalog_management.md` | Detailed book catalog management workflow |
