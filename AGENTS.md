# AI Code Agents Instructions & Style Guide

This document defines the constraints, programming conventions, architectural guidelines, and rules that any autonomous AI development assistant (e.g., Cursor) must adhere to when generating or refactoring code for the **Smart Book Haven** project.

---

## 1. Core Technological Stack & Constraints
All generated code must align strictly with the specified versions and environment requirements outlines in **פרויקט סיום הנדסת מערכות חלונות תשפו סמסטר ב.pdf**:
- **Language:** Python 3.11+
- **Desktop Subsystem:** PySide6 (enforcing version 6.x compatibility)[cite: 1].
- **Backend Services:** FastAPI[cite: 1].
- **Data Query Operations:** Standard asynchronous SQL operations matching Microsoft SQL Server patterns for compatibility with **Somee.com**[cite: 1].
- **Visualization:** Native PySide6 `QtCharts` module[cite: 1].

---

## 2. Architectural Code Enforcement

### A. Frontend Subsystem: MVP (Model-View-Presenter)[cite: 1]
- **Strict Decoupling:** Views (`QWidgets`, `QMainWindows`) must contain zero business logic. They only capture user inputs and handle visual layout details.
- **Presenter Intermediary:** All user interactions must trigger an event passed directly to a designated Presenter class.
- **Microfrontends Architecture:** UI modules (e.g., Dashboard, Inventory Management, Chat Interface) must be developed as modular, isolated components capable of initialization within an decoupled ecosystem[cite: 1].

### B. Backend Subsystem: CQRS & Event Sourcing[cite: 1]
- **Separate Contracts:** Separate commands (mutations) entirely from queries (reads). They must use distinct router paths and object schemas.
- **Command Path:** Commands must result in appending discrete domain events into the Event Store (`Events` table). Direct updates/deletes to database states are explicitly forbidden.
- **Query Path:** Queries must query denormalized view tables (`BooksView`, `UsersView`) directly for rapid retrieval.

---

## 3. Python Coding Standards & Practices
- **Type Hinting:** Mandatory type hints on all function arguments, method parameters, and return signatures (e.g., `def get_book(book_id: UUID) -> BookReadModel:`).
- **Asynchronous Execution:** All API layer routes, data access mechanisms, and network calls must use standard Python asynchronous keywords (`async` and `await`).
- **Error Handling:** Graceful try-except safety locks enclosing database operations and gateway operations, producing standard error logs and standardized JSON exceptions.
- **Naming Conventions:** Enforce strict PEP-8 standards (e.g., `snake_case` for variables/functions, `PascalCase` for classes/components).