# Handlers package initialization
"""
Bot Handlers Package

Contains all message and callback handlers organized by feature:
- prayers: Prayer time commands and callbacks
- admin: Administrative commands (restricted)
- quran: Quran verse and tafsir commands (Phase 2)
- hadith: Hadith commands (Phase 2)
- library: Digital library browsing (Phase 3)
- challenges: Challenge tracking (Phase 4 - placeholder)
"""

from bot.handlers import prayers, admin, quran, hadith, library, challenges

__all__ = ["prayers", "admin", "quran", "hadith", "library", "challenges"]
