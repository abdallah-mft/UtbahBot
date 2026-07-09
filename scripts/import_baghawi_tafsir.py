"""
Import Tafsir Al-Baghawi from JSON file into database.

JSON format:
{
  "2:3": {
    "text": "tafsir text.",
    "ayah_keys": ["2:3", "2:4"]
  },
  "2:4": "2:3"  // Points to main tafsir at "2:3"
}
"""

import asyncio
import json
import aiosqlite
from pathlib import Path
import sys

# Add parent directory to path to import bot modules
sys.path.insert(0, str(Path(__file__).parent.parent))

DATABASE_PATH = Path(__file__).parent.parent / "data" / "bot.db"
TAFSIR_JSON_PATH = Path(__file__).parent.parent / "ar-tafsir-al-baghawi.json"

# Tafsir ID for Al-Baghawi
BAGHAWI_TAFSIR_ID = 4
BAGHAWI_SOURCE_AR = "تفسير البغوي"
BAGHAWI_SOURCE_EN = "Al-Baghawi"


async def get_ayah_id(db, surah: int, ayah: int):
    """Get ayah_id from quran_ayahs table."""
    cursor = await db.execute(
        "SELECT id FROM quran_ayahs WHERE surah_number = ? AND ayah_number = ?",
        (surah, ayah)
    )
    result = await cursor.fetchone()
    return result[0] if result else 0


async def tafsir_exists(db, surah: int, ayah: int, tafsir_id: int):
    """Check if tafsir already exists in database."""
    cursor = await db.execute(
        "SELECT COUNT(*) FROM tafsir WHERE surah_number = ? AND ayah_number = ? AND tafsir_id = ?",
        (surah, ayah, tafsir_id)
    )
    result = await cursor.fetchone()
    return result[0] > 0


async def import_baghawi():
    """Import Al-Baghawi tafsir from JSON file."""
    
    if not TAFSIR_JSON_PATH.exists():
        print(f"❌ Error: JSON file not found at {TAFSIR_JSON_PATH}")
        return
    
    print(f"📖 Loading Al-Baghawi tafsir from: {TAFSIR_JSON_PATH}")
    
    # Load JSON file
    with open(TAFSIR_JSON_PATH, 'r', encoding='utf-8') as f:
        tafsir_data = json.load(f)
    
    print(f"✓ Loaded {len(tafsir_data)} entries from JSON")
    
    # Connect to database
    async with aiosqlite.connect(DATABASE_PATH) as db:
        inserted = 0
        skipped = 0
        errors = 0
        
        # Process each entry
        for ayah_key, value in tafsir_data.items():
            try:
                # Parse ayah_key (e.g., "2:3" -> surah=2, ayah=3)
                surah, ayah = map(int, ayah_key.split(':'))
                
                # Skip if value is a string (reference to another ayah)
                if isinstance(value, str):
                    # This ayah's tafsir is part of a group, skip it
                    skipped += 1
                    continue
                
                # Value is an object with "text" and "ayah_keys"
                if not isinstance(value, dict) or 'text' not in value:
                    print(f"⚠ Warning: Invalid format for {ayah_key}")
                    errors += 1
                    continue
                
                tafsir_text = value['text']
                
                # Check if already exists
                if await tafsir_exists(db, surah, ayah, BAGHAWI_TAFSIR_ID):
                    skipped += 1
                    continue
                
                # Get ayah_id
                ayah_id = await get_ayah_id(db, surah, ayah)
                
                if ayah_id == 0:
                    print(f"⚠ Warning: Ayah not found in database: {ayah_key}")
                    errors += 1
                    continue
                
                # Insert tafsir
                await db.execute(
                    """
                    INSERT INTO tafsir (ayah_id, surah_number, ayah_number, tafsir_text, source, tafsir_id, language)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (ayah_id, surah, ayah, tafsir_text, BAGHAWI_SOURCE_AR, BAGHAWI_TAFSIR_ID, 'ar')
                )
                
                inserted += 1
                
                # Commit every 100 records for performance
                if inserted % 100 == 0:
                    await db.commit()
                    print(f"  Progress: {inserted} tafsirs inserted...")
                
            except Exception as e:
                print(f"❌ Error processing {ayah_key}: {e}")
                errors += 1
        
        # Final commit
        await db.commit()
        
        print("\n" + "="*60)
        print("✓ Import completed!")
        print(f"  ✓ Inserted: {inserted}")
        print(f"  ⊘ Skipped: {skipped}")
        print(f"  ✗ Errors: {errors}")
        print("="*60)


if __name__ == "__main__":
    asyncio.run(import_baghawi())
