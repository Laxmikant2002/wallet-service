
import os
import pytest
from fastapi.testclient import TestClient
from main import app
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import models
from database import Base, get_db

# Use a separate test database (SQLite in-memory for speed)
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override the get_db dependency and ensure tables are created for each test
@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)

def test_topup_and_balance(client):
    # Create user wallet
    db = TestingSessionLocal()
    user = models.Wallet(user_id="testuser", balance=0)
    db.add(user)
    db.commit()
    db.close()

    # Top up
    resp = client.post("/api/wallet/topup", json={
        "user_id": "testuser",
        "amount": 100,
        "idempotency_key": "abc123"
    })
    assert resp.status_code == 200
    assert resp.json()["balance"] == 100

    # Check balance
    resp = client.get("/api/wallet/balance/testuser")
    assert resp.status_code == 200
    assert resp.json()["balance"] == 100

def test_idempotency(client):
    db = TestingSessionLocal()
    user = models.Wallet(user_id="idempotent", balance=0)
    db.add(user)
    db.commit()
    db.close()

    # First topup
    resp1 = client.post("/api/wallet/topup", json={
        "user_id": "idempotent",
        "amount": 50,
        "idempotency_key": "unique-key"
    })
    # Duplicate topup with same idempotency key
    resp2 = client.post("/api/wallet/topup", json={
        "user_id": "idempotent",
        "amount": 50,
        "idempotency_key": "unique-key"
    })
    assert resp1.json() == resp2.json()
    assert resp2.json()["balance"] == 50

def test_spend_and_insufficient(client):
    db = TestingSessionLocal()
    user = models.Wallet(user_id="spender", balance=30)
    db.add(user)
    db.commit()
    db.close()

    # Spend within balance
    resp = client.post("/api/wallet/spend", json={
        "user_id": "spender",
        "amount": 20,
        "idempotency_key": "spend1"
    })
    assert resp.status_code == 200
    assert resp.json()["balance"] == 10

    # Spend over balance
    resp = client.post("/api/wallet/spend", json={
        "user_id": "spender",
        "amount": 20,
        "idempotency_key": "spend2"
    })
    assert resp.status_code == 400
    assert "Insufficient balance" in resp.text
