# Database Schema & Event Sourcing Specifications

This document defines the relational database schema hosted on **Somee.com**, implemented using the **Event Sourcing** pattern to maintain an immutable log of state changes.

---

## 1. The Write Model (Event Store)
In Event Sourcing, all updates are captured as an append-only sequence of events. Every state change in the library system is saved into the `Events` table.

### Table: `Events`
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| **EventId** | BIGINT | PRIMARY KEY, IDENTITY | Unique auto-incrementing identifier for the event. |
| **AggregateId** | UNIQUEIDENTIFIER | NOT NULL | UUID linking all events belonging to a single entity (e.g., a specific Book or User). |
| **AggregateType**| VARCHAR(50) | NOT NULL | The entity type (`Book`, `User`, `Loan`). |
| **EventType** | VARCHAR(100) | NOT NULL | The exact domain event type (e.g., `BookCreated`, `BookBorrowed`, `BookReturned`)[cite: 1]. |
| **EventData** | NVARCHAR(MAX) | NOT NULL | A JSON payload storing the specific parameters of the event. |
| **Timestamp** | DATETIME | DEFAULT GETDATE() | The exact time the event occurred. |
| **Version** | INT | NOT NULL | Incremental version number for the specific AggregateId (for optimistic concurrency control). |

---

## 2. The Read Model (Projections)
The Read Model represents the current materialized state computed by aggregating the historical event log[cite: 1]. These tables are optimized for quick queries and data presentation via **PySide6** and **QtCharts**[cite: 1].

### Table: `BooksView`
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| **BookId** | UNIQUEIDENTIFIER | PRIMARY KEY | The original AggregateId of the book. |
| **Title** | NVARCHAR(255) | NOT NULL | The title of the book[cite: 1]. |
| **Author** | NVARCHAR(255) | NOT NULL | The author of the book[cite: 1]. |
| **Genre** | VARCHAR(100) | NOT NULL | The genre of the book (used for QtCharts segmentation)[cite: 1]. |
| **ISBN** | VARCHAR(20) | UNIQUE, NOT NULL | International Standard Book Number. |
| **TotalCopies** | INT | NOT NULL | Total copies owned by the library. |
| **AvailableCopies**| INT | NOT NULL | Current available stock for borrowing[cite: 1]. |

### Table: `UsersView`
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| **UserId** | UNIQUEIDENTIFIER | PRIMARY KEY | The original AggregateId of the user. |
| **Username** | VARCHAR(150) | UNIQUE, NOT NULL | Unique credential login name[cite: 1]. |
| **PasswordHash** | VARCHAR(255) | NOT NULL | Secured credential hash value for system authentication[cite: 1]. |
| **Role** | VARCHAR(20) | NOT NULL | Access permission role (`Librarian` or `Reader`). |