# Smart Book Haven — Intelligent Library Management System

An advanced, enterprise-grade desktop library management system developed as the final project for the **Windows Systems Engineering** course at the Jerusalem College of Technology (Machon Lev).

Smart Book Haven combines a **PySide6** desktop client with a **FastAPI** CQRS/Event-Sourcing backend, cloud persistence on **Somee.com (MS SQL Server)**, external metadata enrichment via **Google Books**, and a local **RAG AI assistant** powered by **Ollama** (with automatic mock fallback).

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture & Engineering Patterns](#2-architecture--engineering-patterns)
3. [Tech Stack](#3-tech-stack)
4. [Milestones / Step-by-Step Implementation](#4-milestones--step-by-step-implementation)
5. [Installation & Running Instructions](#5-installation--running-instructions)
6. [Testing & Verification](#6-testing--verification)
7. [Project Structure](#7-project-structure)
8. [Key API Endpoints](#8-key-api-endpoints)

---

## 1. Project Overview

**Smart Book Haven** is an intelligent library management platform designed to demonstrate modern distributed-system practices in a Windows desktop environment.

### Purpose

- Manage a rich book catalog (create, edit, delete, search)
- Authenticate users with role-based permissions (**Librarian** / **Reader**)
- Borrow and return books through immutable domain events
- Enrich book metadata automatically via ISBN lookup (Google Books)
- Store optional cover images through Cloudinary
- Visualize inventory analytics with interactive charts
- Consult a local RAG AI assistant for rules, recommendations, and catalog search
- Browse a paginated, responsive card catalog with lazy cover loading

### High-Level System Tiers

| Tier | Responsibility |
| :--- | :--- |
| **Presentation** | PySide6 desktop app (MVP), modern QSS themes, branded dialogs, card catalog |
| **Application** | FastAPI gateway — CQRS commands/queries, auth, gateways |
| **Data** | Somee.com MS SQL — `Events` write store + denormalized read views |
| **Intelligence** | Ollama RAG agent (Docker) with catalog-aware mock fallback |

```mermaid
flowchart TB
  subgraph desktop [Presentation Tier]
    UI[PySide6 MVP Client]
  end
  subgraph api [Application Tier]
    FastAPI[FastAPI CQRS Gateway]
    Auth[JWT Auth]
    Gateways[Google Books / Ollama Gateways]
  end
  subgraph data [Data Tier]
    Events[(Events Event Store)]
    BooksView[(BooksView)]
    UsersView[(UsersView)]
    LoansView[(LoansView)]
  end
  subgraph ai [Intelligence Tier]
    Ollama[Ollama LLM Docker]
  end
  UI -->|HTTP JSON| FastAPI
  FastAPI --> Auth
  FastAPI -->|Commands| Events
  Events -->|Projections| BooksView
  Events -->|Projections| UsersView
  Events -->|Projections| LoansView
  FastAPI -->|Queries| BooksView
  FastAPI -->|Queries| UsersView
  FastAPI -->|Queries| LoansView
  FastAPI --> Gateways
  Gateways --> Ollama
```

---

## 2. Architecture & Engineering Patterns

### CQRS — Command Query Responsibility Segregation

Write and read paths are fully separated:

| Path | Prefix | Behavior |
| :--- | :--- | :--- |
| **Commands (writes)** | `/api/commands/...` | Validate → append domain event → project to read model |
| **Queries (reads)** | `/api/queries/...` | Read denormalized views only — no event replay |

Examples:

- `POST /api/commands/books` — create book
- `POST /api/commands/books/{id}/borrow` — borrow / assign
- `POST /api/commands/loans/{loan_id}/return` — return book
- `GET /api/queries/books` — paginated catalog list + title/author/genre filters
- `GET /api/queries/books/statistics` — chart data
- `GET /api/queries/loans` — active / historical loans

### Event Sourcing

All state changes are stored as an append-only stream in the **`Events`** table. Direct updates/deletes against business state from command handlers are forbidden outside projection handlers.

| Event Type | Aggregate | Effect on Read Models |
| :--- | :--- | :--- |
| `BookCreated` | Book | Insert into `BooksView` |
| `BookUpdated` | Book | Update `BooksView` fields / copies |
| `BookDeleted` | Book | Remove from `BooksView` (blocked if active loans) |
| `BookBorrowed` | Book | Decrement `AvailableCopies` + insert `LoansView` |
| `BookReturned` | Book | Increment `AvailableCopies` + close loan in `LoansView` |
| `UserRegistered` | User | Insert into `UsersView` (hashed password) |

Read models optimized for the UI:

- **`BooksView`** — catalog + availability
- **`UsersView`** — authentication & assignment targets
- **`LoansView`** — currently borrowed / historical loans

### MVP — Model-View-Presenter (Frontend)

Strict decoupling in the PySide6 client:

- **Views** (`QMainWindow`, `QDialog`) — layout, signals, zero business logic
- **Presenters** — HTTP orchestration, validation, session/role rules
- **Models** — lightweight session / DTO structures (e.g. `UserSession`)

### Gateway Pattern

External systems are isolated behind dedicated gateway modules:

| Gateway | Purpose |
| :--- | :--- |
| `GoogleBooksGateway` | ISBN → title, author, genre, description, cover image |
| `CloudinaryGateway` | Persist librarian-uploaded book cover images |
| `OllamaGateway` | Local LLM chat for the RAG assistant |

Failures in external services are handled gracefully (HTTP `503`, UI status messages, AI mock fallback).

---

## 3. Tech Stack

### Backend

| Component | Technology |
| :--- | :--- |
| Language | Python 3.11+ (validated on **Python 3.13**) |
| Framework | **FastAPI** |
| Server | **Uvicorn** |
| Settings | **pydantic-settings** + `backend/.env` |
| Auth | **PyJWT** (access tokens), **bcrypt** (password hashing) |
| DB Driver | **pyodbc** (async-shaped via `asyncio.to_thread`) |
| HTTP Client | **requests** (external gateways) |

### Database

| Component | Technology |
| :--- | :--- |
| Engine | **Microsoft SQL Server** |
| Hosting | **Somee.com** |
| Write Model | `Events` (append-only event store) |
| Read Models | `BooksView`, `UsersView`, `LoansView` |

### Frontend

| Component | Technology |
| :--- | :--- |
| UI Toolkit | **PySide6** (Qt for Python) |
| Charts | **QtCharts** (genre + availability pie charts) |
| Theming | Custom modern **QSS** (Dark / Light toggle) |
| Architecture | **MVP** + modular dialogs (Add/Edit, Details, Loans, AI Chat) |

### AI / RAG

| Component | Technology |
| :--- | :--- |
| LLM Runtime | **Ollama** (optional Docker container) |
| Default Model | `qwen2.5:1.5b` (configurable; CPU-friendly) |
| Endpoint | `POST /api/ai/chat` |
| Fallback | Catalog-aware **Mock RAG** when Ollama is offline |

---

## 4. Milestones / Step-by-Step Implementation

### Step 1 — SQL Database Setup & Initial Projections (Somee MS SQL)

- Connected the backend to Somee.com via ODBC connection settings
- Established the Event Store (`Events`) and denormalized read models
- Ensured schema readiness for books, users, and later loans

### Step 2 — FastAPI Backend Core & Domain Commands/Queries

- Bootstrapped FastAPI application gateway with CORS
- Separated routers into **commands** and **queries**
- Implemented typed Pydantic request/response schemas

### Step 3 — Event Store & Event Sourcing Handlers

- Implemented append-only event repository
- Wired `BookCreated` command path with transactional projection into `BooksView`
- Enforced “commands write events; queries read views” boundary

### Step 4 — User Authentication & Role-Based Access Control

- Added `/api/auth/register` and `/api/auth/login`
- Stored bcrypt password hashes in `UsersView`
- Issued JWT tokens with username + role claims
- Roles: **Librarian** (catalog management) and **Reader** (browse / borrow)

### Step 5 — PySide6 Desktop GUI Base & MVP Architecture

- Built login/register dialog and main dashboard
- Enforced MVP: views emit events, presenters call APIs
- Blocked dashboard access until successful authentication

### Step 6 — External Integrations Gateway (Google Books ISBN Lookup)

- Implemented `GoogleBooksGateway`
- Exposed `GET /api/gateway/books/isbn/{isbn}`
- Auto-filled title/author/genre/year + cover preview in Add/Edit dialogs

### Step 7 — Rich Library Analytics & Interactive Data Visualization

- Added `GET /api/queries/books/statistics`
- Rendered QtCharts pie charts for:
  - Genre distribution
  - Availability status

### Step 8 — End-to-End Command/Query Testing & Full Catalog Seeding

- Created Event-Sourcing seed script: `py -3.13 -m backend.scripts.seed_books`
- Populated **130+** diverse books across many genres
- Seed path uses `BookCreated` (+ `BookBorrowed` for varied availability)

### Step 9 — Local AI Assistant / RAG Agent Integration

- Built `OllamaGateway` + `RagService`
- Exposed `POST /api/ai/chat`
- Injected live `BooksView` catalog context into prompts
- Added Docker Compose deployment with persistent model storage
- Uses the CPU-friendly `qwen2.5:1.5b` model by default
- Automatic **mock fallback** only when Ollama or the configured model is unavailable

### Step 10 — UI/UX Redesign — Responsive Catalog, Branding, and Loan Management

- Modern Dark/Light QSS theme with rounded controls and clear spacing
- Responsive paginated book-card catalog with filter drawer and lazy cover loading
- Floating **AI Assistant** launcher and compact chat panel
- Smart Book Haven logo in the application, dialogs, and Windows taskbar
- Password visibility toggles on login and registration
- Modal dialogs for Add/Edit, book details, and active loans
- Borrow restricted to **registered user accounts** only
- Book ID hidden from the catalog; details available from each card

---

## 5. Installation & Running Instructions

### Prerequisites

- **Python 3.11+** (recommended: **3.13**)
- **Docker Desktop** with the WSL 2 backend (required for the local AI assistant)
- **ODBC Driver for SQL Server**
  - Preferred: `ODBC Driver 17 for SQL Server`
  - Fallback on some Windows setups: `SQL Server`
- Access to the Somee.com database credentials

### Quick start

#### 1) Install Python dependencies

```powershell
cd smart-book-haven
py -3 -m pip install -r requirements.txt
```

#### 2) Create `backend/.env`

Copy `backend/.env.example` to `backend/.env`, then replace the database and
Cloudinary placeholders. Do not commit this file.

```env
# Required database configuration
DB_SERVER=your-server.mssql.somee.com
DB_NAME=YourDatabase
DB_USER=YourLogin
DB_PASSWORD=YourPassword
DB_DRIVER=ODBC Driver 17 for SQL Server
DB_TRUST_SERVER_CERTIFICATE=true

# Required in production: use a random value with at least 32 characters
JWT_SECRET=replace-with-a-long-random-secret
JWT_EXPIRE_MINUTES=60

# Local Ollama container
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:1.5b
OLLAMA_TIMEOUT_SECONDS=120

# Optional: required only for librarian cover-image uploads
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=
CLOUDINARY_UPLOAD_FOLDER=smart-book-haven/covers
```

> `backend/.env` is gitignored. Never commit secrets.

#### 3) Start local AI

From the repository root:

```powershell
docker compose up -d ollama
docker compose --profile setup run --rm ollama-model
docker compose exec ollama ollama list
```

The list should include `qwen2.5:1.5b`. This download happens once and is
stored in Docker's persistent volume. Never use `docker compose down -v`
unless you intentionally want to delete downloaded models.

#### 4) Start the backend

```powershell
py -3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

#### 5) Start the desktop application

Open a second PowerShell terminal at the repository root:

```powershell
py -3 frontend/app.py
```

#### 6) Verify the AI assistant

Log in, open the floating **AI** button, and ask a catalog question. The chat
status should report `Answer source: ollama`. `mock` means the container,
model, or backend configuration is unavailable.

### Optional catalog setup

```bash
py -3 -m backend.scripts.seed_books
```

This appends `BookCreated` / related events and projects into `BooksView`. Existing ISBNs are skipped.

Full AI troubleshooting and Docker commands:
[`docs/ollama-docker.md`](docs/ollama-docker.md).

---

## 6. Testing & Verification

End-to-end verification performed throughout development:

| Area | What was verified |
| :--- | :--- |
| **Health** | `GET /` returns healthy gateway status |
| **Auth** | Register / Login JWT issuance; duplicate username → `409`; bad password → `401` |
| **Catalog Queries** | Paginated `GET /api/queries/books` returns live `BooksView` data |
| **Statistics** | Genre + availability aggregates for QtCharts |
| **Commands** | Create / Update / Delete via Event Sourcing |
| **Loans** | Borrow → `BookBorrowed` + `LoansView`; Return → `BookReturned` + inventory restore |
| **Borrow Rules** | Only registered `UsersView` accounts; rejects generic “Library” style identities |
| **Google Books Gateway** | ISBN lookup mapping + graceful rate-limit / unavailable handling |
| **Seed Script** | 130+ books created with `failed: 0` |
| **AI Chat** | Docker Ollama RAG response with catalog context; Mock fallback when unavailable |
| **Desktop UI** | Login gate, branded card catalog, filters, pagination, AI launcher, dialogs, theme toggle |

### Quick Manual Smoke Checklist

1. Start backend + frontend
2. Register a **Librarian** and a **Reader**
3. As Librarian: Add Book (optional ISBN lookup), Edit, Delete
4. Borrow / Assign to a registered user
5. Open **Borrowed Books** → Return Book → confirm Available count rises
6. Double-click a catalog row → details dialog opens
7. Open **Library AI Assistant** → ask for recommendations / rules

---

## 7. Project Structure

```text
smart-book-haven/
├── backend/
│   ├── main.py                 # FastAPI app & router registration
│   ├── config.py               # Settings / ODBC / JWT / Ollama
│   ├── .env.example
│   ├── auth/                   # JWT + password hashing
│   ├── db/                     # Connections + schema ensure helpers
│   ├── event_store/            # Append-only Events repository
│   ├── handlers/               # Command & query handlers
│   ├── projections/            # Books / Users / Loans projections
│   ├── routers/                # auth, commands, queries, gateway, ai
│   ├── gateways/               # Google Books + Ollama
│   ├── services/               # RAG service
│   ├── schemas/                # Pydantic contracts
│   └── scripts/                # Catalog seed script
├── frontend/
│   ├── app.py                  # Desktop entrypoint
│   ├── models/                 # Session model
│   ├── presenters/             # MVP presenters
│   ├── views/                  # Main window + modal dialogs
│   ├── ui/                     # Theme and shared window branding
│   └── assets/branding/        # Application SVG and Windows ICO logo
├── docs/                       # Architecture / API / DB / Ollama docs
├── docker-compose.yml          # Local Ollama deployment
├── requirements.txt
└── README.md
```

---

## 8. Key API Endpoints

| Method | Path | Role |
| :--- | :--- | :--- |
| `GET` | `/` | Health check |
| `POST` | `/api/auth/register` | Register user + JWT |
| `POST` | `/api/auth/login` | Authenticate + JWT |
| `GET` | `/api/queries/books` | Catalog query |
| `GET` | `/api/queries/books/statistics` | Chart aggregates |
| `GET` | `/api/queries/loans` | Loans read model |
| `GET` | `/api/queries/users` | Registered users (assignment) |
| `POST` | `/api/commands/books` | Create book |
| `PUT` | `/api/commands/books/{id}` | Update book |
| `DELETE` | `/api/commands/books/{id}` | Delete book |
| `POST` | `/api/commands/books/{id}/borrow` | Borrow / assign |
| `POST` | `/api/commands/loans/{loan_id}/return` | Return book |
| `GET` | `/api/gateway/books/isbn/{isbn}` | Google Books metadata |
| `POST` | `/api/ai/chat` | RAG assistant |

---

## License & Academic Context

Developed as a final project for **Windows Systems Engineering** (Jerusalem College of Technology / Machon Lev), demonstrating CQRS, Event Sourcing, MVP desktop architecture, cloud SQL integration, and local AI orchestration.
