# Smart Book Haven — Backend CQRS Layout

This document describes the **Milestone 3** backend structure: FastAPI gateway, separated command/query routers, event store core, and read-model projections.

---

## 1. Package Layout

```
backend/
├── main.py                      # FastAPI app factory, CORS, router registration
├── config.py                    # Pydantic settings (Somee.com connection)
├── db/
│   └── connection.py            # Sync/async SQL Server connections (pyodbc)
├── event_store/
│   └── repository.py            # Append-only Events table access
├── projections/
│   └── books.py                 # BooksView read-model writers
├── handlers/
│   ├── book_commands.py         # Write-side command orchestration
│   └── book_queries.py          # Read-side BooksView queries
├── routers/
│   ├── commands/books.py        # POST /api/commands/books
│   └── queries/books.py         # GET  /api/queries/books
└── schemas/
    ├── book.py                  # Request/response & read models
    └── event.py                 # Event store result types
```

---

## 2. CQRS Pathways

### Command Path (Write)

1. Client sends `POST /api/commands/books` with book metadata.
2. `BookCommandHandler.create_book()` generates a new aggregate UUID.
3. `EventStoreRepository.append_event()` writes a `BookCreated` row to `Events`.
4. `BooksProjection.project_book_created()` inserts the denormalized row into `BooksView`.
5. Both steps run in one SQL transaction (commit on success, rollback on failure).

### Query Path (Read)

1. Client sends `GET /api/queries/books` with optional `title`, `author`, `genre` filters.
2. `BookQueryHandler.list_books()` queries `BooksView` directly (no event replay).
3. Results return as typed `BookReadModel` JSON objects.

Commands **never** mutate `BooksView` outside projection handlers. Queries **never** append to `Events`.

---

## 3. Event Store Core

| Component | Responsibility |
| :--- | :--- |
| `EventStoreRepository` | Append domain events with aggregate metadata and optimistic `Version` |
| `AppendEventResult` | Returns `event_id`, `aggregate_id`, `event_type`, `version` after insert |
| `BooksProjection` | Materializes `BookCreated` into `BooksView` |

Supported domain events (Milestone 3):

| Event Type | Aggregate | Projection Effect |
| :--- | :--- | :--- |
| `BookCreated` | `Book` | Insert row; `AvailableCopies = TotalCopies` |

Future milestones will add `BookBorrowed` and `BookReturned` with version increments per aggregate.

---

## 4. Configuration

Create `backend/.env` (see `.env.example`):

```env
DB_SERVER=your-server.somee.com
DB_NAME=your_database
DB_USER=your_user
DB_PASSWORD=your_password
```

Alternatively set a full connection string:

```env
DB_CONNECTION_STRING=Driver={ODBC Driver 17 for SQL Server};Server=...;Database=...;Uid=...;Pwd=...;TrustServerCertificate=yes;
```

Schema definitions: `docs/database.md`.

---

## 5. Running the Server

From the project root:

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Health check: `GET http://127.0.0.1:8000/`

Interactive docs: `http://127.0.0.1:8000/docs`

---

## 6. Desktop GUI Smoke Test

In a second terminal:

```bash
python frontend/app.py
```

1. Click **Load All Books** — queries `BooksView` via the query router.
2. Fill the **Add Book** form and submit — appends `BookCreated` via the command router.
3. Status bar shows success or error messages from the API.

---

## 7. Related Documentation

| Document | Purpose |
| :--- | :--- |
| `docs/api.md` | HTTP endpoint contracts |
| `docs/database.md` | `Events`, `BooksView`, `UsersView` schema |
| `ARCHITECTURE.md` | Tier architecture and CQRS overview |
| `AGENTS.md` | Coding standards and architectural rules |
| `SKILLS/book_catalog_management.md` | End-to-end catalog workflow |
