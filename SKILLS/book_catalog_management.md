---
name: book-catalog-management
description: >-
  Manages literary assets in Smart Book Haven—catalog creation, advanced search,
  and inventory control (borrow/return). Use when implementing or extending book
  catalog features, CQRS command/query handlers, or PySide6 inventory UI modules.
---

# Book Catalog Management Workflow

This skill defines the end-to-end workflow for managing literary assets in **Smart Book Haven**, aligned with the functional specifications in `FEATURES.md`, the CQRS and Event Sourcing constraints in `AGENTS.md`, and the tier architecture in `ARCHITECTURE.md`.

---

## 1. Scope & Responsibilities

Book catalog management covers three core capabilities:

| Capability | CQRS Path | Primary Data Source |
| :--- | :--- | :--- |
| **Catalog Management** | Command (write) | `Events` table → projected to `BooksView` |
| **Advanced Search Filter** | Query (read) | `BooksView` |
| **Inventory Control** | Command (write) | `Events` table → projected to `BooksView` |

All implementations must enforce strict separation: commands never read from view tables for mutation logic, and queries never append to the event store.

---

## 2. Domain Model & Metadata

Each literary asset is identified by a **BookId** (`UNIQUEIDENTIFIER`) that doubles as the aggregate root identifier in the event store.

### Required Metadata (Catalog Creation)

When adding a new book, capture the following fields:

| Field | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| **Title** | string | Required, max 255 chars | Display name in catalog tables |
| **Author** | string | Required, max 255 chars | Used in search filters |
| **Genre** | string | Required, max 100 chars | Feeds QtCharts genre distribution analytics |
| **ISBN** | string | Required, unique, max 20 chars | International Standard Book Number |
| **PublicationYear** | integer | Required | Year of original publication |
| **TotalCopies** | integer | Required, ≥ 1 | Total owned by the library |

On creation, **AvailableCopies** is initialized equal to **TotalCopies**. Both values are maintained in the `BooksView` read model via projection from domain events.

---

## 3. Catalog Management Workflow (Add New Literary Asset)

### Step 1 — Presentation Tier (PySide6 / MVP)

1. The user opens the **Inventory Management** microfrontend and submits a "New Book" form.
2. The **View** captures raw field values only. It must not validate business rules or construct API payloads.
3. The **Presenter** receives the form submission event, performs client-side field presence checks, and forwards a structured command request to the backend gateway.

### Step 2 — Application Tier (FastAPI Command Path)

1. The Presenter sends an **HTTP POST** to the command route (currently `POST /api/books`; future dedicated command routers under `/api/commands/`).
2. The FastAPI gateway validates the payload schema (title, author, genre, ISBN, publication year, total copies).
3. The gateway dispatches a **CreateBookCommand** to the command handler.
4. The command handler:
   - Generates a new **AggregateId** (UUID) for the book.
   - Validates uniqueness of ISBN against `BooksView` (read-only lookup for constraint check only).
   - Emits a **BookCreated** domain event with the full metadata payload.
   - Appends the event atomically to the **Events** table on Somee.com with `AggregateType = 'Book'` and `EventType = 'BookCreated'`.

### Step 3 — Read Model Projection

1. A projection handler (or inline projector) consumes the **BookCreated** event.
2. It inserts a new row into **BooksView** with:
   - `BookId` = event aggregate ID
   - All metadata fields from the event payload
   - `AvailableCopies` = `TotalCopies`
3. The command handler returns a success response to the Presenter.

### Step 4 — UI Refresh

1. The Presenter triggers a catalog reload via the query pathway (see Section 4).
2. The View re-renders the updated book table.

### Agent Checklist — Catalog Creation

```
Task Progress:
- [ ] View captures inputs without business logic
- [ ] Presenter validates presence and calls POST command route
- [ ] Command handler appends BookCreated event (no direct BooksView INSERT from UI)
- [ ] Projection updates BooksView with AvailableCopies = TotalCopies
- [ ] Presenter refreshes catalog via GET query route
```

---

## 4. Advanced Search Filter Workflow (Query Path)

### Step 1 — User Interaction

