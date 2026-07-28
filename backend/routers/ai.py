import logging

import pyodbc
import requests
from fastapi import APIRouter, HTTPException, status
from pydantic import ValidationError

from backend.schemas.ai import ChatRequest, ChatResponse
from backend.services.rag_service import RagService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ai", tags=["AI"])
_service = RagService()


@router.post("/chat", response_model=ChatResponse)
async def chat_with_library_assistant(request: ChatRequest) -> ChatResponse:
    """RAG pathway: answer library questions using catalog context and Ollama (with mock fallback)."""
    try:
        return await _service.ask(request.message, request.history, request.user_role)
    except ValidationError:
        logger.exception("Database configuration incomplete")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database configuration incomplete",
        )
    except ValueError as exc:
        logger.exception("Database configuration incomplete")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )
    except pyodbc.Error:
        logger.exception("Database error during RAG context retrieval")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )
    except requests.RequestException:
        logger.exception("Unexpected external service error during RAG chat")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI assistant temporarily unavailable",
        )
