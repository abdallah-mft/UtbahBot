"""
Enhanced Scheduler Service Module

Manages scheduled tasks with support for:
- Multi-group notifications
- Individual user notifications
- AlAdhan API integration
- Jumuah reminders
- Multiple adhkar per notification

Uses APScheduler for job management.
"""

import logging
import random
from datetime import datetime, date, time, timedelta
from typing import Dict, List, Optional, Any, Set

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.asyncio import AsyncIOExecutor

from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest

from bot.config import Config
from bot.services.aladhan_api import get_aladhan_service, AlAdhanService, PrayerTimesData
from bot.utils.formatting import (
    format_prayer_reminder,
    format_quran_verse,
    format_hadith
)
from bot.utils.timezone import get_current_time, get_timezone
from bot.database import models as db

logger = logging.getLogger(__name__)


# Morning Adhkar collection - 12 authentic adhkar from Sunnah
MORNING_ADHKAR = [
    {
        "ar": "أَصْبَحْنَا وَأَصْبَحَ الْمُلْكُ لِلَّهِ، وَالْحَمْدُ لِلَّهِ، لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ، لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ",
        "en": "We have entered the morning and at this very time the whole kingdom belongs to Allah. All praise is due to Allah. None has the right to be worshipped except Allah alone, without any partner. To Him belongs the dominion, and to Him is all praise, and He is Able to do all things.",
        "count": "1 مرة",
        "source": "مسلم"
    },
    {
        "ar": "اللَّهُمَّ بِكَ أَصْبَحْنَا، وَبِكَ أَمْسَيْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ النُّشُورُ",
        "en": "O Allah, by Your grace we have reached the morning, and by Your grace we reach the evening, and by You we live and by You we die, and unto You is the resurrection.",
        "count": "1 مرة",
        "source": "الترمذي"
    },
    {
        "ar": "اللَّهُمَّ أَنْتَ رَبِّي لَا إِلَهَ إِلَّا أَنْتَ، خَلَقْتَنِي وَأَنَا عَبْدُكَ، وَأَنَا عَلَى عَهْدِكَ وَوَعْدِكَ مَا اسْتَطَعْتُ، أَعُوذُ بِكَ مِنْ شَرِّ مَا صَنَعْتُ، أَبُوءُ لَكَ بِنِعْمَتِكَ عَلَيَّ، وَأَبُوءُ بِذَنْبِي، فَاغْفِرْ لِي فَإِنَّهُ لَا يَغْفِرُ الذُّنُوبَ إِلَّا أَنْتَ",
        "en": "O Allah, You are my Lord, there is none worthy of worship but You. You created me and I am Your slave. I keep Your covenant and my pledge to You as much as I can. I seek refuge in You from the evil I have done. I acknowledge Your blessings upon me, and I admit my sins. So forgive me, for none forgives sins but You.",
        "count": "1 مرة (سيد الاستغفار)",
        "source": "البخاري"
    },
    {
        "ar": "اللَّهُمَّ إِنِّي أَصْبَحْتُ أُشْهِدُكَ وَأُشْهِدُ حَمَلَةَ عَرْشِكَ وَمَلَائِكَتَكَ وَجَمِيعَ خَلْقِكَ أَنَّكَ أَنْتَ اللَّهُ لَا إِلَهَ إِلَّا أَنْتَ وَحْدَكَ لَا شَرِيكَ لَكَ وَأَنَّ مُحَمَّدًا عَبْدُكَ وَرَسُولُكَ",
        "en": "O Allah, I have entered the morning, and I call upon You and the bearers of Your Throne, and Your angels and all Your creation to bear witness that You are Allah, there is no god but You alone, without any partner, and that Muhammad is Your slave and Your Messenger.",
        "count": "4 مرات",
        "source": "أبو داود"
    },
    {
        "ar": "اللَّهُمَّ مَا أَصْبَحَ بِي مِنْ نِعْمَةٍ أَوْ بِأَحَدٍ مِنْ خَلْقِكَ فَمِنْكَ وَحْدَكَ لَا شَرِيكَ لَكَ، فَلَكَ الْحَمْدُ وَلَكَ الشُّكْرُ",
        "en": "O Allah, whatever blessing I or any of Your creation have entered upon this morning, it is from You alone without any partner. To You belongs all praise and gratitude.",
        "count": "1 مرة",
        "source": "أبو داود"
    },
    {
        "ar": "اللَّهُمَّ عَافِنِي فِي بَدَنِي، اللَّهُمَّ عَافِنِي فِي سَمْعِي، اللَّهُمَّ عَافِنِي فِي بَصَرِي، لَا إِلَهَ إِلَّا أَنْتَ",
        "en": "O Allah, grant me health in my body. O Allah, grant me health in my hearing. O Allah, grant me health in my sight. There is no god but You.",
        "count": "3 مرات",
        "source": "أبو داود"
    },
    {
        "ar": "اللَّهُمَّ إِنِّي أَعُوذُ بِكَ مِنَ الْكُفْرِ وَالْفَقْرِ، وَأَعُوذُ بِكَ مِنْ عَذَابِ الْقَبْرِ، لَا إِلَهَ إِلَّا أَنْتَ",
        "en": "O Allah, I seek refuge in You from disbelief and poverty, and I seek refuge in You from the punishment of the grave. There is no god but You.",
        "count": "3 مرات",
        "source": "أبو داود"
    },
    {
        "ar": "حَسْبِيَ اللَّهُ لَا إِلَهَ إِلَّا هُوَ عَلَيْهِ تَوَكَّلْتُ وَهُوَ رَبُّ الْعَرْشِ الْعَظِيمِ",
        "en": "Allah is sufficient for me. There is no god but Him. I put my trust in Him, and He is the Lord of the Mighty Throne.",
        "count": "7 مرات",
        "source": "أبو داود"
    },
    {
        "ar": "بِسْمِ اللَّهِ الَّذِي لَا يَضُرُّ مَعَ اسْمِهِ شَيْءٌ فِي الْأَرْضِ وَلَا فِي السَّمَاءِ وَهُوَ السَّمِيعُ الْعَلِيمُ",
        "en": "In the Name of Allah, with Whose Name nothing on earth or in heaven can cause harm, and He is the All-Hearing, All-Knowing.",
        "count": "3 مرات",
        "source": "أبو داود والترمذي"
    },
    {
        "ar": "رَضِيتُ بِاللَّهِ رَبًّا، وَبِالْإِسْلَامِ دِينًا، وَبِمُحَمَّدٍ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ نَبِيًّا",
        "en": "I am pleased with Allah as my Lord, with Islam as my religion, and with Muhammad ﷺ as my Prophet.",
        "count": "3 مرات",
        "source": "أبو داود والترمذي"
    },
    {
        "ar": "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ",
        "en": "Glory is to Allah and praise is to Him.",
        "count": "100 مرة",
        "source": "البخاري ومسلم"
    },
    {
        "ar": "لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ، لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ، وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ",
        "en": "None has the right to be worshipped except Allah alone, without any partner. To Him belongs the dominion and to Him is all praise, and He is Able to do all things.",
        "count": "10 مرات أو 100 مرة",
        "source": "البخاري ومسلم"
    }
]

