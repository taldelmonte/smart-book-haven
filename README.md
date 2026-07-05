# Smart Book Haven - Intelligent Library Management System

An advanced, enterprise-grade desktop management system developed as the final project for the **Windows Systems Engineering** course at the Jerusalem College of Technology (Machon Lev).

## 🛠️ Architecture & Tech Stack
The system is built using a modern decoupled, distributed architecture designed for scalability and maintainability:
- **Frontend Subsystem:** Desktop Application developed with **Python 3.11+** and **PySide6**, enforcing the **MVP (Model-View-Presenter)** architectural pattern and **Microfrontends** layout[cite: 1].
- **Backend Subsystem:** Robust API services powered by **FastAPI**, fully implementing **CQRS (Command Query Responsibility Segregation)** and **Event Sourcing** patterns[cite: 1].
- **Data Tier:** Persistent cloud storage hosted on **Somee.com**[cite: 1].
- **AI Integration:** Local Retrieval-Augmented Generation (**RAG**) agent driven by an **Ollama LLM** running inside a **Docker** container, abstracting external operations via the **Gateway Pattern**[cite: 1].