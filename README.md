# Smart Book Haven - Intelligent Library Management System

An advanced, enterprise-grade desktop management system developed as the final project for the **Windows Systems Engineering** course at the Jerusalem College of Technology (Machon Lev).

## 🛠️ Architecture & Tech Stack
The system is built using a modern decoupled, distributed architecture designed for scalability and maintainability:
- **Frontend Subsystem:** Desktop Application developed with **Python 3.11+** and **PySide6**, enforcing the **MVP (Model-View-Presenter)** architectural pattern and **Microfrontends** layout[cite: 1].
- **Backend Subsystem:** Robust API services powered by **FastAPI**, fully implementing **CQRS (Command Query Responsibility Segregation)** and **Event Sourcing** patterns[cite: 1].
- **Data Tier:** Persistent cloud storage hosted on **Somee.com**[cite: 1].
- **AI Integration:** Local Retrieval-Augmented Generation (**RAG**) agent driven by an **Ollama LLM** running inside a **Docker** container, abstracting external operations via the **Gateway Pattern**[cite: 1].

## Quick Start (Milestone 3)

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure the database

Copy `backend/.env.example` to `backend/.env` and fill in your Somee.com SQL Server credentials.

### 3. Start the API server

```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Health check: `http://127.0.0.1:8000/`  
Interactive docs: `http://127.0.0.1:8000/docs`

### 4. Launch the desktop GUI

In a second terminal:

```bash
python frontend/app.py
```

Use **Load All Books** to query the catalog and **Create Book & Append Event** to test the command path.

## Documentation

| Document | Description |
| :--- | :--- |
| `docs/api.md` | HTTP endpoint contracts |
| `docs/backend.md` | CQRS layout, event store, run instructions |
| `docs/database.md` | Event store and read-model schema |
| `ARCHITECTURE.md` | Tier architecture overview |
| `AGENTS.md` | Coding standards for AI agents |