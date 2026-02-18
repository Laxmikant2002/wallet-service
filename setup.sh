#!/bin/bash
# setup.sh: Setup script for wallet-service

# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run seed script
python seed.py

echo "Setup complete!"
