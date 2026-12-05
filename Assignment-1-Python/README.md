# AccuKnox AI Security Engineer – Python Programming & Database Assignment

A modular, production-style Python 3 project implementing all three programming problems from **Assignment 1** of the AccuKnox AI Security Engineer recruitment assessment.

Each problem runs independently, separates configuration, API/file I/O, validation, database persistence, and presentation logic, uses parameterized SQLite queries, and includes automated `pytest` tests.

---

## Project Overview & Assignment Descriptions

1. **Problem 1 – API Data Retrieval and Storage Using SQLite (`problem1_books/`)**
   - Connects to the public Open Library Search REST API via HTTP `GET` (`requests`).
   - Validates and normalizes titles, multi-author lists, publication years, and external identifiers (`key`), skipping malformed entries with `WARNING` logs.
   - Persists books into `problem1_books/books.db` using parameterized SQLite queries, transactions with rollback on failure, and duplicate prevention via `external_id`.
   - Queries SQLite directly and displays the stored records alongside insertion/duplicate counts.

2. **Problem 2 – Student Data Processing and Visualization (`problem2_student_analysis/`)**
   - Fetches student test score JSON records via HTTP `GET` from a REST endpoint (`api_client.py`), completely decoupled from data analysis (`data_processor.py`).
   - Includes a local Flask mock REST API (`mock_api.py`) serving realistic student records since no stable, unauthenticated public student-score API exists.
   - Validates student IDs, names, numeric scores (`0–100`), duplicate student IDs, and empty datasets, reporting invalid records explicitly.
   - Computes average, highest, lowest, passed (`score >= 40`), and failed counts, and saves a Matplotlib bar chart to `problem2_student_analysis/output/student_scores.png`.

3. **Problem 3 – CSV Data Import into SQLite Database (`problem3_csv_import/`)**
   - Reads `problem3_csv_import/users.csv` using Python's built-in `csv` module.
   - Validates file existence, non-empty content, required headers (`name`, `email`), row structure, non-empty names, and email syntax (`validator.py`).
   - Trims whitespace, normalizes email addresses to lowercase, detects duplicates within the CSV and against SQLite (`users.db`), and supports safe repeated imports.
   - Outputs an import summary with per-row reasons for every skipped duplicate or invalid record.

---

## Technologies Used

- **Python 3.12** (compatible with Python 3.10+)
- **Standard Library:** `sqlite3`, `csv`, `logging`, `argparse`, `dataclasses`, `pathlib`, `re`, `threading`
- **Third-Party Libraries (`requirements.txt`):**
  - `requests` – HTTP client for REST API integration
  - `matplotlib` – Bar chart generation (`Agg` non-interactive backend)
  - `Flask` – Local mock REST API for Problem 2
  - `pytest` – Automated unit and integration testing
  - `streamlit` – Interactive Python web dashboard (`app.py`, `ui/`)

---

## Project Directory Structure

```text
python_assignment/
│
├── problem1_books/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── api_client.py
│   ├── database.py
│   ├── main.py
│   └── books.db              # Generated when Problem 1 is run (ignored by Git)
│
├── problem2_student_analysis/
│   ├── __init__.py
│   ├── config.py
│   ├── api_client.py
│   ├── data_processor.py
│   ├── mock_api.py
│   ├── main.py
│   └── output/
│       └── student_scores.png # Generated when Problem 2 is run (ignored by Git)
│
├── problem3_csv_import/
│   ├── __init__.py
│   ├── config.py
│   ├── validator.py
│   ├── database.py
│   ├── main.py
│   ├── users.csv
│   └── users.db              # Generated when Problem 3 is run (ignored by Git)
│
├── tests/
│   ├── __init__.py
│   ├── test_books.py
│   ├── test_student_analysis.py
│   ├── test_csv_import.py
│   └── test_ui.py
│
├── ui/
│   ├── __init__.py
│   ├── styles.py
│   ├── books_page.py
│   ├── students_page.py
│   └── csv_import_page.py
│
├── app.py                     # Streamlit dashboard entry point (`streamlit run app.py`)
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Installation (Windows PowerShell)

1. **Prerequisites:** Python 3.10 or higher installed and available on `PATH`.
2. **Navigate to the project root and create a virtual environment:**

```powershell
cd C:\Users\merin\projects\python_assignment
python -m venv venv
venv\Scripts\activate
```

3. **Install dependencies (includes backend + Streamlit UI):**

```powershell
pip install -r requirements.txt
```

---

## Running the Streamlit Dashboard

Launch the interactive web dashboard (**Python Data Management Dashboard**) from the project root:

```powershell
streamlit run app.py
```

*(If running without activating `venv`, use `.\venv\Scripts\streamlit.exe run app.py`.)*

### Dashboard Architecture & Modules

The Streamlit presentation layer (`app.py` and `ui/`) is strictly decoupled from backend business logic and delegates directly to the existing modules:

- **`app.py` & `ui/styles.py`:** Configures page layout, responsive styling, custom header banner (`Python Data Management Dashboard` / `AccuKnox Technical Assessment – Python & Database`), and sidebar navigation across all three modules.
- **Module 1 – Books Management (`ui/books_page.py`):**
  - Reuses `problem1_books.api_client.fetch_books` and `problem1_books.database` (`initialize_database`, `create_table`, `insert_books`, `get_all_books`, `close_connection`).
  - Provides **Fetch Books** and **Refresh Database View** actions, summary cards (total stored books, newly inserted, duplicates skipped), table filtering, and clean API/DB error alerts.
- **Module 2 – Student Performance (`ui/students_page.py`):**
  - Reuses `problem2_student_analysis.api_client.fetch_student_records`, `data_processor.validate_and_process_records`, `data_processor.generate_score_chart`, and `main.running_mock_server`.
  - Supports either the built-in local Flask mock API (via real HTTP `GET`) or a custom external API URL, displaying summary cards, invalid record details, an interactive Altair bar chart with a horizontal average reference line, and a PNG download button (`student_scores.png`).
- **Module 3 – CSV User Import (`ui/csv_import_page.py`):**
  - Reuses `problem3_csv_import.main._validate_headers`, `problem3_csv_import.main.import_users_from_csv`, and `problem3_csv_import.database` (`get_all_users`, etc.).
  - Supports CSV file upload, pre-import header/UTF-8 structure validation and preview, session-aware duplicate protection across reruns, skipped-record reason reporting, and a live SQLite users table.

---

## Running the CLI Applications

All three applications can be run from the repository root (or from inside each problem directory).

### Problem 1 – Books API & SQLite

```powershell
python problem1_books\main.py
```

Optional flags:

```powershell
python problem1_books\main.py --query "python programming" --limit 10
```

### Problem 2 – Student Performance Analysis

**Option A (Two-Terminal Flow – Recommended for inspecting the live API):**

Terminal 1 – start the local Flask mock REST API:

```powershell
python problem2_student_analysis\mock_api.py
```

Terminal 2 – fetch from `http://127.0.0.1:5000/api/students`, analyze, and generate the chart:

