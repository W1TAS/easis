#!/usr/bin/env python3
"""
Corpus Manager - Startup Script
Run: python run.py
Then open: http://localhost:5000
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app import app
from models.database import init_db

if __name__ == '__main__':
    print("=" * 50)
    print("  CORPUS MANAGER — English Music (Variant 21)")
    print("=" * 50)
    print("  Initializing database...")
    init_db()
    print("  Database ready.")
    print("  Starting server at http://localhost:5000")
    print("  Press Ctrl+C to stop.")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)
