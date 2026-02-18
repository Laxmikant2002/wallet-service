import os
import pytest
from fastapi.testclient import TestClient
from main import app
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
import models
from database import Base, get_db

# Use in-memory SQLite for isolation
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables once per test session (they'll be in memory)
@pytest.fixture(scope="session", autouse=True)
def create_tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()

# Provide a fresh session for each test
@pytest.fixture(scope="function")
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

# Clear all tables before each test for isolation
@pytest.fixture(autouse=True)
def clear_db(db_session):
    """Clear all data before each test."""
    for table in reversed(Base.metadata.sorted_tables):
        db_session.execute(table.delete())
    db_session.commit()

# Override dependency with the test session
@pytest.fixture(scope="function")
def client(db_session: Session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)

def test_topup_and_balance(client, db_session):
    # Create user
    user = models.Wallet(user_id="testuser", balance=0)
    db_session.add(user)
    db_session.commit()

    resp = client.post("/api/wallet/topup", json={
        "user_id": "testuser",
        "amount": 100,
        "idempotency_key": "abc123"
    })
    assert resp.status_code == 200
    assert resp.json()["balance"] == 100

    resp = client.get("/api/wallet/balance/testuser")
    assert resp.json()["balance"] == 100

def test_idempotency(client, db_session):
    user = models.Wallet(user_id="idempotent", balance=0)
    db_session.add(user)
    db_session.commit()

    resp1 = client.post("/api/wallet/topup", json={
        "user_id": "idempotent",
        "amount": 50,
        "idempotency_key": "unique-key"
    })
    resp2 = client.post("/api/wallet/topup", json={
        "user_id": "idempotent",
        "amount": 50,
        "idempotency_key": "unique-key"
    })
    assert resp1.status_code == 200
    assert resp2.status_code == 200
    assert resp1.json() == resp2.json()
    assert resp2.json()["balance"] == 50

    # Verify final balance in DB
    user = db_session.query(models.Wallet).filter_by(user_id="idempotent").first()
    assert user.balance == 50

def test_spend_and_insufficient(client, db_session):
    user = models.Wallet(user_id="spender", balance=30)
    db_session.add(user)
    db_session.commit()

    resp = client.post("/api/wallet/spend", json={
        "user_id": "spender",
        "amount": 20,
        "idempotency_key": "spend1"
    })
    assert resp.status_code == 200
    assert resp.json()["balance"] == 10

    resp = client.post("/api/wallet/spend", json={
        "user_id": "spender",
        "amount": 20,
        "idempotency_key": "spend2"
    })
    assert resp.status_code == 400
    assert "Insufficient balance" in resp.text
