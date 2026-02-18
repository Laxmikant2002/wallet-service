# Wallet Service

## Overview

This service manages user balances for application-specific credits (e.g., Gold Coins, Diamonds, Loyalty Points) in a closed-loop system. It ensures data integrity, supports transactional operations, and is designed for high-traffic environments.

## Tech Stack

- **Backend:** Python (FastAPI)
- **Database:** PostgreSQL (ACID compliant)
- **ORM:** SQLAlchemy

## Setup Instructions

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

### 4. Configure Environment Variables

Edit the `.env` file with your PostgreSQL connection string:

```
DATABASE_URL=postgresql://<user>:<password>@<host>/<db>?sslmode=require
```

### 5. Seed the Database

```
python seed.py
```

### 6. Run the API Server

```
uvicorn main:app --reload
```

Visit [http://localhost:8000/docs](http://localhost:8000/docs) for the interactive API documentation.

## Concurrency & Idempotency Strategy

- **Database Transactions:** All balance-changing operations are wrapped in transactions to ensure atomicity.
- **Optimistic Locking:** The `version` field in the `Wallet` model prevents race conditions.
- **Idempotency:** Each transaction uses an `idempotency_key` to prevent duplicate processing.

## Pre-seeded Data

- Asset Types: Gold Coins, Diamonds, Loyalty Points
- System Account: Treasury (1,000,000 balance)
- User Accounts: user_alice (1,000), user_bob (500)

## Deliverables

- Source code
- `seed.py` for data seeding
- `.env` for configuration
- This `README.md`

---

For any issues, please contact the maintainer.
