"""
Content Loader Service

Loads and imports Quran, Hadith, and Book data from JSON/CSV files
into the database. Used for initial setup and content updates.

Usage:
    python -m bot.services.content_loader --quran data/quran.json
    python -m bot.services.content_loader --hadith data/hadith.json
    python -m bot.services.content_loader --sample (creates test data)
"""

import argparse
import asyncio
import json
import logging
from pathlib import Path
from typing import List, Dict, Any

from bot.database import models as db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContentLoaderService:
    """Service for loading Islamic content from data files."""
    
    def __init__(self, data_path: str = "data"):
        self.data_path = Path(data_path)
        logger.info(f"ContentLoaderService initialized with path: {data_path}")
    
    async def load_quran_data(self, filepath: str) -> int:
        """
        Load Quran data from a JSON file.
        
        Expected format:
        [
            {
                "surah_number": 1,
                "ayah_number": 1,
                "surah_name_ar": "الفاتحة",
                "surah_name_en": "Al-Fatiha",
                "arabic_text": "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
                "translation_en": "In the name of Allah...",
                "juz_number": 1
            },
            ...
        ]
        
        Args:
            filepath: Path to the JSON file.
            
        Returns:
            Number of verses imported.
        """
        logger.info(f"Loading Quran data from {filepath}...")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        count = 0
        for verse in data:
            await db.add_quran_ayah(
                surah_number=verse.get("surah_number"),
                ayah_number=verse.get("ayah_number"),
                surah_name_ar=verse.get("surah_name_ar", ""),
                surah_name_en=verse.get("surah_name_en", ""),
                arabic_text=verse.get("arabic_text", ""),
                translation_en=verse.get("translation_en"),
                translation_fr=verse.get("translation_fr"),
                juz_number=verse.get("juz_number")
            )
            count += 1
            
            if count % 100 == 0:
                logger.info(f"Imported {count} verses...")
        
        logger.info(f"Successfully imported {count} Quran verses")
        return count

    async def load_tafsir_data(self, filepath: str) -> int:
        """
        Load Tafsir data from a JSON file.
        
        Args:
            filepath: Path to the JSON file.
            
        Returns:
            Number of tafsir entries imported.
        """
        logger.info(f"Loading Tafsir data from {filepath}...")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        count = 0
        for tafsir in data:
            ayah = await db.get_quran_ayah(
                tafsir.get("surah_number"),
                tafsir.get("ayah_number")
            )
            
            if ayah:
                await db.add_tafsir(
                    ayah_id=ayah.get("id"),
                    surah_number=tafsir.get("surah_number"),
                    ayah_number=tafsir.get("ayah_number"),
                    tafsir_text=tafsir.get("tafsir_text", ""),
                    source=tafsir.get("source", ""),
                    language=tafsir.get("language", "ar")
                )
                count += 1
                
                if count % 100 == 0:
                    logger.info(f"Imported {count} tafsir entries...")
        
        logger.info(f"Successfully imported {count} tafsir entries")
        return count

    async def load_hadith_data(self, filepath: str) -> int:
        """
        Load Hadith data from a JSON file.
        Only imports Sahih and Hasan grade hadith.
        
        Args:
            filepath: Path to the JSON file.
            
        Returns:
            Number of hadith imported.
        """
        logger.info(f"Loading Hadith data from {filepath}...")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        count = 0
        for hadith in data:
            grade = hadith.get("grade", "").lower()
            if grade not in ["sahih", "hasan"]:
                continue
            
            await db.add_hadith(
                collection=hadith.get("collection", ""),
                arabic_text=hadith.get("arabic_text", ""),
                grade=hadith.get("grade", ""),
                source=hadith.get("source", ""),
                translation_en=hadith.get("translation_en"),
                translation_fr=hadith.get("translation_fr"),
                narrator=hadith.get("narrator"),
                book_name=hadith.get("book_name"),
                hadith_number=hadith.get("hadith_number"),
                chapter=hadith.get("chapter")
            )
            count += 1
            
            if count % 100 == 0:
                logger.info(f"Imported {count} hadith...")
        
        logger.info(f"Successfully imported {count} hadith")
        return count

    async def load_books_data(self, filepath: str) -> int:
        """
        Load Books metadata from a JSON file.
        
        Args:
            filepath: Path to the JSON file.
            
        Returns:
            Number of books imported.
        """
        logger.info(f"Loading Books data from {filepath}...")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        count = 0
        for book in data:
            await db.add_book(
                title=book.get("title", ""),
                author=book.get("author", ""),
                category=book.get("category", "Other"),
                language=book.get("language", "Arabic"),
                telegram_file_id=book.get("telegram_file_id"),
                description=book.get("description"),
                file_size=book.get("file_size"),
                file_type=book.get("file_type", "pdf")
            )
            count += 1
        
        logger.info(f"Successfully imported {count} books")
        return count

    async def create_sample_data(self) -> None:
        """Create sample data for testing purposes."""
        logger.info("Creating sample data...")
        
        # Sample Quran verses
        sample_verses = [
            {
                "surah_number": 1, "ayah_number": 1,
                "surah_name_ar": "الفاتحة", "surah_name_en": "Al-Fatiha",
                "arabic_text": "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
                "translation_en": "In the name of Allah, the Entirely Merciful, the Especially Merciful.",
                "juz_number": 1
            },
            {
                "surah_number": 1, "ayah_number": 2,
                "surah_name_ar": "الفاتحة", "surah_name_en": "Al-Fatiha",
                "arabic_text": "الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ",
                "translation_en": "All praise is due to Allah, Lord of the worlds.",
                "juz_number": 1
            },
            {
                "surah_number": 1, "ayah_number": 3,
                "surah_name_ar": "الفاتحة", "surah_name_en": "Al-Fatiha",
                "arabic_text": "الرَّحْمَٰنِ الرَّحِيمِ",
                "translation_en": "The Entirely Merciful, the Especially Merciful.",
                "juz_number": 1
            },
            {
                "surah_number": 1, "ayah_number": 4,
                "surah_name_ar": "الفاتحة", "surah_name_en": "Al-Fatiha",
                "arabic_text": "مَالِكِ يَوْمِ الدِّينِ",
                "translation_en": "Sovereign of the Day of Recompense.",
                "juz_number": 1
            },
            {
                "surah_number": 1, "ayah_number": 5,
                "surah_name_ar": "الفاتحة", "surah_name_en": "Al-Fatiha",
                "arabic_text": "إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ",
                "translation_en": "It is You we worship and You we ask for help.",
                "juz_number": 1
            },
            {
                "surah_number": 112, "ayah_number": 1,
                "surah_name_ar": "الإخلاص", "surah_name_en": "Al-Ikhlas",
                "arabic_text": "قُلْ هُوَ اللَّهُ أَحَدٌ",
                "translation_en": "Say: He is Allah, the One.",
                "juz_number": 30
            },
            {
                "surah_number": 2, "ayah_number": 255,
                "surah_name_ar": "البقرة", "surah_name_en": "Al-Baqarah",
                "arabic_text": "اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ ۚ لَا تَأْخُذُهُ سِنَةٌ وَلَا نَوْمٌ ۚ لَهُ مَا فِي السَّمَاوَاتِ وَمَا فِي الْأَرْضِ ۗ مَنْ ذَا الَّذِي يَشْفَعُ عِنْدَهُ إِلَّا بِإِذْنِهِ ۚ يَعْلَمُ مَا بَيْنَ أَيْدِيهِمْ وَمَا خَلْفَهُمْ ۖ وَلَا يُحِيطُونَ بِشَيْءٍ مِنْ عِلْمِهِ إِلَّا بِمَا شَاءَ ۚ وَسِعَ كُرْسِيُّهُ السَّمَاوَاتِ وَالْأَرْضَ ۖ وَلَا يَئُودُهُ حِفْظُهُمَا ۚ وَهُوَ الْعَلِيُّ الْعَظِيمُ",
                "translation_en": "Allah - there is no deity except Him, the Ever-Living, the Sustainer of existence. Neither drowsiness overtakes Him nor sleep. His is whatever is in the heavens and whatever is on the earth. Who is it that can intercede with Him except by His permission? He knows what is before them and what will be after them, and they encompass not a thing of His knowledge except for what He wills. His Throne extends over the heavens and the earth, and their preservation tires Him not. And He is the Most High, the Most Great.",
                "juz_number": 3
            },
        ]
        
        for verse in sample_verses:
            await db.add_quran_ayah(**verse)
        
        logger.info(f"Added {len(sample_verses)} sample verses")
        
        # Sample Hadith
        sample_hadith = [
            {
                "collection": "Bukhari",
                "arabic_text": "إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ، وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى",
                "translation_en": "Actions are judged by intentions, and everyone will be rewarded according to their intention.",
                "narrator": "Umar ibn Al-Khattab",
                "grade": "Sahih",
                "source": "Sahih al-Bukhari",
                "hadith_number": "1"
            },
            {
                "collection": "Muslim",
                "arabic_text": "لاَ يُؤْمِنُ أَحَدُكُمْ حَتَّى يُحِبَّ لِأَخِيهِ مَا يُحِبُّ لِنَفْسِهِ",
                "translation_en": "None of you truly believes until he loves for his brother what he loves for himself.",
                "narrator": "Anas ibn Malik",
                "grade": "Sahih",
                "source": "Sahih Muslim",
                "hadith_number": "45"
            },
            {
                "collection": "Bukhari",
                "arabic_text": "مَنْ كَانَ يُؤْمِنُ بِاللَّهِ وَالْيَوْمِ الآخِرِ فَلْيَقُلْ خَيْرًا أَوْ لِيَصْمُتْ",
                "translation_en": "Whoever believes in Allah and the Last Day should speak good or remain silent.",
                "narrator": "Abu Hurairah",
                "grade": "Sahih",
                "source": "Sahih al-Bukhari",
                "hadith_number": "6018"
            },
            {
                "collection": "Tirmidhi",
                "arabic_text": "الطُّهُورُ شَطْرُ الإِيمَانِ",
                "translation_en": "Cleanliness is half of faith.",
                "narrator": "Abu Malik al-Ash'ari",
                "grade": "Sahih",
                "source": "Sahih Muslim",
                "hadith_number": "223"
            },
            {
                "collection": "Bukhari",
                "arabic_text": "خَيْرُكُمْ مَنْ تَعَلَّمَ الْقُرْآنَ وَعَلَّمَهُ",
                "translation_en": "The best among you are those who learn the Quran and teach it.",
                "narrator": "Uthman ibn Affan",
                "grade": "Sahih",
                "source": "Sahih al-Bukhari",
                "hadith_number": "5027"
            },
        ]
        
        for hadith in sample_hadith:
            await db.add_hadith(**hadith)
        
        logger.info(f"Added {len(sample_hadith)} sample hadith")
        
        # Sample Books
        sample_books = [
            {
                "title": "رياض الصالحين",
                "author": "الإمام النووي",
                "category": "Hadith",
                "language": "Arabic",
                "description": "مجموعة من الأحاديث النبوية الصحيحة مرتبة على أبواب الفقه والأخلاق"
            },
            {
                "title": "فقه السنة",
                "author": "السيد سابق",
                "category": "Fiqh",
                "language": "Arabic",
                "description": "موسوعة في الفقه الإسلامي تجمع بين المذاهب"
            },
            {
                "title": "العقيدة الطحاوية",
                "author": "الإمام الطحاوي",
                "category": "Aqidah",
                "language": "Arabic",
                "description": "متن في العقيدة الإسلامية على منهج أهل السنة والجماعة"
            },
            {
                "title": "تزكية النفوس",
                "author": "ابن الجوزي",
                "category": "Tazkiyah",
                "language": "Arabic",
                "description": "كتاب في تهذيب النفس وتزكيتها"
            },
            {
                "title": "الرحيق المختوم",
                "author": "صفي الرحمن المباركفوري",
                "category": "Sirah",
                "language": "Arabic",
                "description": "سيرة النبي صلى الله عليه وسلم الفائزة بجائزة رابطة العالم الإسلامي"
            },
        ]
        
        for book in sample_books:
            await db.add_book(**book)
        
        logger.info(f"Added {len(sample_books)} sample books")
        
        logger.info("Sample data creation completed")