```powershell
python problem2_student_analysis\main.py
```

**Option B (Single-Command Self-Contained Run):**

Starts the Flask mock server on a local ephemeral port, performs a real HTTP `GET` request via `requests`, generates the chart, and shuts the server down cleanly:

```powershell
python problem2_student_analysis\main.py --with-mock-server
```

**Option C (Custom External API Endpoint):**

```powershell
python problem2_student_analysis\main.py --api-url https://example.com/api/students
```

> **Fallback / Testing Procedure:** Failed API requests are never silently replaced with hardcoded data. If the API server is unavailable, `main.py` logs an `ERROR` and exits with status code `1`, instructing you to start `mock_api.py` or pass `--with-mock-server`. Automated tests verify both live Flask routing (via `app.test_client()`) and failure paths without requiring network access.

### Problem 3 – CSV User Import

```powershell
python problem3_csv_import\main.py
```

Run it a second time to verify idempotency (duplicate emails already stored in `users.db` are skipped):

```powershell
python problem3_csv_import\main.py
```

Optional flags:

```powershell
python problem3_csv_import\main.py --csv-path problem3_csv_import\users.csv --db-path problem3_csv_import\users.db
```

---

## Running Automated Tests

Tests use temporary directories (`tmp_path`) and mocked HTTP responses so they do not depend on internet connectivity or modify production databases.

```powershell
pytest -v
```

---

## Database Schemas

### 1. `problem1_books/books.db` – Table `books`

| Column             | Type        | Constraints                         | Description                                      |
| ------------------ | ----------- | ----------------------------------- | ------------------------------------------------ |
| `id`               | `INTEGER`   | `PRIMARY KEY AUTOINCREMENT`         | Auto-incremented internal row ID                 |
| `title`            | `TEXT`      | `NOT NULL`                          | Cleaned book title                               |
| `author`           | `TEXT`      | Nullable                            | Comma-separated normalized author names          |
| `publication_year` | `INTEGER`   | Nullable                            | Validated 4-digit publication year               |
| `external_id`      | `TEXT`      | `UNIQUE`                            | Open Library work key (e.g., `/works/OL30906747W`) |
| `created_at`       | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP`         | UTC insertion timestamp                          |

### 2. `problem3_csv_import/users.db` – Table `users`

| Column       | Type        | Constraints                 | Description                                  |
| ------------ | ----------- | --------------------------- | -------------------------------------------- |
| `id`         | `INTEGER`   | `PRIMARY KEY AUTOINCREMENT` | Auto-incremented internal user ID            |
| `name`       | `TEXT`      | `NOT NULL`                  | Trimmed user display name                    |
| `email`      | `TEXT`      | `NOT NULL UNIQUE`           | Lowercased, trimmed unique email address     |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | UTC insertion timestamp                      |

---

## API Endpoints & Assumptions

- **Problem 1 Endpoint:** `GET https://openlibrary.org/search.json?q=<query>&limit=<limit>&fields=key,title,author_name,first_publish_year`
  - **Assumptions:**
    - Open Library requires no API key; a descriptive `User-Agent` header is included per Open Library guidelines.
    - `first_publish_year` is optional in some Open Library records; when present, it must be an integer between `1000` and `current_year + 1`, otherwise the record is skipped as malformed.
    - Multiple authors are deduplicated (case-insensitively) and joined with `", "`.
    - When `external_id` (`key`) is absent, duplicate detection falls back to matching `(title, author, publication_year)`.
