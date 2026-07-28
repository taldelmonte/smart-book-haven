# Smart Book Haven — API Reference

This document describes the HTTP endpoints exposed by the FastAPI application gateway in `backend/main.py`. The API follows **CQRS**: write operations use POST routes under `/api/commands/`, and read operations use GET routes under `/api/queries/`.

**Base URL:** `http://localhost:8000` (default Uvicorn development server)

**API Version:** `1.0.0`

**OpenAPI Title:** Smart Book Haven API

For backend package layout and event store internals, see `docs/backend.md`.

---

## 1. General Information

### 1.1 CORS Configuration

The gateway enables Cross-Origin Resource Sharing for the PySide6 desktop client:

| Setting | Value |
| :--- | :--- |
| **Allowed Origins** | `*` (all origins) |
| **Allowed Methods** | `*` (all HTTP methods) |
| **Allowed Headers** | `*` (all headers) |
| **Allow Credentials** | `true` |

### 1.2 Content Type

All endpoints accept and return **JSON** (`application/json`) unless otherwise noted.

### 1.3 Authentication

Protected routes require a JWT access token returned by `/api/auth/login` or `/api/auth/register`.

```
Authorization: Bearer <access_token>
```

Role-based access is enforced on command routes, loan/user queries, dashboard queries, and cover uploads.

### 1.4 Database Configuration

Command and query routes require a configured Somee.com SQL Server connection via `backend/.env`. See `backend/.env.example` and `docs/backend.md` §4.

---

## 2. Endpoint Summary

| Method | Path | CQRS Role | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Health check | Returns API gateway status |
| `POST` | `/api/auth/login` | Auth | Authenticates a user and returns a JWT |
| `POST` | `/api/auth/register` | Auth / Command | Registers a Reader or Librarian through `UserRegistered` |
| `GET` | `/api/queries/books` | Query (read) | Lists books from `BooksView` with optional filters |
| `GET` | `/api/queries/dashboard/reader` | Query (read) | Returns personal Reader dashboard statistics |
| `GET` | `/api/queries/dashboard/librarian` | Query (read) | Returns operational Librarian dashboard statistics |
| `GET` | `/api/queries/loans` | Query (read) | Returns personal loans for Readers or all loans for Librarians |
| `GET` | `/api/queries/users` | Query (read) | Lists users for Librarians |
| `POST` | `/api/commands/books` | Command (write) | Creates a book; appends `BookCreated` and projects to `BooksView` |
| `PUT` | `/api/commands/books/{book_id}` | Command (write) | Updates a book; Librarian only |
| `DELETE` | `/api/commands/books/{book_id}` | Command (write) | Deletes a book; Librarian only |
| `POST` | `/api/commands/books/{book_id}/borrow` | Command (write) | Borrows a book for the authenticated Reader |
| `POST` | `/api/commands/loans/{loan_id}/return` | Command (write) | Returns a loan; Reader-own or Librarian-any |
| `POST` | `/api/gateway/images/covers` | Gateway | Uploads a cover image to Cloudinary; Librarian only |

---

## 3. Endpoint Details

### 3.1 Health Check

Returns the operational status of the API gateway.

#### Request

```
GET /
```

**Path Parameters:** None  
**Query Parameters:** None  
**Request Body:** None

#### Response

**Status Code:** `200 OK`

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

---

### 3.2 List Books (Query Pathway)

Reads the denormalized catalog directly from **BooksView**. Supports optional partial-match filters on title, author, and genre.

#### Request

```
GET /api/queries/books
```

**Query Parameters:**

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | string | No | Case-insensitive partial match on title |
| `author` | string | No | Case-insensitive partial match on author |
| `genre` | string | No | Case-insensitive partial match on genre |

When no filters are supplied, the full catalog is returned ordered by title.

#### Response

**Status Code:** `200 OK`

```json
{
  "books": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "The Hobbit",
      "author": "J.R.R. Tolkien",
      "genre": "Fantasy",
      "isbn": "9780547928227",
      "total_copies": 5,
      "available": 5,
      "cover_image_url": "https://res.cloudinary.com/example/image/upload/covers/hobbit.jpg"
    }
  ]
}
```

| Field | Type | Description |
| :--- | :--- | :--- |
| `books` | array | List of book read models |
| `books[].id` | string (UUID) | Book aggregate identifier |
| `books[].title` | string | Book title |
| `books[].author` | string | Author name |
| `books[].genre` | string | Genre category |
| `books[].isbn` | string | ISBN |
| `books[].total_copies` | integer | Total library copies |
| `books[].available` | integer | Available copies for borrowing |
| `books[].cover_image_url` | string/null | Optional persisted cover image URL |

#### Error Responses

| Status Code | Condition | Response Body |
| :--- | :--- | :--- |
| `503 Service Unavailable` | Database connection failure or missing `backend/.env` | `{"detail": "Database operation failed"}` |

---

### 3.2.1 Dashboard Queries

Reader dashboard:

```
GET /api/queries/dashboard/reader
Authorization: Bearer <reader_token>
```

