"""
Hadith Data Fetcher

Fetches Hadith collections from hadithapi.com API
and populates the database.

Usage:
    python scripts/fetch_hadith.py

Requires HADITH_API_KEY in .env file
"""

import asyncio
import aiohttp
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import aiosqlite
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Configuration
API_BASE = "https://hadithapi.com/api"
API_KEY = os.getenv("HADITH_API_KEY")

# Database path
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "bot.db")

# Books to fetch (most important collections)
BOOKS_TO_FETCH = [
    "sahih-bukhari",
    "sahih-muslim", 
    "al-tirmidhi",
    "abu-dawood",
    "ibn-e-majah",
    "sunan-nasai"
]

# How many hadith to fetch per book (API may paginate)
HADITH_PER_PAGE = 50
MAX_PAGES_PER_BOOK = 20  # Max 1000 hadith per book


async def init_db_standalone(db_path: str):
    """Initialize database connection for standalone script."""
    from bot.database.db import SCHEMA_SQL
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
    print(f"  Fetching: {url[:80]}...")
    async with session.get(url) as response:
        if response.status == 401:
            raise Exception("Invalid API key")
        if response.status == 403:
            raise Exception("API key required - check your HADITH_API_KEY")
        if response.status != 200:
            text = await response.text()
            raise Exception(f"API error {response.status}: {text[:100]}")
        return await response.json()


async def fetch_books(session: aiohttp.ClientSession) -> list:
    """Fetch list of available hadith books."""
    print("\n📚 Fetching available books...")
    url = f"{API_BASE}/books?apiKey={API_KEY}"
    data = await fetch_json(session, url)
    return data.get("books", [])


async def fetch_hadiths_for_book(session: aiohttp.ClientSession, book_slug: str) -> list:
    """Fetch hadiths from a specific book."""
    print(f"\n📖 Fetching hadiths from {book_slug}...")
    
    all_hadiths = []
    
    for page in range(1, MAX_PAGES_PER_BOOK + 1):
        url = f"{API_BASE}/hadiths?apiKey={API_KEY}&book={book_slug}&paginate={HADITH_PER_PAGE}&page={page}"
        
        try:
            data = await fetch_json(session, url)
            hadiths = data.get("hadiths", {}).get("data", [])
            
            if not hadiths:
                break
                
            all_hadiths.extend(hadiths)
            print(f"    Page {page}: {len(hadiths)} hadiths (total: {len(all_hadiths)})")
            
            # Check if there are more pages
            if len(hadiths) < HADITH_PER_PAGE:
                break
                
            # Small delay to be nice to the API
            await asyncio.sleep(0.5)
            
        except Exception as e:
            print(f"    Error on page {page}: {e}")
            break
    
    return all_hadiths


async def clear_existing_hadith():
    """Clear existing Hadith data from database."""
    import bot.database.db as db_module
    print("\n🗑️  Clearing existing Hadith data...")
    conn = db_module._db_connection
    await conn.execute("DELETE FROM hadith")
    await conn.commit()
    print("  Done.")