1. The user enters one or more filter criteria: **title**, **author**, and/or **genre**.
2. The View passes filter values to the Presenter on search submission or debounced input change.

### Step 2 — Query Execution

1. The Presenter sends an **HTTP GET** to the query route (currently `GET /api/books`; future dedicated query routers under `/api/queries/books` with query parameters).
2. The query handler reads directly from **BooksView** using parameterized async SQL.
3. Filters are applied as `WHERE` clauses (case-insensitive partial match on title/author; exact or partial match on genre).
4. Results return as a JSON array optimized for PySide6 table binding.

### Step 3 — Rendering

1. The Presenter maps the JSON payload to the View's table model.
2. Empty result sets display an appropriate "no matches" state without error.

### Query Parameters (Target Contract)

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | string | No | Partial match against book title |
| `author` | string | No | Partial match against author name |
| `genre` | string | No | Filter by genre category |

When no filters are supplied, the query returns the full catalog ordered by title.

---

## 5. Inventory Control Workflow (Borrow & Return)

Inventory state changes modify **AvailableCopies** exclusively through domain events. Direct `UPDATE` statements against `BooksView` from command handlers are forbidden.

### 5A. Borrow Book

1. **Initiation:** User selects a book and clicks "Borrow" in the Inventory Management UI.
2. **Authorization:** Presenter verifies the authenticated user holds the **Reader** or **Librarian** role (see `FEATURES.md` §2).
3. **Command dispatch:** Presenter sends **HTTP POST** (future route: `/api/commands/books/{book_id}/borrow`) with the borrower user ID.
4. **Business rules (command handler):**
   - Reject if `AvailableCopies <= 0` (book unavailable).
   - Reject if the user already has an active loan for the same book.
5. **Event emission:** Append **BookBorrowed** event to `Events` with `{ book_id, user_id, timestamp }`.
6. **Projection:** Decrement `AvailableCopies` by 1 in `BooksView`; create or update loan aggregate as applicable.
7. **UI refresh:** Presenter reloads book detail and catalog availability counts.

### 5B. Return Book

1. **Initiation:** User selects an active loan and clicks "Return".
2. **Command dispatch:** Presenter sends **HTTP POST** (future route: `/api/commands/books/{book_id}/return`) with loan reference.
3. **Business rules:**
   - Reject if no active loan exists for the given user/book pair.
   - Reject if `AvailableCopies >= TotalCopies` (data integrity guard).
4. **Event emission:** Append **BookReturned** event to `Events`.
5. **Projection:** Increment `AvailableCopies` by 1 in `BooksView`; close the loan record.
6. **UI refresh:** Presenter updates inventory display and loan status.

### Domain Events Summary

| Event Type | Trigger | Effect on BooksView |
| :--- | :--- | :--- |
| `BookCreated` | New catalog entry | Insert row; `AvailableCopies = TotalCopies` |
| `BookBorrowed` | Successful borrow | `AvailableCopies -= 1` |
| `BookReturned` | Successful return | `AvailableCopies += 1` |

---

## 6. Error Handling & Conventions

All layers must follow project coding standards from `AGENTS.md`:

- **Type hints:** Mandatory on all handler signatures (e.g., `async def get_books(filters: BookSearchFilters) -> list[BookReadModel]`).
- **Async execution:** All API routes, database access, and gateway calls use `async`/`await`.
- **Error responses:** Wrap database and gateway operations in try-except blocks; return standardized JSON error payloads with appropriate HTTP status codes (400 for validation, 404 for missing aggregates, 409 for concurrency conflicts).
- **Optimistic concurrency:** Use the `Version` column on `Events` per aggregate to detect conflicting writes.

---

## 7. Cross-References

| Resource | Purpose |
| :--- | :--- |
| `FEATURES.md` §1 | Functional requirements for catalog, search, and inventory |
| `AGENTS.md` §2 | MVP frontend and CQRS backend enforcement rules |
| `ARCHITECTURE.md` §2 | Command and query pathway diagrams |
| `docs/database.md` | `Events`, `BooksView`, and `UsersView` schema definitions |
| `docs/api.md` | Current HTTP endpoint contracts for the FastAPI gateway |
