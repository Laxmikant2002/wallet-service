import logging
logging.basicConfig(level=logging.INFO)

# main.py
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from database import get_db, engine
import models
from datetime import datetime, timedelta
from sqlalchemy import delete

# Create tables (optional – they should already exist from seed)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Wallet Service")

# Helper to clean up old idempotency keys (TTL = 24 hours)
def cleanup_idempotency_keys(db: Session, ttl_hours: int = 24):
    expiry = datetime.utcnow() - timedelta(hours=ttl_hours)
    db.execute(
        delete(models.IdempotencyKey).where(models.IdempotencyKey.created_at < expiry)
    )

# Optional: FastAPI endpoint to trigger cleanup manually (for demonstration)
@app.delete("/api/idempotency/cleanup")
def cleanup_idempotency_endpoint(db: Session = Depends(get_db)):
    try:
        cleanup_idempotency_keys(db)
        db.commit()
        return {"detail": "Old idempotency keys cleaned up."}
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Cleanup failed.")

# Pydantic schemas
class TopupRequest(BaseModel):
    user_id: str
    amount: int
    idempotency_key: str

class BonusRequest(BaseModel):
    user_id: str
    amount: int
    idempotency_key: str

class SpendRequest(BaseModel):
    user_id: str
    amount: int
    idempotency_key: str

class BalanceResponse(BaseModel):
    user_id: str
    balance: int

# Helper to check idempotency
def check_idempotency(db: Session, key: str):
    existing = db.query(models.IdempotencyKey).filter(models.IdempotencyKey.key == key).first()
    logging.info(f"check_idempotency({key}): found={existing is not None}")
    return existing

def store_idempotency(db: Session, key: str, response: dict):
    logging.info(f"store_idempotency({key}): storing response {response}")
    db.add(models.IdempotencyKey(key=key, response=response))

# Endpoints
@app.post("/api/wallet/topup", response_model=BalanceResponse)
def topup(request: TopupRequest, db: Session = Depends(get_db)):
    try:
        # Idempotency check
        existing = check_idempotency(db, request.idempotency_key)
        if existing:
            return existing.response

        # Find user wallet for optimistic locking
        wallet = db.query(models.Wallet).filter(models.Wallet.user_id == request.user_id).first()
        if not wallet:
            raise HTTPException(status_code=404, detail="User not found")

        from sqlalchemy import update
        result = db.execute(
            update(models.Wallet)
            .where(models.Wallet.user_id == request.user_id, models.Wallet.version == wallet.version)
            .values(balance=wallet.balance + request.amount, version=wallet.version + 1)
            .returning(models.Wallet)
        )
        updated_wallet = result.fetchone()
        if not updated_wallet:
            raise HTTPException(status_code=409, detail="Concurrent update detected, retry")

        # Record transaction
        tx = models.Transaction(
            idempotency_key=request.idempotency_key,
            to_wallet_id=wallet.id,
            amount=request.amount,
            type="topup"
        )
        db.add(tx)

        # Store idempotency response
        response = {"user_id": request.user_id, "balance": wallet.balance + request.amount}
        store_idempotency(db, request.idempotency_key, response)

        db.commit()
        return response
    except Exception:
        db.rollback()
        raise

@app.post("/api/wallet/bonus", response_model=BalanceResponse)
def bonus(request: BonusRequest, db: Session = Depends(get_db)):
    try:
        # Similar to topup, but from system account (treasury)
        existing = check_idempotency(db, request.idempotency_key)
        if existing:
            return existing.response

        # Find user wallet and treasury
        wallet = db.query(models.Wallet).filter(models.Wallet.user_id == request.user_id).first()
        if not wallet:
            raise HTTPException(status_code=404, detail="User not found")
        treasury = db.query(models.Wallet).filter(models.Wallet.user_id == "treasury").first()
        if not treasury or treasury.balance < request.amount:
            raise HTTPException(status_code=400, detail="Insufficient system funds")

        from sqlalchemy import update
        # Update treasury (deduct)
        treasury_result = db.execute(
            update(models.Wallet)
            .where(models.Wallet.user_id == "treasury", models.Wallet.version == treasury.version)
            .values(balance=treasury.balance - request.amount, version=treasury.version + 1)
            .returning(models.Wallet)
        )
        updated_treasury = treasury_result.fetchone()
        if not updated_treasury:
            raise HTTPException(status_code=409, detail="Concurrent update detected, retry")

        # Update user wallet (credit)
        wallet_result = db.execute(
            update(models.Wallet)
            .where(models.Wallet.user_id == request.user_id, models.Wallet.version == wallet.version)
            .values(balance=wallet.balance + request.amount, version=wallet.version + 1)
            .returning(models.Wallet)
        )
        updated_wallet = wallet_result.fetchone()
        if not updated_wallet:
            raise HTTPException(status_code=409, detail="Concurrent update detected, retry")

        tx = models.Transaction(
            idempotency_key=request.idempotency_key,
            from_wallet_id=treasury.id,
            to_wallet_id=wallet.id,
            amount=request.amount,
            type="bonus"
        )
        db.add(tx)

        response = {"user_id": request.user_id, "balance": wallet.balance + request.amount}
        store_idempotency(db, request.idempotency_key, response)
        db.commit()
        return response
    except Exception:
        db.rollback()
        raise

@app.post("/api/wallet/spend", response_model=BalanceResponse)
def spend(request: SpendRequest, db: Session = Depends(get_db)):
    existing = check_idempotency(db, request.idempotency_key)
    if existing:
        return existing.response

    try:
        wallet = db.query(models.Wallet).filter(models.Wallet.user_id == request.user_id).first()
        if not wallet:
            raise HTTPException(status_code=404, detail="User not found")

        if wallet.balance < request.amount:
            raise HTTPException(status_code=400, detail="Insufficient balance")

        from sqlalchemy import update
        result = db.execute(
            update(models.Wallet)
            .where(models.Wallet.user_id == request.user_id, models.Wallet.version == wallet.version)
            .values(balance=wallet.balance - request.amount, version=wallet.version + 1)
            .returning(models.Wallet)
        )
        updated_wallet = result.fetchone()
        if not updated_wallet:
            raise HTTPException(status_code=409, detail="Concurrent update detected, retry")

        tx = models.Transaction(
            idempotency_key=request.idempotency_key,
            from_wallet_id=wallet.id,
            amount=request.amount,
            type="purchase"
        )
        db.add(tx)

        response = {"user_id": request.user_id, "balance": wallet.balance - request.amount}
        store_idempotency(db, request.idempotency_key, response)
        db.commit()
        return response
    except Exception:
        db.rollback()
        raise

@app.get("/api/wallet/balance/{user_id}", response_model=BalanceResponse)
def get_balance(user_id: str, db: Session = Depends(get_db)):
    wallet = db.query(models.Wallet).filter(models.Wallet.user_id == user_id).first()
    if not wallet:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id, "balance": wallet.balance}