- **Problem 2 Endpoint:** `GET http://127.0.0.1:5000/api/students` (served by `problem2_student_analysis/mock_api.py`, plus `GET /health`).
  - **Assumptions:**
    - Passing score threshold is `40` (`score >= 40`).
    - Valid scores are finite numeric values (`int`/`float`, excluding `bool`) within `0–100`.
    - If duplicate `student_id`s appear in the payload, the first valid entry is retained and subsequent duplicates are reported in the skipped-record list.
- **Problem 3 CSV Input (`problem3_csv_import/users.csv`):**
  - **Assumptions:**
    - Required headers `name` and `email` are matched case-insensitively after trimming header whitespace.
    - Email validation checks syntactic structure (`local@domain.tld`, no consecutive dots, max length 254). **It does not verify that an email domain or mailbox actually exists.**

---

## Sample Input and Output

### Problem 1 Sample Output (Initial Run & Repeated Run)

```text
BOOK DATABASE
ID | TITLE                           | AUTHOR                   | PUBLICATION YEAR
----------------------------------------------------------------------------------
1  | Core Python Programming         | R. Nageswara Rao         | 2016
2  | Black Hat Python                | Justin Seitz, Tim Arnold | 2014
3  | Core Python programming         | Wesley Chun              | 2006
4  | Python Programming              | Reema Thareja            | 2019
5  | Python programming              | John M. Zelle            | 2003
6  | Learning Python                 | Mark Lutz, David Ascher  | 1999
7  | Python                          | Joshua Welsh             | 2017
8  | Python Programming              | Sarah Stewart            | 2019
9  | Python Programming Crash Course | Alex Jaxson              | 2022
10 | Python Programming              | Adam Stewart             | 2016

Total records: 10
Newly inserted: 10
Duplicates skipped: 0
```

Running `python problem1_books\main.py` again reports:

```text
Total records: 10
Newly inserted: 0
Duplicates skipped: 10
```

### Problem 2 Sample Output

```text
STUDENT PERFORMANCE ANALYSIS
Total students: 5
Average score: 84.00
Highest score: 95
Lowest score: 70
Passed students: 5
Failed students: 0

Chart saved to: C:\Users\merin\projects\python_assignment\problem2_student_analysis\output\student_scores.png
```

### Problem 3 Sample Input (`problem3_csv_import/users.csv`)

```csv
name,email
John,john@example.com
David,david@example.com
Sarah,sarah@example.com
Alex,alex@example.com
Mary,mary@example.com
Emma,emma@example.com
Liam,liam@example.com
John Duplicate,JOHN@example.com
Sarah Duplicate, sarah@example.com 
Invalid User,not-an-email
```

### Problem 3 Sample Output (First Run)

```text
CSV IMPORT SUMMARY
Total records processed: 10
Successfully inserted: 7
Duplicate records skipped: 2
Invalid records skipped: 1

Skipped record details:
  - Row 9 [DUPLICATE]: Duplicate email within CSV: john@example.com
  - Row 10 [DUPLICATE]: Duplicate email within CSV: sarah@example.com
  - Row 11 [INVALID]: Invalid email format: 'not-an-email'
```

---

## Error-Handling Approach

- **Explicit Exception Types:** Custom exceptions (`BookAPIError`, `BookDatabaseError`, `StudentAPIError`, `CSVImportError`, `UserDatabaseError`) wrap lower-level `requests`, `json`, `csv`, `OSError`, and `sqlite3` failures with clear user-facing diagnostics.
- **No Silent Fallbacks:** Network, HTTP, timeout, and malformed file errors fail loudly with non-zero exit codes rather than substituting hardcoded data.
- **Transactional Integrity:** All database writes use parameterized SQL (`?` placeholders) and rollback on failure; connections are always closed in `finally` blocks.
- **Structured Logging:** Uses Python's `logging` module with `INFO` for normal flow, `WARNING` for skipped/malformed records, and `ERROR` for system/API/DB failures, avoiding sensitive data in logs.

---

## Known Limitations

- **Problem 1:** Depends on internet access to `openlibrary.org`; Open Library search rankings can shift over time.
- **Problem 2:** Uses a local Flask mock REST API (`mock_api.py`) for deterministic student test scores because no unauthenticated public student-score API exists; `--api-url` allows pointing at any compatible external endpoint.
- **Problem 3:** Email validation is syntactic only (regex + structural checks) and does not perform DNS MX lookups or SMTP mailbox verification. Large CSV imports check/insert rows individually rather than bulk-loading, prioritizing clear per-row error reporting over raw throughput.
