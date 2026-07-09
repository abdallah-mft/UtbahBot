"""
Quran Data Fetcher

Fetches the complete Quran (6236 verses) from alquran.cloud API
and populates the database.

Usage:
    python scripts/fetch_quran.py
"""

import asyncio
import aiohttp
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import aiosqlite
from bot.database import models as db
from bot.database.db import _db_connection, SCHEMA_SQL

# API Configuration
API_BASE = "https://api.alquran.cloud/v1"

# Editions to fetch
ARABIC_EDITION = "quran-uthmani"  # Original Arabic text
ENGLISH_EDITION = "en.asad"       # Muhammad Asad translation

# Database path
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "bot.db")


async def init_db_standalone(db_path: str):
    """Initialize database connection for standalone script."""
    import bot.database.db as db_module
    
    # Connect to database
    db_module._db_connection = await aiosqlite.connect(db_path)
    db_module._db_connection.row_factory = aiosqlite.Row
    
    # Enable foreign keys
    await db_module._db_connection.execute("PRAGMA foreign_keys = ON")
    
    # Ensure schema exists
    await db_module._db_connection.executescript(SCHEMA_SQL)
    await db_module._db_connection.commit()


async def fetch_json(session: aiohttp.ClientSession, url: str) -> dict:
    """Fetch JSON from URL with error handling."""
    print(f"  Fetching: {url}")
    async with session.get(url) as response:
        if response.status != 200:
            raise Exception(f"API error {response.status}: {url}")
        data = await response.json()
        if data.get("code") != 200:
            raise Exception(f"API returned error: {data}")
        return data["data"]


async def fetch_quran_arabic(session: aiohttp.ClientSession) -> dict:
    """Fetch complete Quran in Arabic."""
    print("\n📖 Fetching Arabic Quran (quran-uthmani)...")
    return await fetch_json(session, f"{API_BASE}/quran/{ARABIC_EDITION}")


async def fetch_quran_english(session: aiohttp.ClientSession) -> dict:
    """Fetch complete Quran English translation."""
    print("\n📖 Fetching English translation (en.asad)...")
    return await fetch_json(session, f"{API_BASE}/quran/{ENGLISH_EDITION}")


async def fetch_surah_list(session: aiohttp.ClientSession) -> list:
    """Fetch list of all surahs with metadata."""
    print("\n📋 Fetching Surah list...")
    return await fetch_json(session, f"{API_BASE}/surah")


def get_juz_number(surah: int, ayah: int) -> int:
    """
    Calculate Juz number based on surah and ayah.
    This is a simplified mapping - the API provides this too.
    """
    # Juz boundaries (surah:ayah where each juz starts)
    juz_starts = [
        (1, 1), (2, 142), (2, 253), (3, 93), (4, 24),
        (4, 148), (5, 82), (6, 111), (7, 88), (8, 41),
        (9, 93), (11, 6), (12, 53), (15, 1), (17, 1),
        (18, 75), (21, 1), (23, 1), (25, 21), (27, 56),
        (29, 46), (33, 31), (36, 28), (39, 32), (41, 47),
        (46, 1), (51, 31), (58, 1), (67, 1), (78, 1)
    ]
    
    for i in range(len(juz_starts) - 1, -1, -1):
        juz_surah, juz_ayah = juz_starts[i]
        if surah > juz_surah or (surah == juz_surah and ayah >= juz_ayah):
            return i + 1
    return 1


async def populate_database(arabic_data: dict, english_data: dict, surah_list: list):
    """Populate database with Quran data."""
    print("\n💾 Populating database...")
    
    # Create surah name lookup
    surah_names = {}
    for surah in surah_list:
        surah_names[surah["number"]] = {
            "ar": surah["name"],  # Arabic name with decorations
            "en": surah["englishName"],
            "en_translation": surah["englishNameTranslation"],
            "revelation_type": surah["revelationType"],
            "ayah_count": surah["numberOfAyahs"]
        }
    
    # Create English translation lookup
    english_lookup = {}
    for surah in english_data["surahs"]:
        for ayah in surah["ayahs"]:
            key = (surah["number"], ayah["numberInSurah"])
            english_lookup[key] = ayah["text"]
    
    # Process Arabic surahs and insert verses
    total_inserted = 0
    
    for surah in arabic_data["surahs"]:
        surah_num = surah["number"]
        surah_info = surah_names[surah_num]
        
        print(f"  Processing Surah {surah_num}: {surah_info['en']} ({surah_info['ar']})...")
        
        for ayah in surah["ayahs"]:
            ayah_num = ayah["numberInSurah"]
            arabic_text = ayah["text"]
            english_text = english_lookup.get((surah_num, ayah_num), "")
            juz_num = ayah.get("juz", get_juz_number(surah_num, ayah_num))
            
            # Insert into database
            await db.add_quran_ayah(
                surah_number=surah_num,
                ayah_number=ayah_num,
                surah_name_ar=surah_info["ar"],
                surah_name_en=surah_info["en"],
                arabic_text=arabic_text,
                translation_en=english_text,
                juz_number=juz_num
            )
            total_inserted += 1
        
        # Progress indicator
        if surah_num % 10 == 0:
            print(f"    Progress: {surah_num}/114 surahs ({total_inserted} verses)")
    
    return total_inserted


async def clear_existing_quran():
    """Clear existing Quran data from database."""
    import bot.database.db as db_module
    print("\n🗑️  Clearing existing Quran data...")
    conn = db_module._db_connection
    await conn.execute("DELETE FROM quran_ayahs")
    await conn.commit()
    print("  Done.")


async def main():
    """Main function to fetch and populate Quran data."""
    print("=" * 60)
    print("Quran Data Fetcher")
    print("Source: alquran.cloud API")
    print("=" * 60)
    
    # Initialize database
    print(f"\n📁 Database: {DB_PATH}")
    await init_db_standalone(DB_PATH)
    
    # Ask user before clearing
    print("\n⚠️  This will replace all existing Quran data in the database.")
    response = input("Continue? (y/n): ").strip().lower()
    if response != 'y':
        print("Cancelled.")
        return
    
    await clear_existing_quran()
    
    # Fetch data from API
    async with aiohttp.ClientSession(
        headers={"Accept-Encoding": "gzip"},
        timeout=aiohttp.ClientTimeout(total=120)
    ) as session:
        try:
            # Fetch all data
            surah_list = await fetch_surah_list(session)
            arabic_data = await fetch_quran_arabic(session)
            english_data = await fetch_quran_english(session)
            
            # Populate database
            total = await populate_database(arabic_data, english_data, surah_list)
            
            print("\n" + "=" * 60)
            print(f"✅ SUCCESS! Inserted {total} Quran verses")
            print("=" * 60)
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(main())
