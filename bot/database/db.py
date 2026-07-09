"""
Database Connection Module

Handles SQLite database connection using aiosqlite for async operations.
Provides connection management and initialization functions.
"""

import logging
import aiosqlite
from pathlib import Path
from typing import Optional

from bot.config import Config
from bot.database.models import SCHEMA_SQL

logger = logging.getLogger(__name__)

# Global database connection
_db_connection: Optional[aiosqlite.Connection] = None


async def init_database(config: Config) -> None:
    """
    Initialize the database.
    
    Creates the database file if it doesn't exist and
    runs the schema migrations.
    
    Args:
        config: Application configuration.
    """
    global _db_connection
    
    # Get database path from config
    db_path = config.database_path
    
    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Initializing database at {db_path}")
    
    try:
        # Connect to database
        _db_connection = await aiosqlite.connect(db_path)
        
        # Enable foreign keys
        await _db_connection.execute("PRAGMA foreign_keys = ON")
        
        # Run schema creation
        await _db_connection.executescript(SCHEMA_SQL)
        await _db_connection.commit()
        
        logger.info("Database initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}", exc_info=True)
        raise


async def get_connection() -> aiosqlite.Connection:
    """
    Get the database connection.
    
    Returns:
        The active database connection.
        
    Raises:
        RuntimeError: If database not initialized.
    """
    if _db_connection is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    return _db_connection


async def close_database() -> None:
    """Close the database connection."""
    global _db_connection
    
    if _db_connection:
        await _db_connection.close()
        _db_connection = None
        logger.info("Database connection closed")


async def execute_query(query: str, params: tuple = ()) -> aiosqlite.Cursor:
    """
    Execute a database query.
    
    Args:
        query: SQL query string.
        params: Query parameters.
        
    Returns:
        Cursor with query results.
    """
    conn = await get_connection()
    cursor = await conn.execute(query, params)
    return cursor


async def execute_many(query: str, params_list: list) -> None:
    """
    Execute a query with multiple parameter sets.
    
    Args:
        query: SQL query string.
        params_list: List of parameter tuples.
    """
    conn = await get_connection()
    await conn.executemany(query, params_list)
    await conn.commit()


async def fetch_one(query: str, params: tuple = ()) -> Optional[dict]:
    """
    Fetch a single row as a dictionary.
    
    Args:
        query: SQL query string.
        params: Query parameters.
        
    Returns:
        Dictionary with column names as keys, or None.
    """
    conn = await get_connection()
    conn.row_factory = aiosqlite.Row
    
    async with conn.execute(query, params) as cursor:
        row = await cursor.fetchone()
        if row:
            return dict(row)
        return None


async def fetch_all(query: str, params: tuple = ()) -> list:
    """
    Fetch all rows as a list of dictionaries.
    
    Args:
        query: SQL query string.
        params: Query parameters.
        
    Returns:
        List of dictionaries with column names as keys.
    """
    conn = await get_connection()
    conn.row_factory = aiosqlite.Row
    
    async with conn.execute(query, params) as cursor:
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
