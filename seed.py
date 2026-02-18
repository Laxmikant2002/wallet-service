from database import SessionLocal, engine
from models import Base, AssetType, Wallet

def seed():
    # Create tables (if they don't exist)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 1. Asset Types
        assets = [
            AssetType(name="Gold Coins"),
            AssetType(name="Diamonds"),
            AssetType(name="Loyalty Points")
        ]
        db.add_all(assets)

        # 2. System Account (Treasury)
        system = Wallet(
            user_id="treasury",
            balance=1_000_000,
            is_system=True
        )
        db.add(system)

        # 3. User Accounts
        user1 = Wallet(user_id="user_alice", balance=1000)
        user2 = Wallet(user_id="user_bob", balance=500)
        db.add_all([user1, user2])

        db.commit()
        print("✅ Database seeded successfully!")
    except Exception as e:
        db.rollback()
        print(f"❌ Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed()