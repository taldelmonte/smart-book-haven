from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Initialize the central FastAPI Application Gateway
app = FastAPI(
    title="Smart Book Haven API",
    description="The CQRS and Event Sourcing backend core running the intelligent library engine.",
    version="1.0.0"
)

# Enable CORS to allow our PySide6 frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root() -> dict[str, str]:
    """
    Root endpoint serving as a basic health check for the API gateway.[cite: 1]
    """
    return {
        "status": "healthy",
        "system": "Smart Book Haven Core API",
        "architecture": "CQRS & Event Sourcing Ready"[cite: 1]
    }

# Placeholders for our split CQRS router endpoints[cite: 1]
@app.get("/api/books")
async def get_books_placeholder() -> dict[str, list]:
    """
    Placeholder endpoint representing the Query Pathway (Read Operations).[cite: 1]
    """
    return {
        "books": [
            {"id": "mock-uuid-1", "title": "The Hobbit", "author": "J.R.R. Tolkien", "available": 5},
            {"id": "mock-uuid-2", "title": "1984", "author": "George Orwell", "available": 3}
        ]
    }

@app.post("/api/books")
async def create_book_placeholder(book_data: dict) -> dict[str, str]:
    """
    Placeholder endpoint representing the Command Pathway (Write Operations).[cite: 1]
    """
    return {
        "status": "success",
        "message": f"Command processed: Book '{book_data.get('title')}' appended to event store placeholder."[cite: 1]
    }