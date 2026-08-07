import logging
import re

from backend.gateways.ollama import OllamaGateway
from backend.handlers.book_queries import BookQueryHandler
from backend.handlers.loan_queries import LoanQueryHandler, LoanStatsSnapshot
from backend.schemas.ai import ChatMessage, ChatResponse
from backend.schemas.book import BookReadModel

logger = logging.getLogger(__name__)

_LIBRARY_RULES = """
Smart Book Haven library rules:
- Readers may browse the catalog and borrow available books.
- Librarians may add books, manage inventory, and perform catalog commands.
- Books with AvailableCopies > 0 can be borrowed; unavailable books are fully checked out.
- All inventory changes must go through domain events (BookCreated, BookBorrowed, BookReturned).
- User roles are Librarian or Reader; authentication is required at application startup.
""".strip()


class RagService:
    """Retrieval-augmented assistant over catalog + loan statistics."""

    def __init__(
        self,
        book_query_handler: BookQueryHandler | None = None,
        loan_query_handler: LoanQueryHandler | None = None,
        ollama_gateway: OllamaGateway | None = None,
    ) -> None:
        self._book_query_handler = book_query_handler or BookQueryHandler()
        self._loan_query_handler = loan_query_handler or LoanQueryHandler()
        self._ollama_gateway = ollama_gateway or OllamaGateway()

    async def ask(
        self,
        message: str,
        history: list[ChatMessage],
        user_role: str | None = None,
    ) -> ChatResponse:
        books = await self._book_query_handler.list_books()
        loan_stats = await self._loan_query_handler.get_borrow_stats_snapshot(top_n=15)
        context = _build_enriched_context(books, loan_stats)
        system_prompt = _build_system_prompt(context, user_role)

        if await self._ollama_gateway.is_available():
            try:
                messages = _to_ollama_messages(system_prompt, history, message)
                reply = await self._ollama_gateway.chat(messages)
                return ChatResponse(reply=reply, source="ollama", context_books_used=len(books))
            except Exception:
                logger.exception("Ollama chat failed; falling back to mock RAG")

        reply = _generate_mock_reply(message, books, loan_stats, user_role)
        return ChatResponse(reply=reply, source="mock", context_books_used=len(books))


def _build_enriched_context(books: list[BookReadModel], loan_stats: LoanStatsSnapshot) -> str:
    catalog = _build_catalog_context(books)
    loans = _build_loan_stats_context(loan_stats, books)
    return f"{catalog}\n\n{loans}"


def _build_catalog_context(books: list[BookReadModel]) -> str:
    if not books:
        return "Current catalog snapshot:\nThe catalog is currently empty."

    lines = ["Current catalog snapshot:"]
    for book in books[:25]:
        availability = "available" if book.available > 0 else "unavailable"
        lines.append(
            f"- {book.title} by {book.author} | genre={book.genre} | "
            f"isbn={book.isbn} | copies={book.available}/{book.total_copies} ({availability})"
        )
    if len(books) > 25:
        lines.append(f"... and {len(books) - 25} more books.")
    return "\n".join(lines)


def _build_loan_stats_context(
    loan_stats: LoanStatsSnapshot,
    books: list[BookReadModel],
) -> str:
    lines = [
        "Loan / borrow statistics snapshot (active + historical):",
        f"- Total loans recorded: {loan_stats.total_loans}",
        f"- Active loans: {loan_stats.active_loans}",
        f"- Returned (historical) loans: {loan_stats.returned_loans}",
    ]

    if not loan_stats.top_books:
        lines.append("- No borrow history is recorded yet.")
        return "\n".join(lines)

    author_by_id = {book.id: book.author for book in books}
    lines.append("Most borrowed books (by total loan events):")
    for index, item in enumerate(loan_stats.top_books, start=1):
        author = author_by_id.get(item.book_id, "unknown author")
        lines.append(
            f"{index}. {item.book_title} by {author} | "
            f"total_borrows={item.total_borrows} | "
            f"active={item.active_borrows} | returned={item.returned_borrows}"
        )
    return "\n".join(lines)


def _build_system_prompt(context: str, user_role: str | None) -> str:
    role_line = f"The authenticated user role is: {user_role}." if user_role else ""
    return (
        "You are the Smart Book Haven library assistant. "
        "Answer questions about library rules, book recommendations, catalog search, "
        "availability, and borrowing popularity using only the provided context. "
        "When asked which book is most borrowed / popular, use the loan statistics section. "
        "Be concise and helpful.\n\n"
        f"{_LIBRARY_RULES}\n\n"
        f"{role_line}\n\n"
        f"{context}"
    )


