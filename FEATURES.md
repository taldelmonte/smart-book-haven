# System Features & Functional Specifications

## 1. Core Book & Inventory Management (Commands & Queries)[cite: 1]
- **Catalog Management:** Add new literary assets with comprehensive metadata (Title, Author, Genre, ISBN, Publication Year, Total Copies)[cite: 1].
- **Advanced Search Filter:** Fast data retrieval filtering books by title, author, or genre[cite: 1].
- **Inventory Control:** Track and execute real-time state changes for book borrowing and returns[cite: 1].

## 2. User Authentication & Authorization
- Secure user session management supporting distinct roles (Librarians and Readers) with mandatory authentication upon system entry[cite: 1].
- Role-based personal areas:
  - Readers can browse, borrow books for themselves, return their own active loans, and view only their personal loan statistics.
  - Librarians can add, edit, and delete books, inspect all loans, and view classified operational statistics. Librarians cannot borrow books through the reader borrowing flow.
- Protected backend command/query routes enforce JWT role permissions in addition to UI-level button visibility.

## 3. Data Analytics & Visualization
- Dynamic graphical reporting of library inventory distribution across various genres using the **QtCharts** library[cite: 1].
- Reader dashboards show personal borrowing activity, favorite genres, and loan status graphs.
- Librarian dashboards show catalog totals, availability, active loans, registered users, and genre distribution.

## 4. Book Cover Images
- Book records support optional persisted cover image URLs.
- Librarians can upload cover images to Cloudinary and store the resulting secure URL in the book read model.
- Google Books metadata lookup remains available for ISBN enrichment and cover previews.

## 5. Intelligent AI Domain Expert (RAG)
- Interactive AI Assistant allowing users to consult on complex literary concepts, summaries, or metadata analysis based on pre-loaded document stores[cite: 1].