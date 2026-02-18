# Wallet Service

## Overview

This service manages user balances for application-specific credits (e.g., Gold Coins, Diamonds, Loyalty Points) in a closed-loop system. It ensures data integrity, supports transactional operations, and is designed for high-traffic environments.

git clone <your-repo-url>
pip install -r requirements.txt

## Tech Stack

- **Backend:** Python (FastAPI)
- **ORM:** SQLAlchemy

## Project Setup & Testing (No Database Required)

**Note:** This project currently requires a working database connection to run and pass tests. If no database is configured or accessible, tests and API endpoints will not function. Please ensure you have a valid database setup and update your configuration accordingly.

### 1. Clone the Repository

```
git clone <your-repo-url>
cd wallet-service
```

### 2. Create and Activate Virtual Environment

```
python -m venv venv
venv\Scripts\activate  # On Windows
# or
source venv/bin/activate  # On Mac/Linux
```

### 3. Install Dependencies

```
pip install -r requirements.txt
```

### 4. Run the API Server (Optional)

You can start the FastAPI server for manual testing:

```
uvicorn main:app --reload
```

Visit [http://localhost:8000/docs](http://localhost:8000/docs) for the interactive API documentation.

### 5. Run Automated Tests

All business logic and API endpoints are covered by automated tests using pytest. No database setup is required:

```
pytest
```

---

## Concurrency & Idempotency Strategy

- **Transactions:** All balance-changing operations are wrapped in transactions to ensure atomicity.
- **Optimistic Locking:** The `version` field in the `Wallet` model prevents race conditions.
- **Idempotency:** Each transaction uses an `idempotency_key` to prevent duplicate processing.

## Deliverables

- Source code
- Automated tests (no database required)
- This `README.md`

---

For any issues, please contact the maintainer.
