"""
Localization Module

Handles multilingual support for the bot.
Primary languages: Arabic (ar) and English (en)

Messages are stored in dictionaries for easy translation management.
"""

from typing import Dict, Optional

# Default language
DEFAULT_LANGUAGE = "ar"  # Arabic as primary for Algerian community

# Supported languages
SUPPORTED_LANGUAGES = ["ar", "en"]


class Messages:
    """
    Multilingual message storage.
    
    Access messages using: Messages.get("key", language)
    """
    
    _messages: Dict[str, Dict[str, str]] = {
        # General messages
        "welcome": {
            "ar": (
                "السلام عليكم ورحمة الله وبركاته\n\n"
                "مرحباً بك في بوت عتبة الإسلامي.\n\n"
                "<b>الأوامر المتاحة:</b>\n"
                "/prayers - عرض مواقيت الصلاة اليوم\n"
                "/nextprayer - عرض وقت الصلاة القادمة\n"
                "/setlocation - تحديد موقعك\n"
                "/notifications - إدارة الإشعارات\n"
                "/quran - آية اليوم\n"
                "/surah - البحث عن سورة\n"
                "/hadith - حديث اليوم\n"
                "/library - المكتبة الإسلامية\n"
                "/feedback - إرسال ملاحظاتك\n"
                "/help - عرض المساعدة\n\n"
                "💡 <i>حدد موقعك للحصول على مواقيت دقيقة: /setlocation</i>\n\n"
                "بارك الله فيكم."
            ),
            "en": (
                "Assalamu Alaikum wa Rahmatullahi wa Barakatuh\n\n"
                "Welcome to Utbah Islamic Bot.\n\n"
                "<b>Available Commands:</b>\n"
                "/prayers - View today's prayer times\n"
                "/nextprayer - View the next prayer time\n"
                "/setlocation - Set your location\n"
                "/notifications - Manage notifications\n"
                "/quran - Verse of the day\n"
                "/surah - Look up a surah\n"
                "/hadith - Hadith of the day\n"
                "/library - Islamic library\n"
                "/feedback - Send your feedback\n"
                "/help - Show help\n\n"
                "💡 <i>Set your location for accurate times: /setlocation</i>\n\n"
                "May Allah bless you."
            ),
        },
        
        "help": {
            "ar": (
                "<b>بوت عتبة الإسلامي - المساعدة</b>\n\n"
                "<b>🕌 أوامر الصلاة:</b>\n"
                "/prayers - عرض مواقيت الصلاة اليوم\n"
                "/nextprayer - عرض الصلاة القادمة\n\n"
                "<b>📍 الموقع والإشعارات:</b>\n"
                "/setlocation - تحديد موقعك\n"
                "/notifications - إدارة الإشعارات\n"
                "/mysettings - عرض إعداداتك\n\n"
                "<b>📖 أوامر القرآن:</b>\n"
                "/quran - آية اليوم (تتغير تلقائياً)\n"
                "/randomayah - آية عشوائية\n"
                "/ayah [سورة:آية] - البحث عن آية محددة\n"
                "/surah [اسم أو رقم] - البحث عن سورة\n"
                "/searchquran [كلمة] - البحث في القرآن\n"
                "/myfavorites - آياتي المفضلة\n"
                "/favorite [سورة:آية] - إضافة للمفضلة\n\n"
                "<b>📜 أوامر الحديث:</b>\n"
                "/hadith - حديث اليوم\n"
                "/randomhadith - حديث عشوائي\n\n"
                "<b>📚 المكتبة:</b>\n"
                "/library - تصفح الكتب الإسلامية\n"
                "/searchbook [كلمة] - البحث عن كتاب\n\n"
                "<b>🏆 التحديات:</b>\n"
                "/challenges - عرض التحديات المتاحة\n"
                "/myprogress - تتبع تقدمك اليومي\n"
                "/mystats - إحصائياتك\n\n"
                "<b>⚙️ الإعدادات:</b>\n"
                "/lang - تغيير اللغة\n"
                "/feedback - إرسال ملاحظاتك للمشرف\n\n"
                "<b>📢 الميزات التلقائية:</b>\n"
                "• تذكيرات الصلاة في أوقاتها\n"
                "• تذكير صلاة الجمعة\n"
                "• آية يومية (8:00 صباحاً)\n"
                "• حديث يومي (8:00 مساءً)\n"
                "• 3 أذكار للصباح والمساء"
            ),
            "en": (
                "<b>Utbah Islamic Bot - Help</b>\n\n"
                "<b>🕌 Prayer Commands:</b>\n"
                "/prayers - View all prayer times for today\n"
                "/nextprayer - View the next upcoming prayer\n\n"
                "<b>📍 Location & Notifications:</b>\n"
                "/setlocation - Set your location\n"
                "/notifications - Manage notifications\n"
                "/mysettings - View your settings\n\n"
                "<b>📖 Quran Commands:</b>\n"
                "/quran - Verse of the day (auto-cycles)\n"
                "/randomayah - Random verse\n"
                "/ayah [surah:verse] - Look up specific verse\n"
                "/surah [name or number] - Look up surah\n"
                "/searchquran [keyword] - Search Quran\n"
                "/myfavorites - My favorite verses\n"
                "/favorite [surah:verse] - Add to favorites\n\n"
                "<b>📜 Hadith Commands:</b>\n"
                "/hadith - Hadith of the day\n"
                "/randomhadith - Random hadith\n\n"
                "<b>📚 Library:</b>\n"
                "/library - Browse Islamic books\n"
                "/searchbook [word] - Search for a book\n\n"
                "<b>🏆 Challenges:</b>\n"
                "/challenges - View available challenges\n"
                "/myprogress - Track your daily progress\n"
                "/mystats - Your statistics\n\n"
                "<b>⚙️ Settings:</b>\n"
                "/lang - Change language\n"
                "/feedback - Send feedback to admin\n\n"
                "<b>📢 Auto Features:</b>\n"
                "• Prayer reminders at their times\n"
                "• Jumuah (Friday) prayer reminder\n"
                "• Daily verse (8:00 AM)\n"
                "• Daily hadith (8:00 PM)\n"
                "• 3 Morning & evening Adhkar"
            ),
        },
        
        # Prayer messages
        "prayer_times_header": {
            "ar": "<b>مواقيت الصلاة</b>",
            "en": "<b>Prayer Times</b>",
        },
        
        "prayer_location": {
            "ar": "الموقع: الجزائر",
            "en": "Location: Algeria",
        },
        
        "prayer_blessing": {
            "ar": "تقبل الله صلاتكم وطاعتكم.",
            "en": "May Allah accept your prayers.",
        },
        
        # Prayer names
        "fajr": {"ar": "الفجر", "en": "Fajr"},
        "sunrise": {"ar": "الشروق", "en": "Sunrise"},
        "dhuhr": {"ar": "الظهر", "en": "Dhuhr"},
        "asr": {"ar": "العصر", "en": "Asr"},
        "maghrib": {"ar": "المغرب", "en": "Maghrib"},
        "isha": {"ar": "العشاء", "en": "Isha"},
        
        # Prayer reminders
        "prayer_reminder_fajr": {
            "ar": (
                "حان وقت صلاة الفجر.\n"
                "قال رسول الله ﷺ: «من صلى الصبح فهو في ذمة الله»"
            ),
            "en": (
                "It is time for Fajr prayer.\n"
                "The Prophet ﷺ said: 'Whoever prays Fajr is under Allah's protection.'"
            ),
        },
        "prayer_reminder_dhuhr": {
            "ar": (
                "حان وقت صلاة الظهر.\n"
                "خذ لحظة للوقوف بين يدي ربك."
            ),
            "en": (
                "It is time for Dhuhr prayer.\n"
                "Take a moment to stand before your Lord."
            ),
        },
        "prayer_reminder_asr": {
            "ar": (
                "حان وقت صلاة العصر.\n"
                "﴿حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ﴾"
            ),
            "en": (
                "It is time for Asr prayer.\n"
                "'Guard strictly the prayers, especially the middle prayer.'"
            ),
        },
        "prayer_reminder_maghrib": {
            "ar": (
                "حان وقت صلاة المغرب.\n"
                "غربت الشمس، فبادروا إلى الصلاة."
            ),
            "en": (
                "It is time for Maghrib prayer.\n"
                "The sun has set. Hasten to prayer."
            ),
        },
        "prayer_reminder_isha": {
            "ar": (
                "حان وقت صلاة العشاء.\n"
                "صلاة الليل راحة للقلب وسكينة للنفس."
            ),
            "en": (
                "It is time for Isha prayer.\n"
                "The night prayer brings peace to the heart."
            ),
        },
        
        "next_prayer": {
            "ar": "الصلاة القادمة",
            "en": "Next Prayer",
        },
        "time": {
            "ar": "الوقت",
            "en": "Time",
        },
        "remaining": {
            "ar": "المتبقي",
            "en": "Remaining",
        },
        "all_prayers_passed": {
            "ar": "انتهت صلوات اليوم. راجع مواقيت الغد بـ /prayers",
            "en": "All prayers for today have passed. Check tomorrow's times with /prayers",
        },
        
        # Quran messages
        "quran_verse_of_day": {
            "ar": "<b>آية اليوم</b>",
            "en": "<b>Verse of the Day</b>",
        },
        "quran_surah": {
            "ar": "سورة",
            "en": "Surah",
        },
        "quran_ayah": {
            "ar": "آية",
            "en": "Ayah",
        },
        "read_tafsir": {
            "ar": "قراءة التفسير",
            "en": "Read Tafsir",
        },
        "tafsir_title": {
            "ar": "<b>التفسير</b>",
            "en": "<b>Tafsir</b>",
        },
        "tafsir_source": {
            "ar": "المصدر",
            "en": "Source",
        },
        
        # Hadith messages
        "hadith_of_day": {
            "ar": "<b>حديث اليوم</b>",
            "en": "<b>Hadith of the Day</b>",
        },
        "hadith_source": {
            "ar": "المصدر",
            "en": "Source",
        },
        "hadith_grade": {
            "ar": "الدرجة",
            "en": "Grade",
        },
        "hadith_sahih": {
            "ar": "صحيح",
            "en": "Sahih",
        },
        "hadith_hasan": {
            "ar": "حسن",
            "en": "Hasan",
        },
        
        # Library messages
        "library_title": {
            "ar": "<b>المكتبة الإسلامية</b>",
            "en": "<b>Islamic Library</b>",
        },
        "library_choose_category": {
            "ar": "اختر القسم:",
            "en": "Choose a category:",
        },
        "library_choose_book": {
            "ar": "اختر الكتاب:",
            "en": "Choose a book:",
        },
        "library_download": {
            "ar": "تحميل",
            "en": "Download",
        },
        "library_back": {
            "ar": "رجوع",
            "en": "Back",
        },
        "library_no_books": {
            "ar": "لا توجد كتب في هذا القسم حالياً.",
            "en": "No books available in this category yet.",
        },
        
        # Categories
        "category_aqidah": {"ar": "العقيدة", "en": "Aqidah"},
        "category_fiqh": {"ar": "الفقه", "en": "Fiqh"},
        "category_tazkiyah": {"ar": "التزكية", "en": "Tazkiyah"},
        "category_sirah": {"ar": "السيرة", "en": "Sirah"},
        "category_quran_sciences": {"ar": "علوم القرآن", "en": "Quran Sciences"},
        
        # Errors
        "error_general": {
            "ar": "حدث خطأ. يرجى المحاولة لاحقاً.",
            "en": "An error occurred. Please try again later.",
        },
        "error_not_found": {
            "ar": "لم يتم العثور على المحتوى المطلوب.",
            "en": "The requested content was not found.",
        },
        
        # Language selection
        "lang_current": {
            "ar": "اللغة الحالية: العربية",
            "en": "Current language: English",
        },
        "lang_changed": {
            "ar": "تم تغيير اللغة إلى العربية.",
            "en": "Language changed to English.",
        },
        "lang_choose": {
            "ar": "اختر اللغة:",
            "en": "Choose language:",
        },
        
        # ============== Phase 4: Challenges ==============
        "challenges_title": {
            "ar": "<b>التحديات</b>",
            "en": "<b>Challenges</b>",
        },
        "challenges_intro": {
            "ar": "اختر تحدياً للانضمام إليه. التتبع خاص ولا يُعرض للآخرين.",
            "en": "Choose a challenge to join. Tracking is private and not shown to others.",
        },
        "challenges_my": {
            "ar": "<b>تحدياتي</b>",
            "en": "<b>My Challenges</b>",
        },
        "challenges_none": {
            "ar": "لم تنضم لأي تحدٍ بعد.\n\nاستخدم /challenges لاستعراض التحديات المتاحة.",
            "en": "You haven't joined any challenges yet.\n\nUse /challenges to browse available challenges.",
        },
        "challenges_join_success": {
            "ar": "تم الانضمام للتحدي بنجاح!\n\nالهدف اليومي: {target} {unit}\n\nاستخدم /myprogress لتتبع تقدمك.",
            "en": "Successfully joined the challenge!\n\nDaily target: {target} {unit}\n\nUse /myprogress to track your progress.",
        },
        "challenges_already_joined": {
            "ar": "أنت منضم لهذا التحدي بالفعل.",
            "en": "You are already enrolled in this challenge.",
        },
        "challenges_left": {
            "ar": "تم الخروج من التحدي.",
            "en": "You have left the challenge.",
        },
        "challenges_category_worship": {
            "ar": "عبادات",
            "en": "Worship",
        },
        "challenges_category_physical": {
            "ar": "بدنية",
            "en": "Physical",
        },
        "progress_title": {
            "ar": "<b>تقدمك اليوم</b>",
            "en": "<b>Your Progress Today</b>",
        },
        "progress_recorded": {
            "ar": "تم تسجيل التقدم!\n\n{value}/{target} {unit}\n{status}",
            "en": "Progress recorded!\n\n{value}/{target} {unit}\n{status}",
        },
        "progress_completed": {
            "ar": "أحسنت! أكملت هدفك اليوم!",
            "en": "Well done! You completed your target today!",
        },
        "progress_keep_going": {
            "ar": "استمر! بقي {remaining} {unit}",
            "en": "Keep going! {remaining} {unit} remaining",
        },
        "progress_log_prompt": {
            "ar": "أدخل تقدمك لـ <b>{challenge}</b>:",
            "en": "Enter your progress for <b>{challenge}</b>:",
        },
        "streak_message": {
            "ar": "سلسلة الأيام: {streak} يوم متتالي",
            "en": "Current streak: {streak} consecutive days",
        },
        "stats_title": {
            "ar": "<b>إحصائياتك</b>",
            "en": "<b>Your Statistics</b>",
        },
        "stats_active_challenges": {
            "ar": "التحديات النشطة: {count}",
            "en": "Active challenges: {count}",
        },
        "stats_completed_days": {
            "ar": "إجمالي الأيام المكتملة: {count}",
            "en": "Total completed days: {count}",
        },
        "btn_join": {
            "ar": "انضمام",
            "en": "Join",
        },
        "btn_leave": {
            "ar": "مغادرة",
            "en": "Leave",
        },
        "btn_log_progress": {
            "ar": "تسجيل التقدم",
            "en": "Log Progress",
        },
        "btn_done": {
            "ar": "تم",
            "en": "Done",
        },
        "btn_view_progress": {
            "ar": "عرض التقدم",
            "en": "View Progress",
        },
        "encouragement_1": {
            "ar": "بارك الله فيك! استمر على هذا العمل الصالح.",
            "en": "May Allah bless you! Keep up the good work.",
        },
        "encouragement_2": {
            "ar": "ما شاء الله! أنت على الطريق الصحيح.",
            "en": "MashaAllah! You are on the right path.",
        },
        "encouragement_3": {
            "ar": "أحسنت! كل خطوة تقربك من الله.",
            "en": "Well done! Every step brings you closer to Allah.",
        },
    }
    
    @classmethod
    def get(cls, key: str, lang: str = DEFAULT_LANGUAGE) -> str:
        """
        Get a message by key and language.
        
        Args:
            key: Message key.
            lang: Language code ('ar' or 'en').
            
        Returns:
            Translated message or key if not found.
        """
        if key not in cls._messages:
            return key
        
        messages = cls._messages[key]
        
        # Fall back to default language if requested language not available
        if lang not in messages:
            lang = DEFAULT_LANGUAGE
        
        return messages.get(lang, key)
    
    @classmethod
    def get_prayer_name(cls, prayer: str, lang: str = DEFAULT_LANGUAGE) -> str:
        """Get translated prayer name."""
        prayer_keys = {
            "Fajr": "fajr",
            "Sunrise": "sunrise",
            "Dhuhr": "dhuhr",
            "Asr": "asr",
            "Maghrib": "maghrib",
            "Isha": "isha",
        }
        key = prayer_keys.get(prayer, prayer.lower())
        return cls.get(key, lang)
    
    @classmethod
    def get_prayer_reminder(cls, prayer: str, lang: str = DEFAULT_LANGUAGE) -> str:
        """Get prayer reminder message."""
        key = f"prayer_reminder_{prayer.lower()}"
        return cls.get(key, lang)
    
    @classmethod
    def get_category_name(cls, category: str, lang: str = DEFAULT_LANGUAGE) -> str:
        """Get translated category name."""
        key = f"category_{category.lower().replace(' ', '_')}"
        return cls.get(key, lang)


def get_user_language(user_id: int) -> str:
    """
    Get the preferred language for a user.
    
    For now, returns default. Will be extended to read from database.
    
    Args:
        user_id: Telegram user ID.
        
    Returns:
        Language code.
    """
    # TODO: Read from database in future
    return DEFAULT_LANGUAGE


async def set_user_language(user_id: int, lang: str) -> None:
    """
    Set the preferred language for a user.
    
    Args:
        user_id: Telegram user ID.
        lang: Language code.
    """
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {lang}")
    
    # TODO: Save to database
    pass
