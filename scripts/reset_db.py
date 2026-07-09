"""
Reset Database Script
Clears all user data while keeping content (Quran, Hadith, Tafsir, challenges).
Run this before pushing to git or when you need a fresh start.
"""

import asyncio
import aiosqlite
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "bot.db"


async def reset():
    print(f"Resetting database: {DB_PATH}")

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        # Get existing tables
        cur = await db.execute("SELECT name FROM sqlite_master WHERE type='table'")
        existing = {r["name"] for r in await cur.fetchall()}

        # Tables to clear (user-specific or runtime data)
        tables_to_clear = [
            "users",
            "user_settings",
            "user_notifications",
            "user_challenges",
            "user_challenge_progress",
            "user_favorites",
            "admin_log",
            "bot_groups",
            "books",
            "prayer_times",
            "prayer_times_cache",
            "daily_content",
            "feedback",
        ]

        total_deleted = 0
        for table in tables_to_clear:
            if table not in existing:
                print(f"  SKIP  {table}: table does not exist")
                continue

            cnt_cur = await db.execute(f'SELECT COUNT(*) as cnt FROM "{table}"')
            cnt = (await cnt_cur.fetchone())["cnt"]
            if cnt > 0:
                await db.execute(f'DELETE FROM "{table}"')
                print(f"  CLEAR {table}: {cnt} rows deleted")
                total_deleted += cnt
            else:
                print(f"  EMPTY {table}: already empty")

            await db.execute(f"DELETE FROM sqlite_sequence WHERE name='{table}'")

        await db.commit()

        print(f"\nTotal rows cleared: {total_deleted}")

        # Show remaining content
        content_tables = ["quran_ayahs", "hadith", "tafsir", "challenges", "settings"]
        print("\n=== REMAINING CONTENT ===")
        for table in content_tables:
            if table in existing:
                cur = await db.execute(f'SELECT COUNT(*) as cnt FROM "{table}"')
                cnt = (await cur.fetchone())["cnt"]
                print(f"  {table}: {cnt} rows")


if __name__ == "__main__":
    asyncio.run(reset())