async def add_hadith(
    collection: str,
    arabic_text: str,
    grade: str = None,
    source: str = None,
    translation_en: str = None,
    narrator: str = None,
    hadith_number: str = None,
    chapter: str = None
) -> int:
    """Add a hadith to the database."""
    import bot.database.db as db_module
    
    conn = db_module._db_connection
    cursor = await conn.execute(
        """
        INSERT INTO hadith (collection, arabic_text, translation_en, 
                           narrator, grade, source, hadith_number, chapter)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (collection, arabic_text, translation_en, narrator, grade, source, hadith_number, chapter)
    )
    await conn.commit()
    return cursor.lastrowid


def get_collection_name(book_slug: str) -> str:
    """Convert book slug to collection name."""
    names = {
        "sahih-bukhari": "Sahih al-Bukhari",
        "sahih-muslim": "Sahih Muslim",
        "al-tirmidhi": "Jami at-Tirmidhi",
        "abu-dawood": "Sunan Abu Dawood",
        "ibn-e-majah": "Sunan Ibn Majah",
        "sunan-nasai": "Sunan an-Nasa'i",
        "mishkat": "Mishkat al-Masabih",
        "musnad-ahmad": "Musnad Ahmad"
    }
    return names.get(book_slug, book_slug.replace("-", " ").title())


def get_grade(status: str) -> str:
    """Normalize hadith grade/status."""
    if not status:
        return None
    status = status.lower()
    if "sahih" in status:
        return "Sahih"
    elif "hasan" in status:
        return "Hasan"
    elif "daif" in status or "daeef" in status or "da'eef" in status:
        return "Da'if"
    return status.title()


async def populate_database(all_hadiths: dict) -> int:
    """Populate database with hadith data."""
    print("\n💾 Populating database...")
    
    total_inserted = 0
    
    for book_slug, hadiths in all_hadiths.items():
        collection = get_collection_name(book_slug)
        print(f"  Processing {collection}: {len(hadiths)} hadiths...")
        
        for hadith in hadiths:
            arabic_text = hadith.get("hadithArabic", "")
            english_text = hadith.get("hadithEnglish", "")
            
            # Skip if no Arabic text
            if not arabic_text:
                continue
            
            # Extract data
            hadith_number = hadith.get("hadithNumber", "")
            status = hadith.get("status", "")
            chapter_info = hadith.get("chapter", {})
            chapter_name = chapter_info.get("chapterEnglish", "") if isinstance(chapter_info, dict) else ""
            
            try:
                await add_hadith(
                    collection=collection,
                    arabic_text=arabic_text,
                    translation_en=english_text,
                    grade=get_grade(status),
                    source=collection,
                    hadith_number=str(hadith_number) if hadith_number else None,
                    chapter=chapter_name
                )
                total_inserted += 1
            except Exception as e:
                print(f"    Error inserting hadith: {e}")
        
        print(f"    Inserted {total_inserted} hadiths so far")
    
    return total_inserted


async def main():
    """Main function to fetch and populate Hadith data."""
    print("=" * 60)
    print("Hadith Data Fetcher")
    print("Source: hadithapi.com")
    print("=" * 60)
    
    # Check API key
    if not API_KEY:
        print("\n❌ ERROR: HADITH_API_KEY not found in .env file")
        print("Please add your API key to .env:")
        print("HADITH_API_KEY=your_key_here")
        return
    
    print(f"\n🔑 API Key: {API_KEY[:20]}...")
    
    # Initialize database
    print(f"\n📁 Database: {DB_PATH}")
    await init_db_standalone(DB_PATH)
    
    # Ask user before clearing
    print("\n⚠️  This will replace all existing Hadith data in the database.")
    print(f"📚 Will fetch from: {', '.join(BOOKS_TO_FETCH)}")
    response = input("Continue? (y/n): ").strip().lower()
    if response != 'y':
        print("Cancelled.")
        return
    
    await clear_existing_hadith()
    
    # Fetch data from API
    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=300)
    ) as session:
        try:
            # First, verify API key by fetching books
            books = await fetch_books(session)
            print(f"  Found {len(books)} books available")
            
            # Fetch hadiths from selected books
            all_hadiths = {}
            
            for book_slug in BOOKS_TO_FETCH:
                try:
                    hadiths = await fetch_hadiths_for_book(session, book_slug)
                    if hadiths:
                        all_hadiths[book_slug] = hadiths
                        print(f"  ✓ {book_slug}: {len(hadiths)} hadiths")
                except Exception as e:
                    print(f"  ✗ {book_slug}: {e}")
            
            if not all_hadiths:
                print("\n❌ No hadiths fetched. Check your API key.")
                return
            
            # Populate database
            total = await populate_database(all_hadiths)
            
            print("\n" + "=" * 60)
            print(f"✅ SUCCESS! Inserted {total} Hadith")
            print("=" * 60)
            
            # Summary
            print("\n📊 Summary by collection:")
            for book_slug, hadiths in all_hadiths.items():
                print(f"   {get_collection_name(book_slug)}: {len(hadiths)}")
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