Response:

```json
{
  "active_loans": 2,
  "returned_loans": 8,
  "favorite_genre": "Fantasy",
  "genre_distribution": [{"label": "Fantasy", "value": 4}],
  "loan_status_distribution": [
    {"label": "Active", "value": 2},
    {"label": "Returned", "value": 8}
  ]
}
```

Librarian dashboard:

```
GET /api/queries/dashboard/librarian
Authorization: Bearer <librarian_token>
```

Response:

```json
{
  "total_books": 120,
  "total_copies": 300,
  "available_copies": 241,
  "active_loans": 59,
  "registered_users": 42,
  "genre_distribution": [{"label": "Science", "value": 20}],
  "availability_distribution": [
    {"label": "Available", "value": 241},
    {"label": "Borrowed", "value": 59}
  ]
}
```

#### Examples

```bash
# Full catalog
curl -X GET "http://localhost:8000/api/queries/books"

# Filter by author
curl -X GET "http://localhost:8000/api/queries/books?author=Tolkien"

# Combined filters
curl -X GET "http://localhost:8000/api/queries/books?title=1984&genre=Fiction"
```

---

### 3.3 Create Book (Command Pathway)

Validates input, appends a `BookCreated` event to **Events**, and projects the book into **BooksView** within a single SQL transaction.

#### Request

```
POST /api/commands/books
```

**Request Body** (`CreateBookRequest`):

```json
{
  "title": "The Hobbit",
  "author": "J.R.R. Tolkien",
  "genre": "Fantasy",
  "isbn": "9780547928227",
  "publication_year": 1937,
  "total_copies": 5,
  "cover_image_url": "https://res.cloudinary.com/example/image/upload/covers/hobbit.jpg"
}
```

| Field | Type | Required | Validation | Description |
| :--- | :--- | :--- | :--- | :--- |
| `title` | string | Yes | 1–255 chars | Book title |
| `author` | string | Yes | 1–255 chars | Author name |
| `genre` | string | Yes | 1–100 chars | Genre category |
| `isbn` | string | Yes | 1–20 chars, unique in `BooksView` | ISBN |
| `publication_year` | integer | Yes | 1000–2100 | Stored in `EventData` only |
| `total_copies` | integer | Yes | ≥ 1 | `AvailableCopies` initialized to this value |
| `cover_image_url` | string/null | No | ≤ 1000 chars | Optional persisted cover URL |

#### Response

**Status Code:** `201 Created`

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
| `event_id` | integer | Auto-generated BIGINT from `Events` |
| `aggregate_id` | string (UUID) | Book aggregate identifier |
| `event_type` | string | Domain event type (`"BookCreated"`) |
| `message` | string | Human-readable confirmation |

#### Authorization

Requires `Librarian`.

---

### 3.4 Upload Cover Image

Uploads a base64-encoded image to Cloudinary and returns the secure URL that can be stored on a book command.

#### Request

```
POST /api/gateway/images/covers
Authorization: Bearer <librarian_token>
```

```json
{
  "filename": "hobbit.jpg",
  "content_base64": "<base64-content>",
  "content_type": "image/jpeg"
}
```

#### Response

```json
{
  "url": "https://res.cloudinary.com/example/image/upload/smart-book-haven/covers/hobbit.jpg"
}
```

#### Configuration

Requires `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` in `backend/.env`.

#### Error Responses

| Status Code | Condition | Response Body |
| :--- | :--- | :--- |
| `422 Unprocessable Entity` | Missing or invalid request fields | FastAPI validation error detail |
| `409 Conflict` | Duplicate ISBN in `BooksView` | `{"detail": "ISBN already exists"}` |
| `503 Service Unavailable` | Database connection or query failure | `{"detail": "Database operation failed"}` |

#### Example

```bash
curl -X POST http://localhost:8000/api/commands/books \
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

---

## 4. Error Responses

| Status Code | Condition | Applies To |
| :--- | :--- | :--- |
| `422 Unprocessable Entity` | Malformed JSON or failed Pydantic validation | `POST /api/commands/books` |
| `409 Conflict` | Duplicate ISBN constraint violation | `POST /api/commands/books` |
| `503 Service Unavailable` | Database failure or missing configuration | Command and query routes |
| `405 Method Not Allowed` | Unsupported HTTP method | All routes |
| `404 Not Found` | Undefined route | All routes |

Standard error envelope:

```json
{
  "detail": "Error description"
}
```

---

## 5. Interactive Documentation

When the FastAPI server is running:

| URL | Format |
| :--- | :--- |
| `http://localhost:8000/docs` | Swagger UI |
| `http://localhost:8000/redoc` | ReDoc |

---

## 6. Related Documentation

| Document | Description |
| :--- | :--- |
| `docs/backend.md` | CQRS package layout, event store, run instructions |
| `backend/main.py` | Router registration and health check |
| `ARCHITECTURE.md` | CQRS command and query pathway architecture |
| `docs/database.md` | Event store and read model schema |
| `SKILLS/book_catalog_management.md` | Book catalog management workflow |
