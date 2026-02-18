-- Pre-seed asset types
INSERT INTO asset_types (name) VALUES ('Gold Coins'), ('Diamonds'), ('Loyalty Points');

-- Pre-seed system account
INSERT INTO wallets (user_id, balance, is_system, version) VALUES ('treasury', 1000000, TRUE, 1);

-- Pre-seed user accounts
INSERT INTO wallets (user_id, balance, is_system, version) VALUES ('user_alice', 1000, FALSE, 1), ('user_bob', 500, FALSE, 1);