def _to_ollama_messages(
    system_prompt: str,
    history: list[ChatMessage],
    message: str,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in history[-8:]:
        if item.role in ("user", "assistant"):
            messages.append({"role": "user" if item.role == "user" else "assistant", "content": item.content})
    messages.append({"role": "user", "content": message})
    return messages


def _generate_mock_reply(
    message: str,
    books: list[BookReadModel],
    loan_stats: LoanStatsSnapshot,
    user_role: str | None,
) -> str:
    question = message.strip()
    lowered = question.lower()

    if _matches_any(lowered, question, ("rule", "policy", "חוק", "כלל")):
        role_note = (
            f"You are signed in as {user_role}."
            if user_role
            else "Sign in as Reader or Librarian to use protected features."
        )
        return f"{_LIBRARY_RULES}\n\n{role_note}\n\n[Mock RAG fallback - Ollama is offline]"

    if _matches_any(
        lowered,
        question,
        (
            "most borrowed",
            "most popular",
            "top borrowed",
            "borrow count",
            "הכי מושאל",
            "הכי פופולר",
            "השאלות",
        ),
    ):
        return _mock_most_borrowed_reply(loan_stats, books)

    if _matches_any(lowered, question, ("recommend", "suggest", "המלצ", "מומלץ")):
        available_books = [book for book in books if book.available > 0]
        if not available_books:
            return (
                "I could not find available books to recommend right now. "
                "Try again after new copies are added.\n\n[Mock RAG fallback - Ollama is offline]"
            )
        picks = available_books[:3]
        lines = ["Here are a few available books you may enjoy:"]
        lines.extend(
            f"- {book.title} by {book.author} ({book.genre})"
            for book in picks
        )
        lines.append("\n[Mock RAG fallback - Ollama is offline]")
        return "\n".join(lines)

    if _matches_any(lowered, question, ("available", "stock", "זמין", "מלאי")):
        available_count = sum(1 for book in books if book.available > 0)
        unavailable_count = len(books) - available_count
        return (
            f"Catalog status: {available_count} book title(s) currently available to borrow, "
            f"{unavailable_count} unavailable.\n\n[Mock RAG fallback - Ollama is offline]"
        )

    matched = _search_books(question, books)
    if matched:
        lines = [f"I found {len(matched)} matching book(s) in the catalog:"]
        lines.extend(
            f"- {book.title} by {book.author} | genre={book.genre} | available={book.available}"
            for book in matched[:5]
        )
        lines.append("\n[Mock RAG fallback - Ollama is offline]")
        return "\n".join(lines)

    if not books:
        return (
            "The catalog is empty. Librarians can add books through the command form.\n\n"
            "[Mock RAG fallback - Ollama is offline]"
        )

    return (
        "I can help with library rules, recommendations, availability, borrow popularity, "
        "or smart catalog search. "
        f"The catalog currently contains {len(books)} book(s) and "
        f"{loan_stats.total_loans} loan record(s). "
        "Try asking which book is most borrowed, or which titles are available.\n\n"
        "[Mock RAG fallback - Ollama is offline]"
    )


def _mock_most_borrowed_reply(
    loan_stats: LoanStatsSnapshot,
    books: list[BookReadModel],
) -> str:
    if not loan_stats.top_books:
        return (
            "There is no borrow history yet, so I cannot determine the most borrowed book.\n\n"
            "[Mock RAG fallback - Ollama is offline]"
        )

    author_by_id = {book.id: book.author for book in books}
    top = loan_stats.top_books[0]
    author = author_by_id.get(top.book_id, "unknown author")
    lines = [
        f"The most borrowed book is '{top.book_title}' by {author} "
        f"with {top.total_borrows} total loan(s) "
        f"({top.active_borrows} active, {top.returned_borrows} returned).",
        "",
        "Top borrowed titles:",
    ]
    for index, item in enumerate(loan_stats.top_books[:5], start=1):
        item_author = author_by_id.get(item.book_id, "unknown author")
        lines.append(
            f"{index}. {item.book_title} by {item_author} — {item.total_borrows} borrows"
        )
    lines.append("\n[Mock RAG fallback - Ollama is offline]")
    return "\n".join(lines)


def _search_books(question: str, books: list[BookReadModel]) -> list[BookReadModel]:
    tokens = [token for token in re.split(r"\W+", question.lower()) if len(token) >= 3]
    if not tokens:
        return []

    scored: list[tuple[int, BookReadModel]] = []
    for book in books:
        haystack = f"{book.title} {book.author} {book.genre} {book.isbn}".lower()
        score = sum(1 for token in tokens if token in haystack)
        if score > 0:
            scored.append((score, book))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [book for _, book in scored]


def _matches_any(lowered: str, original: str, keywords: tuple[str, ...]) -> bool:
    return any(keyword in lowered or keyword in original for keyword in keywords)
