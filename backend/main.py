import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers.commands import books as command_books
from backend.routers.queries import books as query_books

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Smart Book Haven API",
    description="The CQRS and Event Sourcing backend core running the intelligent library engine.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(command_books.router)
app.include_router(query_books.router)


@app.get("/")
async def root() -> dict[str, str]:
    """Health check for the API gateway."""
    return {
        "status": "healthy",
        "system": "Smart Book Haven Core API",
        "architecture": "CQRS & Event Sourcing Ready",
    }