# Evening Adhkar collection
EVENING_ADHKAR = [
    {
        "ar": "أَمْسَيْنَا وَأَمْسَى الْمُلْكُ لِلَّهِ، وَالْحَمْدُ لِلَّهِ، لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ، لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ",
        "en": "We have entered the evening and at this very time the whole kingdom belongs to Allah. All praise is due to Allah. None has the right to be worshipped except Allah alone, without any partner. To Him belongs the dominion and to Him is all praise, and He is Able to do all things.",
        "count": "1 مرة",
        "source": "مسلم"
    },
    {
        "ar": "اللَّهُمَّ بِكَ أَمْسَيْنَا، وَبِكَ أَصْبَحْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ الْمَصِيرُ",
        "en": "O Allah, by Your grace we have reached the evening, and by Your grace we reach the morning, and by You we live and by You we die, and unto You is the return.",
        "count": "1 مرة",
        "source": "الترمذي"
    },
    {
        "ar": "اللَّهُمَّ أَنْتَ رَبِّي لَا إِلَهَ إِلَّا أَنْتَ، خَلَقْتَنِي وَأَنَا عَبْدُكَ، وَأَنَا عَلَى عَهْدِكَ وَوَعْدِكَ مَا اسْتَطَعْتُ، أَعُوذُ بِكَ مِنْ شَرِّ مَا صَنَعْتُ، أَبُوءُ لَكَ بِنِعْمَتِكَ عَلَيَّ، وَأَبُوءُ بِذَنْبِي، فَاغْفِرْ لِي فَإِنَّهُ لَا يَغْفِرُ الذُّنُوبَ إِلَّا أَنْتَ",
        "en": "O Allah, You are my Lord, there is none worthy of worship but You. You created me and I am Your slave. I keep Your covenant and my pledge to You as much as I can. I seek refuge in You from the evil I have done. I acknowledge Your blessings upon me, and I admit my sins. So forgive me, for none forgives sins but You.",
        "count": "1 مرة (سيد الاستغفار)",
        "source": "البخاري"
    },
    {
        "ar": "اللَّهُمَّ إِنِّي أَمْسَيْتُ أُشْهِدُكَ وَأُشْهِدُ حَمَلَةَ عَرْشِكَ وَمَلَائِكَتَكَ وَجَمِيعَ خَلْقِكَ أَنَّكَ أَنْتَ اللَّهُ لَا إِلَهَ إِلَّا أَنْتَ وَحْدَكَ لَا شَرِيكَ لَكَ وَأَنَّ مُحَمَّدًا عَبْدُكَ وَرَسُولُكَ",
        "en": "O Allah, I have entered the evening, and I call upon You and the bearers of Your Throne, and Your angels and all Your creation to bear witness that You are Allah, there is no god but You alone, without any partner, and that Muhammad is Your slave and Your Messenger.",
        "count": "4 مرات",
        "source": "أبو داود"
    },
    {
        "ar": "اللَّهُمَّ مَا أَمْسَى بِي مِنْ نِعْمَةٍ أَوْ بِأَحَدٍ مِنْ خَلْقِكَ فَمِنْكَ وَحْدَكَ لَا شَرِيكَ لَكَ، فَلَكَ الْحَمْدُ وَلَكَ الشُّكْرُ",
        "en": "O Allah, whatever blessing I or any of Your creation have entered upon this evening, it is from You alone without any partner. To You belongs all praise and gratitude.",
        "count": "1 مرة",
        "source": "أبو داود"
    },
    {
        "ar": "اللَّهُمَّ عَافِنِي فِي بَدَنِي، اللَّهُمَّ عَافِنِي فِي سَمْعِي، اللَّهُمَّ عَافِنِي فِي بَصَرِي، لَا إِلَهَ إِلَّا أَنْتَ",
        "en": "O Allah, grant me health in my body. O Allah, grant me health in my hearing. O Allah, grant me health in my sight. There is no god but You.",
        "count": "3 مرات",
        "source": "أبو داود"
    },
    {
        "ar": "اللَّهُمَّ إِنِّي أَعُوذُ بِكَ مِنَ الْكُفْرِ وَالْفَقْرِ، وَأَعُوذُ بِكَ مِنْ عَذَابِ الْقَبْرِ، لَا إِلَهَ إِلَّا أَنْتَ",
        "en": "O Allah, I seek refuge in You from disbelief and poverty, and I seek refuge in You from the punishment of the grave. There is no god but You.",
        "count": "3 مرات",
        "source": "أبو داود"
    },
    {
        "ar": "حَسْبِيَ اللَّهُ لَا إِلَهَ إِلَّا هُوَ عَلَيْهِ تَوَكَّلْتُ وَهُوَ رَبُّ الْعَرْشِ الْعَظِيمِ",
        "en": "Allah is sufficient for me. There is no god but Him. I put my trust in Him, and He is the Lord of the Mighty Throne.",
        "count": "7 مرات",
        "source": "أبو داود"
    },
    {
        "ar": "بِسْمِ اللَّهِ الَّذِي لَا يَضُرُّ مَعَ اسْمِهِ شَيْءٌ فِي الْأَرْضِ وَلَا فِي السَّمَاءِ وَهُوَ السَّمِيعُ الْعَلِيمُ",
        "en": "In the Name of Allah, with Whose Name nothing on earth or in heaven can cause harm, and He is the All-Hearing, All-Knowing.",
        "count": "3 مرات",
        "source": "أبو داود والترمذي"
    },
    {
        "ar": "رَضِيتُ بِاللَّهِ رَبًّا، وَبِالْإِسْلَامِ دِينًا، وَبِمُحَمَّدٍ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ نَبِيًّا",
        "en": "I am pleased with Allah as my Lord, with Islam as my religion, and with Muhammad ﷺ as my Prophet.",
        "count": "3 مرات",
        "source": "أبو داود والترمذي"
    },
    {
        "ar": "أَعُوذُ بِكَلِمَاتِ اللَّهِ التَّامَّاتِ مِنْ شَرِّ مَا خَلَقَ",
        "en": "I seek refuge in the perfect words of Allah from the evil of what He has created.",
        "count": "3 مرات",
        "source": "مسلم"
    },
    {
        "ar": "اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ وَالْعَافِيَةَ فِي الدُّنْيَا وَالْآخِرَةِ، اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ وَالْعَافِيَةَ فِي دِينِي وَدُنْيَايَ وَأَهْلِي وَمَالِي",
        "en": "O Allah, I ask You for pardon and well-being in this life and the Hereafter. O Allah, I ask You for pardon and well-being in my religious and worldly affairs, and my family and my wealth.",
        "count": "1 مرة",
        "source": "أبو داود وابن ماجه"
    }
]


