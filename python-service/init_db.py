"""
Entry point to initialise and seed the LeadIQ Python service database.

Usage:
    python init_db.py
"""

from app.utils.seed import seed_data


if __name__ == "__main__":
    seed_data()
