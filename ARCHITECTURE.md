# System Architecture Specification

This document details the high-level architecture of the **Smart Book Haven** system, adhering to the distributed multi-tier structural design required by the curriculum, aligning with the component mapping in **פרויקט סיום הנדסת מערכות חלונות תשפו סמסטר ב.pdf**.

---

## 1. High-Level Tier Architecture
The system implements a fully decoupled, asynchronous architecture separating presentation, core service orchestration, data state, and autonomous intelligence:

1. **Presentation Tier (Desktop Application):** Built using **Python** and **PySide6 (Qt)**, utilizing the **Model-View-Presenter (MVP)** pattern and structured around lightweight **Microfrontends** to keep the client light and reactive[cite: 1]. The main shell separates dashboard, catalog, and loans areas by user role.
2. **Application Tier (Backend API Service):** Powered by **FastAPI**, serving as the central orchestration engine. It enforces structural separation using **CQRS** and implements the **Gateway Pattern** to manage traffic out to external cloud infrastructure and AI processing elements[cite: 1]. JWT dependencies enforce Reader/Librarian permissions on protected routes.
3. **Persistent Data Tier (Cloud):** Relational tables hosted dynamically on **Somee.com**, executing state alterations purely via an append-only **Event Sourcing** approach[cite: 1].
4. **Cognitive Intelligence Tier (Local Cloud):** A localized **Docker** infrastructure hosting an **Ollama** server instance to supply local Retrieval-Augmented Generation (**RAG**) logic directly to the system[cite: 1].
5. **Media Gateway:** Optional Cloudinary integration stores persistent book cover images while the catalog read model keeps only the resulting secure URL.

---

## 2. CQRS (Command Query Responsibility Segregation) Framework
To satisfy concurrent scale and isolate complex system modifications, the system strictly separates operations that modify data from operations that read data, mirroring the operational flow defined in **פרויקט סיום הנדסת מערכות חלונות תשפו סמסטר ב.pdf**[cite: 1]:

### A. The Command Pathway (Write Operations)
- **Initiation:** The user interacts with the PySide6 UI (e.g., clicking "Borrow Book" or submitting a "New Book" form)[cite: 1].
- **Transmission:** The Presenter captures the inputs and sends an HTTP POST/PUT request to the FastAPI application gateway[cite: 1].
- **Processing:** The FastAPI application validates the payload and issues a domain Command (e.g., `BorrowBookCommand`).
- **Execution:** The Command Handler executes business rules against the entity, converts the modification into a distinct domain event (e.g., `BookBorrowedEvent`), and appends it atomically to the **Events table** on Somee.com[cite: 1].

### B. The Query Pathway (Read Operations)
- **Initiation:** The user requests to view data (e.g., loading the library catalog or initializing a dashboard graph)[cite: 1].
- **Transmission:** The Presenter issues an HTTP GET request targeting optimized query routes on the FastAPI backend[cite: 1].
- **Processing:** The Query Handler bypasses event logs entirely and queries the denormalized read optimization views (`BooksView` or `UsersView`) directly[cite: 1].
- **Rendering:** Data returns rapidly as JSON payloads, allowing the client-side **QtCharts** and tables to render with sub-second latency[cite: 1].
- **Role Scoping:** Reader queries are filtered to personal loan data, while Librarian queries can return operational views across users and inventory.

---

## 3. Communication & Gateway Component Flow