class EnhancedSchedulerService:
    """
    Enhanced scheduler service with multi-group and individual notification support.
    """
    
    def __init__(self, bot: Bot, config: Config):
        """Initialize the enhanced scheduler service."""
        self.bot = bot
        self.config = config
        self.aladhan = get_aladhan_service(config.prayer_method)
        
        # Feature toggles
        self.prayers_enabled = True
        self.quran_enabled = True
        self.hadith_enabled = True
        self.adhkar_enabled = True
        self.jumuah_enabled = True
        
        # Content indices
        self._quran_index = 0
        self._hadith_index = 0
        
        # Configure scheduler
        jobstores = {'default': MemoryJobStore()}
        executors = {'default': AsyncIOExecutor()}
        job_defaults = {
            'coalesce': True,
            'max_instances': 1,
            'misfire_grace_time': 300
        }
        
        self.scheduler = AsyncIOScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults,
            timezone=config.timezone
        )
        
        logger.info("EnhancedSchedulerService initialized")
    
    async def start(self) -> None:
        """Start the scheduler and setup all jobs."""
        logger.info("Starting enhanced scheduler service...")
        
        # Register default group from config
        await self._register_default_group()
        
        # Schedule daily recalculation at 00:05
        self.scheduler.add_job(
            self._daily_recalculation,
            trigger=CronTrigger(hour=0, minute=5),
            id='daily_recalculation',
            name='Daily Recalculation',
            replace_existing=True
        )
        
        # Schedule daily Quran verse (08:00)
        self.scheduler.add_job(
            self._send_daily_quran_all,
            trigger=CronTrigger(hour=8, minute=0),
            id='daily_quran',
            name='Daily Quran Verse',
            replace_existing=True
        )
        
        # Schedule daily Hadith (20:00)
        self.scheduler.add_job(
            self._send_daily_hadith_all,
            trigger=CronTrigger(hour=20, minute=0),
            id='daily_hadith',
            name='Daily Hadith',
            replace_existing=True
        )
        
        # Schedule Morning Adhkar (06:30)
        self.scheduler.add_job(
            self._send_morning_adhkar_all,
            trigger=CronTrigger(hour=6, minute=30),
            id='morning_adhkar',
            name='Morning Adhkar',
            replace_existing=True
        )
        
        # Schedule Evening Adhkar (16:30)
        self.scheduler.add_job(
            self._send_evening_adhkar_all,
            trigger=CronTrigger(hour=16, minute=30),
            id='evening_adhkar',
            name='Evening Adhkar',
            replace_existing=True
        )
        
        # Schedule Jumuah reminder (every Friday at 11:00)
        self.scheduler.add_job(
            self._send_jumuah_reminder_all,
            trigger=CronTrigger(day_of_week='fri', hour=11, minute=0),
            id='jumuah_reminder',
            name='Jumuah Reminder',
            replace_existing=True
        )
        
        # Schedule today's prayers for all groups
        await self._schedule_prayers_for_all_groups()
        
        # Load content indices
        await self._load_content_indices()
        
        # Start the scheduler
        self.scheduler.start()
        logger.info("Enhanced scheduler started successfully")
    
    async def stop(self) -> None:
        """Stop the scheduler gracefully."""
        logger.info("Stopping scheduler...")
        self.scheduler.shutdown(wait=True)
        await self.aladhan.close()
        logger.info("Scheduler stopped")
    
    async def _register_default_group(self) -> None:
        """Register the default group from config."""
        await db.add_or_update_group(
            chat_id=self.config.group_chat_id,
            title="Default Group",
            latitude=self.config.latitude,
            longitude=self.config.longitude,
            timezone=self.config.timezone,
            prayer_method=self.config.prayer_method
        )
        logger.info(f"Registered default group: {self.config.group_chat_id}")
    
    async def _load_content_indices(self) -> None:
        """Load content indices from database."""
        try:
            index_data = await db.get_daily_content_index()
            if index_data:
                self._quran_index = index_data.get("quran_index", 0)
                self._hadith_index = index_data.get("hadith_index", 0)
        except Exception as e:
            logger.warning(f"Could not load content indices: {e}")
    
    async def _daily_recalculation(self) -> None:
        """Daily job to recalculate prayer times for all groups."""
        logger.info("Running daily recalculation...")
        
        try:
            # Remove old prayer jobs
            self._remove_prayer_jobs()
            
            # Schedule new prayers for all groups
            await self._schedule_prayers_for_all_groups()
            
            logger.info("Daily recalculation completed")
        except Exception as e:
            logger.error(f"Daily recalculation failed: {e}", exc_info=True)
    
    def _remove_prayer_jobs(self) -> None:
        """Remove all existing prayer reminder jobs."""
        for job in self.scheduler.get_jobs():
            if job.id.startswith('prayer_') or job.id.startswith('user_prayer_'):
                job.remove()
    
    async def _schedule_prayers_for_all_groups(self) -> None:
        """Schedule prayer reminders for all active groups."""
        groups = await db.get_all_active_groups()
        
        for group in groups:
            if group.get('prayers_enabled'):
                await self._schedule_group_prayers(group)
        
        # Also schedule for individual users
        await self._schedule_user_prayers()
    
    async def _schedule_group_prayers(self, group: dict) -> None:
        """Schedule prayer reminders for a specific group."""
        chat_id = group['chat_id']
        city = group.get('city')
        country = group.get('country')
        latitude = group.get('latitude') or self.config.latitude
        longitude = group.get('longitude') or self.config.longitude
        timezone = group.get('timezone') or self.config.timezone
        method = group.get('prayer_method') or self.config.prayer_method
        
        # Need either city/country or valid coordinates
        has_city = city and country
        has_coords = latitude is not None and longitude is not None
        
        if not has_city and not has_coords:
            logger.warning(f"No valid location for group {chat_id}, skipping prayer schedule")
            return
        
        # Get today's prayer times
        now = get_current_time(timezone)
        today = now.date()
        
        # Use city/country API if available (more accurate)
        if has_city:
            prayer_data = await self.aladhan.get_prayer_times_by_city(
                city, country, today, method
            )
        else:
            prayer_data = await self.aladhan.get_prayer_times(
                latitude, longitude, today, method, timezone
            )
        
        if not prayer_data:
            logger.warning(f"Could not get prayer times for group {chat_id}")
            return
        
        # Schedule each prayer
        for prayer_name, time_str in prayer_data.get_prayer_times_only().items():
            try:
                hour, minute = map(int, time_str.split(':')[:2])
                
                # MuslimSalat returns 12-hour format; convert PM prayers
                pm_prayers = {"Dhuhr", "Asr", "Maghrib", "Isha"}
                if prayer_name in pm_prayers and hour < 12:
                    hour += 12
                
                tz = get_timezone(timezone)
                prayer_time = tz.localize(datetime(
                    today.year, today.month, today.day, hour, minute
                ))
                
                if prayer_time > now:
                    job_id = f"prayer_group_{chat_id}_{prayer_name.lower()}"
                    self.scheduler.add_job(
                        self._send_prayer_reminder,
                        trigger=DateTrigger(run_date=prayer_time),
                        id=job_id,
                        name=f"{prayer_name} Reminder for Group {chat_id}",
                        args=[chat_id, prayer_name, time_str, prayer_data],
                        replace_existing=True
                    )
                    logger.debug(f"Scheduled {prayer_name} for group {chat_id} at {hour:02d}:{minute:02d}")
            except Exception as e:
                logger.error(f"Error scheduling {prayer_name} for group {chat_id}: {e}")
    
    async def _schedule_user_prayers(self) -> None:
        """Schedule prayer reminders for individual users."""
        users = await db.get_users_for_prayer_notification()
        
        for user in users:
            user_id = user['user_id']
            city = user.get('city')
            country = user.get('country')
            latitude = user.get('latitude')
            longitude = user.get('longitude')
            timezone = user.get('timezone', self.config.timezone)
            method = user.get('prayer_method', self.config.prayer_method)
            
            # Need either city/country or valid lat/long
            if not (city and country) and (not latitude or not longitude):
                continue
            
            # Get today's prayer times for user
            now = get_current_time(timezone)
            today = now.date()
            
            # Use city/country API if available (more accurate)
            if city and country:
                prayer_data = await self.aladhan.get_prayer_times_by_city(
                    city, country, today, method
                )
            else:
                prayer_data = await self.aladhan.get_prayer_times(
                    latitude, longitude, today, method, timezone
                )
            
            if not prayer_data:
                continue
            
            # Schedule each prayer
            for prayer_name, time_str in prayer_data.get_prayer_times_only().items():
                try:
                    hour, minute = map(int, time_str.split(':')[:2])
                    
                    # MuslimSalat returns 12-hour format; convert PM prayers
                    pm_prayers = {"Dhuhr", "Asr", "Maghrib", "Isha"}
                    if prayer_name in pm_prayers and hour < 12:
                        hour += 12
                    
                    tz = get_timezone(timezone)
                    prayer_time = tz.localize(datetime(
                        today.year, today.month, today.day, hour, minute
                    ))
                    
                    if prayer_time > now:
                        job_id = f"user_prayer_{user_id}_{prayer_name.lower()}"
                        self.scheduler.add_job(
                            self._send_user_prayer_reminder,
                            trigger=DateTrigger(run_date=prayer_time),
                            id=job_id,
                            name=f"{prayer_name} for User {user_id}",
                            args=[user_id, prayer_name, time_str, prayer_data],
                            replace_existing=True
                        )
                        logger.debug(f"Scheduled {prayer_name} for user {user_id} at {hour:02d}:{minute:02d}")
                except Exception as e:
                    logger.error(f"Error scheduling {prayer_name} for user {user_id}: {e}")
    
    async def _send_prayer_reminder(
        self,
        chat_id: int,
        prayer_name: str,
        time_str: str,
        prayer_data: PrayerTimesData
    ) -> None:
        """Send prayer reminder to a group."""
        if not self.prayers_enabled:
            return
        
        try:
            # Format message with Hijri date
            hijri_info = ""
            if prayer_data.hijri_date and prayer_data.hijri_month:
                hijri_info = f"\n📅 {prayer_data.hijri_date} {prayer_data.hijri_month} {prayer_data.hijri_year}"
            
            # Build the message with time string directly
            prayer_names_ar = {
                "Fajr": "الفجر", "Dhuhr": "الظهر", "Asr": "العصر",
                "Maghrib": "المغرب", "Isha": "العشاء"
            }
            
            message = f"<b>صلاة {prayer_names_ar.get(prayer_name, prayer_name)}</b>\n"
            message += f"الوقت: {time_str}\n\n"
            message += f"حان وقت صلاة {prayer_names_ar.get(prayer_name, prayer_name)}.\n"
            message += "﴿حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ﴾"
            if hijri_info:
                message += hijri_info
            
            await self.bot.send_message(chat_id=chat_id, text=message)
            logger.info(f"Prayer reminder sent to group {chat_id}: {prayer_name}")
            
        except TelegramForbiddenError:
            logger.warning(f"Bot removed from group {chat_id}, deactivating")
            await db.deactivate_group(chat_id)
        except Exception as e:
            logger.error(f"Failed to send prayer reminder to {chat_id}: {e}")
    
    async def _send_user_prayer_reminder(
        self,
        user_id: int,
        prayer_name: str,
        time_str: str,
        prayer_data: PrayerTimesData
    ) -> None:
        """Send prayer reminder to an individual user."""
        try:
            hijri_info = ""
            if prayer_data.hijri_date and prayer_data.hijri_month:
                hijri_info = f"\n📅 {prayer_data.hijri_date} {prayer_data.hijri_month} {prayer_data.hijri_year}"
            
            # Build the message with time string directly
            prayer_names_ar = {
                "Fajr": "الفجر", "Dhuhr": "الظهر", "Asr": "العصر",
                "Maghrib": "المغرب", "Isha": "العشاء"
            }
            
            message = f"<b>صلاة {prayer_names_ar.get(prayer_name, prayer_name)}</b>\n"
            message += f"الوقت: {time_str}\n\n"
            message += f"حان وقت صلاة {prayer_names_ar.get(prayer_name, prayer_name)}.\n"
            message += "﴿حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ﴾"
            if hijri_info:
                message += hijri_info
            
            await self.bot.send_message(chat_id=user_id, text=message)
            logger.info(f"Prayer reminder sent to user {user_id}: {prayer_name}")
            
        except TelegramForbiddenError:
            logger.warning(f"User {user_id} blocked bot, disabling notifications")
            await db.update_user_notification_settings(user_id, notifications_enabled=False)
        except Exception as e:
            logger.error(f"Failed to send prayer reminder to user {user_id}: {e}")
    
    def _format_adhkar_message(self, adhkar_list: List[dict], title: str, emoji: str) -> str:
        """Format multiple adhkar into a single message."""
        # Select 3 random adhkar
        selected = random.sample(adhkar_list, min(3, len(adhkar_list)))
        
        message = f"{emoji} <b>{title}</b>\n"
        message += "=" * 30 + "\n\n"
        
        for i, dhikr in enumerate(selected, 1):
            message += f"<b>({i})</b>\n"
            message += f"<blockquote>{dhikr['ar']}</blockquote>\n\n"
            message += f"<i>{dhikr['en']}</i>\n"
            message += f"🔄 {dhikr['count']} | 📚 {dhikr['source']}\n"
            message += "\n" + "─" * 20 + "\n\n"
        
        return message
    
    async def _send_morning_adhkar_all(self) -> None:
        """Send morning adhkar to all groups and subscribed users."""
        if not self.adhkar_enabled:
            return
        
        logger.info("Sending morning Adhkar...")
        message = self._format_adhkar_message(
            MORNING_ADHKAR,
            "أذكار الصباح | Morning Adhkar",
            "🌅"
        )
        
        # Send to all groups
        groups = await db.get_all_active_groups()
        for group in groups:
            if group.get('adhkar_enabled', True):
                try:
                    await self.bot.send_message(chat_id=group['chat_id'], text=message)
                except TelegramForbiddenError:
                    await db.deactivate_group(group['chat_id'])
                except Exception as e:
                    logger.error(f"Failed to send adhkar to group {group['chat_id']}: {e}")
        
        # Send to subscribed users
        users = await db.get_users_with_notifications_enabled()
        for user in users:
            if user.get('adhkar_notifications', True):
                try:
                    await self.bot.send_message(chat_id=user['user_id'], text=message)
                except TelegramForbiddenError:
                    await db.update_user_notification_settings(user['user_id'], notifications_enabled=False)
                except Exception as e:
                    pass  # Silent fail for users
        
        logger.info("Morning Adhkar sent")
    
    async def _send_evening_adhkar_all(self) -> None:
        """Send evening adhkar to all groups and subscribed users."""
        if not self.adhkar_enabled:
            return
        
        logger.info("Sending evening Adhkar...")
        message = self._format_adhkar_message(
            EVENING_ADHKAR,
            "أذكار المساء | Evening Adhkar",
            "🌆"
        )
        
        # Send to all groups
        groups = await db.get_all_active_groups()
        for group in groups:
            if group.get('adhkar_enabled', True):
                try:
                    await self.bot.send_message(chat_id=group['chat_id'], text=message)
                except TelegramForbiddenError:
                    await db.deactivate_group(group['chat_id'])
                except Exception as e:
                    logger.error(f"Failed to send adhkar to group {group['chat_id']}: {e}")
        
        # Send to subscribed users
        users = await db.get_users_with_notifications_enabled()
        for user in users:
            if user.get('adhkar_notifications', True):
                try:
                    await self.bot.send_message(chat_id=user['user_id'], text=message)
                except TelegramForbiddenError:
                    await db.update_user_notification_settings(user['user_id'], notifications_enabled=False)
                except Exception as e:
                    pass
        
        logger.info("Evening Adhkar sent")
    
    async def _send_jumuah_reminder_all(self) -> None:
        """Send Jumuah reminder on Fridays."""
        if not self.jumuah_enabled:
            return
        
        logger.info("Sending Jumuah reminder...")
        
        message = (
            "🕌 <b>تذكير صلاة الجمعة</b>\n"
            "Jumuah Prayer Reminder\n\n"
            "﴿ يَا أَيُّهَا الَّذِينَ آمَنُوا إِذَا نُودِيَ لِلصَّلَاةِ مِن يَوْمِ الْجُمُعَةِ "
            "فَاسْعَوْا إِلَىٰ ذِكْرِ اللَّهِ وَذَرُوا الْبَيْعَ ۚ ذَٰلِكُمْ خَيْرٌ لَّكُمْ إِن كُنتُمْ تَعْلَمُونَ ﴾\n\n"
            "<i>\"O you who have believed, when the call to prayer is made on Friday, "
            "then proceed to the remembrance of Allah and leave trade. "
            "That is better for you, if you only knew.\"</i>\n"
            "[الجمعة: 9]\n\n"
            "📿 <b>سنن يوم الجمعة:</b>\n"
            "• قراءة سورة الكهف\n"
            "• الإكثار من الصلاة على النبي ﷺ\n"
            "• الدعاء في ساعة الإجابة\n"
            "• الاغتسال والتطيب\n\n"
            "تقبل الله منا ومنكم صالح الأعمال 🤲"
        )
        
        # Send to groups
        groups = await db.get_all_active_groups()
        for group in groups:
            if group.get('jumuah_enabled', True):
                try:
                    await self.bot.send_message(chat_id=group['chat_id'], text=message)
                except TelegramForbiddenError:
                    await db.deactivate_group(group['chat_id'])
                except Exception as e:
                    logger.error(f"Failed to send Jumuah to group {group['chat_id']}: {e}")
        
        # Send to users
        users = await db.get_users_with_notifications_enabled()
        for user in users:
            if user.get('jumuah_notifications', True):
                try:
                    await self.bot.send_message(chat_id=user['user_id'], text=message)
                except TelegramForbiddenError:
                    await db.update_user_notification_settings(user['user_id'], notifications_enabled=False)
                except Exception as e:
                    pass
        
        logger.info("Jumuah reminder sent")
    
    async def _send_daily_quran_all(self) -> None:
        """Send daily Quran verse to all groups and subscribed users."""
        if not self.quran_enabled:
            return
        
        logger.info("Sending daily Quran verse...")
        
        try:
            ayah = await db.get_next_quran_ayah(self._quran_index)
            if not ayah:
                ayah = await db.get_random_quran_ayah()
            
            if not ayah:
                logger.warning("No Quran verses available")
                return
            
            self._quran_index = ayah.get("id", 0)
            await db.save_daily_content_index(
                quran_index=self._quran_index,
                hadith_index=self._hadith_index
            )
            
            message = format_quran_verse(
                arabic_text=ayah.get("arabic_text", ""),
                translation=ayah.get("translation_en", ""),
                surah_number=ayah.get("surah_number", 1),
                ayah_number=ayah.get("ayah_number", 1),
                surah_name_ar=ayah.get("surah_name_ar", ""),
                surah_name_en=ayah.get("surah_name_en", ""),
                lang="ar"
            )
            
            # Send to groups
            groups = await db.get_all_active_groups()
            for group in groups:
                if group.get('quran_enabled', True):
                    try:
                        await self.bot.send_message(chat_id=group['chat_id'], text=message)
                    except TelegramForbiddenError:
                        await db.deactivate_group(group['chat_id'])
                    except Exception as e:
                        logger.error(f"Failed to send Quran to group {group['chat_id']}: {e}")
            
            # Send to users
            users = await db.get_users_with_notifications_enabled()
            for user in users:
                if user.get('quran_notifications', False):
                    try:
                        await self.bot.send_message(chat_id=user['user_id'], text=message)
                    except TelegramForbiddenError:
                        await db.update_user_notification_settings(user['user_id'], notifications_enabled=False)
                    except Exception as e:
                        pass
            
            logger.info(f"Daily Quran sent: {ayah.get('surah_number')}:{ayah.get('ayah_number')}")
            
        except Exception as e:
            logger.error(f"Failed to send daily Quran: {e}", exc_info=True)
    
    async def _send_daily_hadith_all(self) -> None:
        """Send daily Hadith to all groups and subscribed users."""
        if not self.hadith_enabled:
            return
        
        logger.info("Sending daily Hadith...")
        
        try:
            hadith = await db.get_next_hadith(self._hadith_index)
            if not hadith:
                hadith = await db.get_random_hadith()
            
            if not hadith:
                logger.warning("No Hadith available")
                return
            
            self._hadith_index = hadith.get("id", 0)
            await db.save_daily_content_index(
                quran_index=self._quran_index,
                hadith_index=self._hadith_index
            )
            
            message = format_hadith(
                arabic_text=hadith.get("arabic_text", ""),
                translation=hadith.get("translation_en", ""),
                source=hadith.get("source", hadith.get("collection", "")),
                book=hadith.get("book_name", ""),
                number=hadith.get("hadith_number", ""),
                grade=hadith.get("grade", ""),
                narrator=hadith.get("narrator"),
                lang="ar"
            )
            
            # Send to groups
            groups = await db.get_all_active_groups()
            for group in groups:
                if group.get('hadith_enabled', True):
                    try:
                        await self.bot.send_message(chat_id=group['chat_id'], text=message)
                    except TelegramForbiddenError:
                        await db.deactivate_group(group['chat_id'])
                    except Exception as e:
                        logger.error(f"Failed to send Hadith to group {group['chat_id']}: {e}")
            
            # Send to users
            users = await db.get_users_with_notifications_enabled()
            for user in users:
                if user.get('hadith_notifications', False):
                    try:
                        await self.bot.send_message(chat_id=user['user_id'], text=message)
                    except TelegramForbiddenError:
                        await db.update_user_notification_settings(user['user_id'], notifications_enabled=False)
                    except Exception as e:
                        pass
            
            logger.info(f"Daily Hadith sent")
            
        except Exception as e:
            logger.error(f"Failed to send daily Hadith: {e}", exc_info=True)
    
    # ==================== Public API ====================
    
    async def recalculate_prayers(self) -> None:
        """Force recalculation of prayer times."""
        self._remove_prayer_jobs()
        await self._schedule_prayers_for_all_groups()
    
    async def send_test_reminder(self, chat_id: int = None) -> None:
        """Send a test prayer reminder."""
        chat_id = chat_id or self.config.group_chat_id
        now = get_current_time(self.config.timezone)
        message = format_prayer_reminder("Test", now, is_test=True)
        await self.bot.send_message(chat_id=chat_id, text=message)
    
    async def send_test_adhkar(self, time_of_day: str = "morning") -> None:
        """Send test adhkar."""
        if time_of_day == "morning":
            await self._send_morning_adhkar_all()
        else:
            await self._send_evening_adhkar_all()
    
    async def send_test_jumuah(self) -> None:
        """Send test Jumuah reminder."""
        await self._send_jumuah_reminder_all()
    
    def get_status(self) -> Dict[str, Any]:
        """Get scheduler status."""
        jobs = self.scheduler.get_jobs()
        
        return {
            'running': self.scheduler.running,
            'job_count': len(jobs),
            'prayers_enabled': self.prayers_enabled,
            'quran_enabled': self.quran_enabled,
            'hadith_enabled': self.hadith_enabled,
            'adhkar_enabled': self.adhkar_enabled,
            'jumuah_enabled': self.jumuah_enabled,
        }
    
    def pause_all(self) -> None:
        """Pause all notifications."""
        self.prayers_enabled = False
        self.quran_enabled = False
        self.hadith_enabled = False
        self.adhkar_enabled = False
        self.jumuah_enabled = False
    
    def resume_all(self) -> None:
        """Resume all notifications."""
        self.prayers_enabled = True
        self.quran_enabled = True
        self.hadith_enabled = True
        self.adhkar_enabled = True
        self.jumuah_enabled = True
