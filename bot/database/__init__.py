# Database package initialization
"""
Bot Database Package

Contains database connection, models, and migrations:
- db: Database connection and initialization
- models: SQLAlchemy-style model definitions
"""

from bot.database import db, models

__all__ = ["db", "models"]
