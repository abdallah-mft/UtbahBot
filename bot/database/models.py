""" 
Database Models Module

Defines the database schema for the Islamic Telegram Bot.
Uses raw SQL for SQLite compatibility with aiosqlite.

Tables:
- users: Bot users with language preference
- prayer_times: Cached prayer times
- settings: Bot configuration
- quran_ayahs: Quran verses (Phase 2)
- tafsir: Quran tafsir/exegesis (Phase 2)
- hadith: Hadith collection (Phase 2)
- books: Digital library (Phase 3)
- admin_log: Admin action audit log
"""

# SQL Schema for all tables
SCHEMA_SQL = """
-- Users table
-- Stores information about users who interact with the bot
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    first_name TEXT,
    last_name TEXT,
    language_code TEXT DEFAULT 'ar',
    is_admin INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for faster user lookups
CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id);

-- Prayer times cache table
-- Stores calculated prayer times for quick retrieval
CREATE TABLE IF NOT EXISTS prayer_times (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    fajr TEXT NOT NULL,
    sunrise TEXT NOT NULL,
    dhuhr TEXT NOT NULL,
    asr TEXT NOT NULL,
    maghrib TEXT NOT NULL,
    isha TEXT NOT NULL,
    calculation_method TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(date, calculation_method, latitude, longitude)
);

-- Index for date lookups
CREATE INDEX IF NOT EXISTS idx_prayer_times_date ON prayer_times(date);

-- Settings table
-- Stores bot configuration that can be changed at runtime
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT UNIQUE NOT NULL,
    value TEXT NOT NULL,
    description TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert default settings
INSERT OR IGNORE INTO settings (key, value, description) VALUES
    ('prayers_enabled', '1', 'Enable/disable prayer reminders'),
    ('quran_enabled', '1', 'Enable/disable Quran posts'),
    ('hadith_enabled', '1', 'Enable/disable Hadith posts'),
    ('library_enabled', '1', 'Enable/disable digital library'),
    ('challenges_enabled', '0', 'Enable/disable challenges'),
    ('default_language', 'ar', 'Default bot language'),
    ('quran_post_time', '08:00', 'Time to post daily Quran verse'),
    ('hadith_post_time', '20:00', 'Time to post daily Hadith'),
    ('last_quran_ayah_id', '0', 'Last posted Quran ayah ID'),
    ('last_hadith_id', '0', 'Last posted Hadith ID');

-- Quran ayahs table (Phase 2)
-- Stores Quran verses with Arabic text and translations
CREATE TABLE IF NOT EXISTS quran_ayahs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    surah_number INTEGER NOT NULL,
    ayah_number INTEGER NOT NULL,
    surah_name_ar TEXT NOT NULL,
    surah_name_en TEXT NOT NULL,
    arabic_text TEXT NOT NULL,
    translation_en TEXT,
    translation_fr TEXT,
    juz_number INTEGER,
    page_number INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(surah_number, ayah_number)
);

-- Indexes for Quran lookups
CREATE INDEX IF NOT EXISTS idx_quran_surah ON quran_ayahs(surah_number);
CREATE INDEX IF NOT EXISTS idx_quran_surah_ayah ON quran_ayahs(surah_number, ayah_number);

-- Tafsir table (Phase 2)
-- Stores Quran tafsir (exegesis) linked to ayahs
CREATE TABLE IF NOT EXISTS tafsir (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ayah_id INTEGER NOT NULL,
    surah_number INTEGER NOT NULL,
    ayah_number INTEGER NOT NULL,
    tafsir_text TEXT NOT NULL,
    source TEXT NOT NULL,
    tafsir_id INTEGER DEFAULT 1,
    language TEXT DEFAULT 'ar',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ayah_id) REFERENCES quran_ayahs(id)
);

-- Index for tafsir lookups
CREATE INDEX IF NOT EXISTS idx_tafsir_ayah ON tafsir(ayah_id);
CREATE INDEX IF NOT EXISTS idx_tafsir_surah_ayah ON tafsir(surah_number, ayah_number);
CREATE INDEX IF NOT EXISTS idx_tafsir_source ON tafsir(tafsir_id);

-- Hadith table (Phase 2)
-- Stores authenticated hadith with grades
CREATE TABLE IF NOT EXISTS hadith (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    collection TEXT NOT NULL,
    book_name TEXT,
    hadith_number TEXT,
    arabic_text TEXT NOT NULL,
    translation_en TEXT,
    translation_fr TEXT,
    narrator TEXT,
    grade TEXT NOT NULL,
    source TEXT NOT NULL,
    chapter TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for hadith lookups
CREATE INDEX IF NOT EXISTS idx_hadith_collection ON hadith(collection);
CREATE INDEX IF NOT EXISTS idx_hadith_grade ON hadith(grade);

-- Books table (Phase 3)
-- Stores digital library book metadata
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    category TEXT NOT NULL,
    language TEXT NOT NULL,
    description TEXT,
    telegram_file_id TEXT,
    file_size INTEGER,
    file_type TEXT DEFAULT 'pdf',
    is_active INTEGER DEFAULT 1,
    download_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for book lookups
CREATE INDEX IF NOT EXISTS idx_books_category ON books(category);
CREATE INDEX IF NOT EXISTS idx_books_language ON books(language);
CREATE INDEX IF NOT EXISTS idx_books_active ON books(is_active);

-- Admin actions log
-- Logs all administrative actions for audit
CREATE TABLE IF NOT EXISTS admin_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (admin_id) REFERENCES users(telegram_id)
);

-- Index for admin log queries
CREATE INDEX IF NOT EXISTS idx_admin_log_admin_id ON admin_log(admin_id);
CREATE INDEX IF NOT EXISTS idx_admin_log_created_at ON admin_log(created_at);

-- Daily content tracking
-- Tracks which content has been posted on which day
CREATE TABLE IF NOT EXISTS daily_content (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_type TEXT NOT NULL,
    content_id INTEGER NOT NULL,
    posted_date TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(content_type, posted_date)
);

CREATE INDEX IF NOT EXISTS idx_daily_content_date ON daily_content(posted_date);

-- ============== Phase 4: Challenges ==============

-- Challenges table
-- Stores available challenges
CREATE TABLE IF NOT EXISTS challenges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name_ar TEXT NOT NULL,
    name_en TEXT NOT NULL,
    description_ar TEXT,
    description_en TEXT,
    category TEXT NOT NULL,
    target_type TEXT NOT NULL,
    default_target INTEGER NOT NULL,
    unit_ar TEXT NOT NULL,
    unit_en TEXT NOT NULL,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for challenge lookups
CREATE INDEX IF NOT EXISTS idx_challenges_category ON challenges(category);
CREATE INDEX IF NOT EXISTS idx_challenges_active ON challenges(is_active);

-- User challenge enrollment
-- Tracks which users joined which challenges
CREATE TABLE IF NOT EXISTS user_challenges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    challenge_id INTEGER NOT NULL,
    target INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(telegram_id),
    FOREIGN KEY (challenge_id) REFERENCES challenges(id),
    UNIQUE(user_id, challenge_id, start_date)
);

CREATE INDEX IF NOT EXISTS idx_user_challenges_user ON user_challenges(user_id);
CREATE INDEX IF NOT EXISTS idx_user_challenges_active ON user_challenges(is_active);

-- User challenge progress
-- Tracks daily progress for each user challenge
CREATE TABLE IF NOT EXISTS user_challenge_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_challenge_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    completed_value INTEGER DEFAULT 0,
    is_completed INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_challenge_id) REFERENCES user_challenges(id),
    UNIQUE(user_challenge_id, date)
);

CREATE INDEX IF NOT EXISTS idx_progress_date ON user_challenge_progress(date);
CREATE INDEX IF NOT EXISTS idx_progress_user_challenge ON user_challenge_progress(user_challenge_id);

-- User favorites table
-- Stores user's favorite Quran verses
CREATE TABLE IF NOT EXISTS user_favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    surah_number INTEGER NOT NULL,
    ayah_number INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, surah_number, ayah_number)
);

CREATE INDEX IF NOT EXISTS idx_favorites_user ON user_favorites(user_id);
CREATE INDEX IF NOT EXISTS idx_favorites_ayah ON user_favorites(surah_number, ayah_number);

-- ============== Multi-Group Support ==============

-- Groups table
-- Stores groups where the bot operates
CREATE TABLE IF NOT EXISTS bot_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER UNIQUE NOT NULL,
    title TEXT,
    is_active INTEGER DEFAULT 1,
    latitude REAL,
    longitude REAL,
    city TEXT,
    country TEXT,
    timezone TEXT DEFAULT 'Africa/Algiers',
    prayer_method TEXT DEFAULT 'MWL',
    prayers_enabled INTEGER DEFAULT 1,
    quran_enabled INTEGER DEFAULT 1,
    hadith_enabled INTEGER DEFAULT 1,
    adhkar_enabled INTEGER DEFAULT 1,
    jumuah_enabled INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_bot_groups_chat_id ON bot_groups(chat_id);
CREATE INDEX IF NOT EXISTS idx_bot_groups_active ON bot_groups(is_active);

-- User settings table
-- Stores individual user settings for location and notifications
CREATE TABLE IF NOT EXISTS user_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    latitude REAL,
    longitude REAL,
    city TEXT,
    country TEXT,
    timezone TEXT DEFAULT 'Africa/Algiers',
    prayer_method TEXT DEFAULT 'MWL',
    notifications_enabled INTEGER DEFAULT 0,
    prayer_notifications INTEGER DEFAULT 1,
    quran_notifications INTEGER DEFAULT 0,
    hadith_notifications INTEGER DEFAULT 0,
    adhkar_notifications INTEGER DEFAULT 1,
    jumuah_notifications INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(telegram_id)
);

CREATE INDEX IF NOT EXISTS idx_user_settings_user ON user_settings(user_id);
CREATE INDEX IF NOT EXISTS idx_user_settings_notifications ON user_settings(notifications_enabled);

-- Prayer times cache per location
-- Updated to support multiple locations
CREATE TABLE IF NOT EXISTS prayer_times_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    fajr TEXT NOT NULL,
    sunrise TEXT NOT NULL,
    dhuhr TEXT NOT NULL,
    asr TEXT NOT NULL,
    maghrib TEXT NOT NULL,
    isha TEXT NOT NULL,
    imsak TEXT,
    midnight TEXT,
    firstthird TEXT,
    lastthird TEXT,
    method TEXT NOT NULL,
    timezone TEXT NOT NULL,
    hijri_date TEXT,
    hijri_month TEXT,
    hijri_year TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(date, latitude, longitude, method)
);

CREATE INDEX IF NOT EXISTS idx_prayer_cache_date ON prayer_times_cache(date);
CREATE INDEX IF NOT EXISTS idx_prayer_cache_location ON prayer_times_cache(latitude, longitude);

-- Insert default challenges
INSERT OR IGNORE INTO challenges (id, name_ar, name_en, description_ar, description_en, category, target_type, default_target, unit_ar, unit_en) VALUES
    (1, 'قراءة القرآن', 'Quran Reading', 'قراءة صفحات من القرآن الكريم يومياً', 'Read pages from the Quran daily', 'worship', 'pages', 2, 'صفحة', 'pages'),
    (2, 'أذكار الصباح والمساء', 'Morning/Evening Adhkar', 'المحافظة على أذكار الصباح والمساء', 'Maintain morning and evening remembrance', 'worship', 'completion', 1, 'مرة', 'times'),
    (3, 'صلاة الضحى', 'Duha Prayer', 'صلاة ركعتين إلى ثمان ركعات ضحى', 'Pray 2-8 rakaat of Duha', 'worship', 'rakaat', 2, 'ركعة', 'rakaat'),
    (4, 'قيام الليل', 'Night Prayer', 'صلاة قيام الليل ولو ركعتين', 'Pray night prayer even if 2 rakaat', 'worship', 'rakaat', 2, 'ركعة', 'rakaat'),
    (5, 'الاستغفار', 'Istighfar', 'الاستغفار مئة مرة يومياً', 'Say Istighfar 100 times daily', 'worship', 'count', 100, 'مرة', 'times'),
    (6, 'التسبيح', 'Tasbih', 'سبحان الله وبحمده مئة مرة', 'Say SubhanAllah wa bihamdihi 100 times', 'worship', 'count', 100, 'مرة', 'times'),
    (7, 'تمارين رياضية', 'Physical Exercise', 'ممارسة التمارين الرياضية', 'Physical exercise', 'physical', 'minutes', 30, 'دقيقة', 'minutes'),
    (8, 'المشي', 'Walking', 'المشي يومياً', 'Daily walking', 'physical', 'steps', 5000, 'خطوة', 'steps');
"""


# Helper functions for common database operations

async def get_setting(key: str, default: str = None) -> str:
    """
    Get a setting value from the database.
    
    Args:
        key: Setting key.
        default: Default value if not found.
        
    Returns:
        Setting value or default.
    """
    from bot.database.db import fetch_one
    
    result = await fetch_one(
        "SELECT value FROM settings WHERE key = ?",
        (key,)
    )
    
    if result:
        return result['value']
    return default


async def set_setting(key: str, value: str) -> None:
    """
    Set a setting value in the database.
    
    Args:
        key: Setting key.
        value: Setting value.
    """
    from bot.database.db import execute_query, get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT OR REPLACE INTO settings (key, value, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        """,
        (key, value)
    )
    await conn.commit()


async def log_admin_action(admin_id: int, action: str, details: str = None) -> None:
    """
    Log an admin action to the database.
    
    Args:
        admin_id: Telegram ID of the admin.
        action: Description of the action.
        details: Additional details (optional).
    """
    from bot.database.db import execute_query, get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT INTO admin_log (admin_id, action, details)
        VALUES (?, ?, ?)
        """,
        (admin_id, action, details)
    )
    await conn.commit()


async def save_prayer_times(
    date_str: str,
    fajr: str,
    sunrise: str,
    dhuhr: str,
    asr: str,
    maghrib: str,
    isha: str,
    method: str,
    latitude: float,
    longitude: float
) -> None:
    """
    Save prayer times to the database cache.
    
    Args:
        date_str: Date in YYYY-MM-DD format.
        fajr: Fajr time in HH:MM format.
        sunrise: Sunrise time.
        dhuhr: Dhuhr time.
        asr: Asr time.
        maghrib: Maghrib time.
        isha: Isha time.
        method: Calculation method used.
        latitude: Location latitude.
        longitude: Location longitude.
    """
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT OR REPLACE INTO prayer_times 
        (date, fajr, sunrise, dhuhr, asr, maghrib, isha, 
         calculation_method, latitude, longitude)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (date_str, fajr, sunrise, dhuhr, asr, maghrib, isha,
         method, latitude, longitude)
    )
    await conn.commit()


async def get_cached_prayer_times(
    date_str: str,
    method: str,
    latitude: float,
    longitude: float
) -> dict:
    """
    Get cached prayer times from the database.
    
    Args:
        date_str: Date in YYYY-MM-DD format.
        method: Calculation method.
        latitude: Location latitude.
        longitude: Location longitude.
        
    Returns:
        Dictionary with prayer times or None.
    """
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT fajr, sunrise, dhuhr, asr, maghrib, isha
        FROM prayer_times
        WHERE date = ? AND calculation_method = ?
        AND latitude = ? AND longitude = ?
        """,
        (date_str, method, latitude, longitude)
    )


# ============== User Functions ==============

async def get_user_language(telegram_id: int) -> str:
    """
    Get user's preferred language.
    
    Args:
        telegram_id: Telegram user ID.
        
    Returns:
        Language code ('ar' or 'en'), defaults to 'ar'.
    """
    from bot.database.db import fetch_one
    
    result = await fetch_one(
        "SELECT language_code FROM users WHERE telegram_id = ?",
        (telegram_id,)
    )
    
    if result:
        return result['language_code']
    return 'ar'  # Default to Arabic


async def set_user_language(telegram_id: int, language: str) -> None:
    """
    Set user's preferred language.
    
    Args:
        telegram_id: Telegram user ID.
        language: Language code.
    """
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT INTO users (telegram_id, language_code)
        VALUES (?, ?)
        ON CONFLICT(telegram_id) DO UPDATE SET
            language_code = excluded.language_code,
            updated_at = CURRENT_TIMESTAMP
        """,
        (telegram_id, language)
    )
    await conn.commit()


async def ensure_user_exists(telegram_id: int, username: str = None, 
                            first_name: str = None, last_name: str = None) -> None:
    """
    Ensure a user exists in the database.
    
    Args:
        telegram_id: Telegram user ID.
        username: Username (optional).
        first_name: First name (optional).
        last_name: Last name (optional).
    """
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT INTO users (telegram_id, username, first_name, last_name)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(telegram_id) DO UPDATE SET
            username = COALESCE(excluded.username, users.username),
            first_name = COALESCE(excluded.first_name, users.first_name),
            last_name = COALESCE(excluded.last_name, users.last_name),
            updated_at = CURRENT_TIMESTAMP
        """,
        (telegram_id, username, first_name, last_name)
    )
    await conn.commit()


# ============== Quran Functions ==============

async def get_quran_ayah(surah: int, ayah: int) -> dict:
    """
    Get a specific Quran ayah.
    
    Args:
        surah: Surah number.
        ayah: Ayah number.
        
    Returns:
        Dictionary with ayah data or None.
    """
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT id, surah_number, ayah_number, surah_name_ar, surah_name_en,
               arabic_text, translation_en, translation_fr, juz_number
        FROM quran_ayahs
        WHERE surah_number = ? AND ayah_number = ?
        """,
        (surah, ayah)
    )


async def get_random_quran_ayah() -> dict:
    """
    Get a random Quran ayah.
    
    Returns:
        Dictionary with ayah data or None.
    """
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT id, surah_number, ayah_number, surah_name_ar, surah_name_en,
               arabic_text, translation_en, translation_fr, juz_number
        FROM quran_ayahs
        ORDER BY RANDOM()
        LIMIT 1
        """
    )


async def get_next_quran_ayah(last_id: int = 0) -> dict:
    """
    Get the next Quran ayah for sequential posting.
    
    Args:
        last_id: ID of the last posted ayah.
        
    Returns:
        Dictionary with ayah data or None.
    """
    from bot.database.db import fetch_one
    
    result = await fetch_one(
        """
        SELECT id, surah_number, ayah_number, surah_name_ar, surah_name_en,
               arabic_text, translation_en, translation_fr, juz_number
        FROM quran_ayahs
        WHERE id > ?
        ORDER BY id
        LIMIT 1
        """,
        (last_id,)
    )
    
    # If no more ayahs, wrap around to beginning
    if not result:
        result = await fetch_one(
            """
            SELECT id, surah_number, ayah_number, surah_name_ar, surah_name_en,
                   arabic_text, translation_en, translation_fr, juz_number
            FROM quran_ayahs
            ORDER BY id
            LIMIT 1
            """
        )
    
    return result


async def get_quran_ayah_count() -> int:
    """Get total number of ayahs in the database."""
    from bot.database.db import fetch_one
    
    result = await fetch_one("SELECT COUNT(*) as count FROM quran_ayahs")
    return result['count'] if result else 0


async def add_quran_ayah(
    surah_number: int,
    ayah_number: int,
    surah_name_ar: str,
    surah_name_en: str,
    arabic_text: str,
    translation_en: str = None,
    translation_fr: str = None,
    juz_number: int = None
) -> int:
    """
    Add a Quran ayah to the database.
    
    Returns:
        The ID of the inserted ayah.
    """
    from bot.database.db import get_connection
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT OR REPLACE INTO quran_ayahs 
        (surah_number, ayah_number, surah_name_ar, surah_name_en,
         arabic_text, translation_en, translation_fr, juz_number)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (surah_number, ayah_number, surah_name_ar, surah_name_en,
         arabic_text, translation_en, translation_fr, juz_number)
    )
    await conn.commit()
    return cursor.lastrowid


# ============== Tafsir Functions ==============

async def get_tafsir(surah: int, ayah: int, tafsir_id: int = 1, language: str = 'ar') -> dict:
    """
    Get tafsir for a specific ayah.
    
    Args:
        surah: Surah number.
        ayah: Ayah number.
        tafsir_id: Tafsir source ID (1=Ibn Kathir, 2=Tabari, 3=Qurtubi).
        language: Tafsir language.
        
    Returns:
        Dictionary with tafsir data or None.
    """
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT t.id, t.tafsir_text, t.source, t.tafsir_id, t.language,
               q.surah_name_ar, q.surah_name_en
        FROM tafsir t
        JOIN quran_ayahs q ON t.ayah_id = q.id
        WHERE t.surah_number = ? AND t.ayah_number = ?
        AND t.tafsir_id = ? AND t.language = ?
        """,
        (surah, ayah, tafsir_id, language)
    )


async def add_tafsir(
    ayah_id: int,
    surah_number: int,
    ayah_number: int,
    tafsir_text: str,
    source: str,
    tafsir_id: int = 1,
    language: str = 'ar'
) -> int:
    """Add tafsir for an ayah."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT INTO tafsir (ayah_id, surah_number, ayah_number, tafsir_text, source, tafsir_id, language)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (ayah_id, surah_number, ayah_number, tafsir_text, source, tafsir_id, language)
    )
    await conn.commit()
    return cursor.lastrowid


# ============== Hadith Functions ==============

async def get_hadith_by_id(hadith_id: int) -> dict:
    """
    Get a hadith by ID.
    
    Args:
        hadith_id: Hadith ID.
        
    Returns:
        Dictionary with hadith data or None.
    """
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT id, collection, book_name, hadith_number, arabic_text,
               translation_en, translation_fr, narrator, grade, source, chapter
        FROM hadith
        WHERE id = ?
        """,
        (hadith_id,)
    )


async def get_random_hadith(grade: str = None) -> dict:
    """
    Get a random hadith.
    
    Args:
        grade: Filter by grade (Sahih, Hasan). None for any.
        
    Returns:
        Dictionary with hadith data or None.
    """
    from bot.database.db import fetch_one
    
    if grade:
        return await fetch_one(
            """
            SELECT id, collection, book_name, hadith_number, arabic_text,
                   translation_en, translation_fr, narrator, grade, source, chapter
            FROM hadith
            WHERE grade = ?
            ORDER BY RANDOM()
            LIMIT 1
            """,
            (grade,)
        )
    else:
        return await fetch_one(
            """
            SELECT id, collection, book_name, hadith_number, arabic_text,
                   translation_en, translation_fr, narrator, grade, source, chapter
            FROM hadith
            ORDER BY RANDOM()
            LIMIT 1
            """
        )


async def get_next_hadith(last_id: int = 0) -> dict:
    """
    Get the next hadith for sequential posting.
    
    Args:
        last_id: ID of the last posted hadith.
        
    Returns:
        Dictionary with hadith data or None.
    """
    from bot.database.db import fetch_one
    
    result = await fetch_one(
        """
        SELECT id, collection, book_name, hadith_number, arabic_text,
               translation_en, translation_fr, narrator, grade, source, chapter
        FROM hadith
        WHERE id > ?
        ORDER BY id
        LIMIT 1
        """,
        (last_id,)
    )
    
    # If no more hadith, wrap around to beginning
    if not result:
        result = await fetch_one(
            """
            SELECT id, collection, book_name, hadith_number, arabic_text,
                   translation_en, translation_fr, narrator, grade, source, chapter
            FROM hadith
            ORDER BY id
            LIMIT 1
            """
        )
    
    return result


async def get_hadith_count() -> int:
    """Get total number of hadith in the database."""
    from bot.database.db import fetch_one
    
    result = await fetch_one("SELECT COUNT(*) as count FROM hadith")
    return result['count'] if result else 0


async def add_hadith(
    collection: str,
    arabic_text: str,
    grade: str,
    source: str,
    translation_en: str = None,
    translation_fr: str = None,
    narrator: str = None,
    book_name: str = None,
    hadith_number: str = None,
    chapter: str = None
) -> int:
    """Add a hadith to the database."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT INTO hadith (collection, arabic_text, grade, source,
                           translation_en, translation_fr, narrator,
                           book_name, hadith_number, chapter)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (collection, arabic_text, grade, source, translation_en, translation_fr,
         narrator, book_name, hadith_number, chapter)
    )
    await conn.commit()
    return cursor.lastrowid


# ============== Books Functions ==============

async def get_book_by_id(book_id: int) -> dict:
    """
    Get a book by ID.
    
    Args:
        book_id: Book ID.
        
    Returns:
        Dictionary with book data or None.
    """
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT id, title, author, category, language, description,
               telegram_file_id, file_size, file_type, download_count
        FROM books
        WHERE id = ? AND is_active = 1
        """,
        (book_id,)
    )


async def get_books_by_category(category: str) -> list:
    """
    Get all books in a category.
    
    Args:
        category: Book category.
        
    Returns:
        List of dictionaries with book data.
    """
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT id, title, author, category, language, description,
               telegram_file_id, file_size, file_type, download_count
        FROM books
        WHERE category = ? AND is_active = 1
        ORDER BY title
        """,
        (category,)
    )


async def get_all_categories() -> list:
    """
    Get all book categories with counts.
    
    Returns:
        List of dictionaries with category and count.
    """
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT category, COUNT(*) as count
        FROM books
        WHERE is_active = 1
        GROUP BY category
        ORDER BY category
        """
    )


async def add_book(
    title: str,
    author: str,
    category: str,
    telegram_file_id: str = None,
    description: str = None,
    file_size: int = None,
    file_name: str = None,
    file_type: str = 'pdf',
    language: str = 'ar'
) -> int:
    """Add a book to the database."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT INTO books (title, author, category, language,
                          telegram_file_id, description, file_size, file_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (title, author, category, language, telegram_file_id, description, file_size, file_type)
    )
    await conn.commit()
    return cursor.lastrowid


async def update_book_file_id(book_id: int, telegram_file_id: str) -> None:
    """Update a book's Telegram file ID."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        UPDATE books SET telegram_file_id = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (telegram_file_id, book_id)
    )
    await conn.commit()


async def increment_book_download(book_id: int) -> None:
    """Increment a book's download count."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        UPDATE books SET download_count = download_count + 1
        WHERE id = ?
        """,
        (book_id,)
    )
    await conn.commit()


async def delete_book(book_id: int) -> None:
    """
    Delete a book from the library.
    
    Args:
        book_id: ID of the book to delete.
    """
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        "DELETE FROM books WHERE id = ?",
        (book_id,)
    )
    await conn.commit()


async def search_books(query: str) -> list:
    """
    Search books by title or author.
    
    Args:
        query: Search query.
        
    Returns:
        List of matching books.
    """
    from bot.database.db import fetch_all
    
    search_pattern = f"%{query}%"
    return await fetch_all(
        """
        SELECT id, title, author, category, language, description,
               telegram_file_id, file_size, file_type, download_count
        FROM books
        WHERE is_active = 1 AND (title LIKE ? OR author LIKE ?)
        ORDER BY title
        LIMIT 20
        """,
        (search_pattern, search_pattern)
    )


# ============== Daily Content Tracking ==============

async def record_daily_content(content_type: str, content_id: int, date_str: str) -> None:
    """Record that content was posted on a specific day."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT OR REPLACE INTO daily_content (content_type, content_id, posted_date)
        VALUES (?, ?, ?)
        """,
        (content_type, content_id, date_str)
    )
    await conn.commit()


async def get_last_posted_content(content_type: str) -> dict:
    """Get the last posted content of a type."""
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT content_id, posted_date
        FROM daily_content
        WHERE content_type = ?
        ORDER BY posted_date DESC
        LIMIT 1
        """,
        (content_type,)
    )


async def get_daily_content_index() -> dict:
    """
    Get the current daily content posting indices.
    
    Returns:
        Dictionary with quran_index and hadith_index.
    """
    quran_index = await get_setting("last_quran_ayah_id", "0")
    hadith_index = await get_setting("last_hadith_id", "0")
    
    return {
        "quran_index": int(quran_index),
        "hadith_index": int(hadith_index)
    }


async def save_daily_content_index(quran_index: int = None, hadith_index: int = None) -> None:
    """
    Save the current daily content posting indices.
    
    Args:
        quran_index: Last posted Quran ayah ID.
        hadith_index: Last posted hadith ID.
    """
    if quran_index is not None:
        await set_setting("last_quran_ayah_id", str(quran_index))
    if hadith_index is not None:
        await set_setting("last_hadith_id", str(hadith_index))


# ============== Phase 4: Challenge Functions ==============

async def get_all_challenges(active_only: bool = True) -> list:
    """
    Get all available challenges.
    
    Args:
        active_only: Only return active challenges.
        
    Returns:
        List of challenge dictionaries.
    """
    from bot.database.db import fetch_all
    
    if active_only:
        return await fetch_all(
            """
            SELECT id, name_ar, name_en, description_ar, description_en,
                   category, target_type, default_target, unit_ar, unit_en
            FROM challenges
            WHERE is_active = 1
            ORDER BY category, name_en
            """
        )
    else:
        return await fetch_all(
            """
            SELECT id, name_ar, name_en, description_ar, description_en,
                   category, target_type, default_target, unit_ar, unit_en, is_active
            FROM challenges
            ORDER BY category, name_en
            """
        )


async def get_challenge_by_id(challenge_id: int) -> dict:
    """Get a challenge by ID."""
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT id, name_ar, name_en, description_ar, description_en,
               category, target_type, default_target, unit_ar, unit_en
        FROM challenges
        WHERE id = ? AND is_active = 1
        """,
        (challenge_id,)
    )


async def get_challenges_by_category(category: str) -> list:
    """Get all challenges in a category."""
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT id, name_ar, name_en, description_ar, description_en,
               category, target_type, default_target, unit_ar, unit_en
        FROM challenges
        WHERE category = ? AND is_active = 1
        ORDER BY name_en
        """,
        (category,)
    )


async def join_challenge(user_id: int, challenge_id: int, target: int = None) -> int:
    """
    Join a user to a challenge.
    
    Args:
        user_id: Telegram user ID.
        challenge_id: Challenge ID.
        target: Custom target (uses default if None).
        
    Returns:
        User challenge ID.
    """
    from bot.database.db import get_connection
    from datetime import date
    
    # Get default target if not specified
    if target is None:
        challenge = await get_challenge_by_id(challenge_id)
        if challenge:
            target = challenge.get("default_target", 1)
        else:
            target = 1
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT OR REPLACE INTO user_challenges 
        (user_id, challenge_id, target, start_date, is_active)
        VALUES (?, ?, ?, ?, 1)
        """,
        (user_id, challenge_id, target, date.today().isoformat())
    )
    await conn.commit()
    return cursor.lastrowid


async def leave_challenge(user_id: int, challenge_id: int) -> None:
    """Remove a user from a challenge."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        UPDATE user_challenges 
        SET is_active = 0
        WHERE user_id = ? AND challenge_id = ? AND is_active = 1
        """,
        (user_id, challenge_id)
    )
    await conn.commit()


async def get_user_active_challenges(user_id: int) -> list:
    """
    Get all active challenges for a user.
    
    Args:
        user_id: Telegram user ID.
        
    Returns:
        List of user challenge data with challenge details.
    """
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT uc.id as user_challenge_id, uc.target, uc.start_date,
               c.id as challenge_id, c.name_ar, c.name_en, 
               c.description_ar, c.description_en,
               c.category, c.target_type, c.unit_ar, c.unit_en
        FROM user_challenges uc
        JOIN challenges c ON uc.challenge_id = c.id
        WHERE uc.user_id = ? AND uc.is_active = 1 AND c.is_active = 1
        ORDER BY c.category, c.name_en
        """,
        (user_id,)
    )


async def is_user_in_challenge(user_id: int, challenge_id: int) -> bool:
    """Check if a user is enrolled in a challenge."""
    from bot.database.db import fetch_one
    
    result = await fetch_one(
        """
        SELECT id FROM user_challenges
        WHERE user_id = ? AND challenge_id = ? AND is_active = 1
        """,
        (user_id, challenge_id)
    )
    return result is not None


async def get_user_challenge(user_id: int, challenge_id: int) -> dict:
    """Get user's enrollment in a specific challenge."""
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT uc.id as user_challenge_id, uc.target, uc.start_date,
               c.id as challenge_id, c.name_ar, c.name_en, 
               c.category, c.target_type, c.unit_ar, c.unit_en
        FROM user_challenges uc
        JOIN challenges c ON uc.challenge_id = c.id
        WHERE uc.user_id = ? AND uc.challenge_id = ? AND uc.is_active = 1
        """,
        (user_id, challenge_id)
    )


async def record_progress(user_challenge_id: int, date_str: str, value: int) -> None:
    """
    Record progress for a user challenge on a specific date.
    
    Args:
        user_challenge_id: User challenge enrollment ID.
        date_str: Date in YYYY-MM-DD format.
        value: Completed value.
    """
    from bot.database.db import get_connection, fetch_one
    
    # Get the target for this challenge
    result = await fetch_one(
        "SELECT target FROM user_challenges WHERE id = ?",
        (user_challenge_id,)
    )
    target = result.get("target", 1) if result else 1
    is_completed = 1 if value >= target else 0
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT INTO user_challenge_progress 
        (user_challenge_id, date, completed_value, is_completed)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_challenge_id, date) DO UPDATE SET
            completed_value = excluded.completed_value,
            is_completed = excluded.is_completed,
            updated_at = CURRENT_TIMESTAMP
        """,
        (user_challenge_id, date_str, value, is_completed)
    )
    await conn.commit()


async def increment_progress(user_challenge_id: int, date_str: str, increment: int = 1) -> dict:
    """
    Increment progress for a user challenge.
    
    Returns:
        Dictionary with new value and completion status.
    """
    from bot.database.db import get_connection, fetch_one
    
    # Get current progress
    current = await fetch_one(
        """
        SELECT completed_value FROM user_challenge_progress
        WHERE user_challenge_id = ? AND date = ?
        """,
        (user_challenge_id, date_str)
    )
    
    current_value = current.get("completed_value", 0) if current else 0
    new_value = current_value + increment
    
    # Get the target
    result = await fetch_one(
        "SELECT target FROM user_challenges WHERE id = ?",
        (user_challenge_id,)
    )
    target = result.get("target", 1) if result else 1
    is_completed = new_value >= target
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT INTO user_challenge_progress 
        (user_challenge_id, date, completed_value, is_completed)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_challenge_id, date) DO UPDATE SET
            completed_value = excluded.completed_value,
            is_completed = excluded.is_completed,
            updated_at = CURRENT_TIMESTAMP
        """,
        (user_challenge_id, date_str, new_value, 1 if is_completed else 0)
    )
    await conn.commit()
    
    return {
        "value": new_value,
        "target": target,
        "is_completed": is_completed
    }


async def get_today_progress(user_challenge_id: int, date_str: str) -> dict:
    """Get progress for a specific date."""
    from bot.database.db import fetch_one
    
    result = await fetch_one(
        """
        SELECT completed_value, is_completed
        FROM user_challenge_progress
        WHERE user_challenge_id = ? AND date = ?
        """,
        (user_challenge_id, date_str)
    )
    
    if result:
        return result
    return {"completed_value": 0, "is_completed": 0}


async def get_user_streak(user_challenge_id: int) -> int:
    """
    Get current streak (consecutive days completed) for a user challenge.
    
    Returns:
        Number of consecutive days completed.
    """
    from bot.database.db import fetch_all
    from datetime import date, timedelta
    
    # Get all completed days
    results = await fetch_all(
        """
        SELECT date FROM user_challenge_progress
        WHERE user_challenge_id = ? AND is_completed = 1
        ORDER BY date DESC
        """,
        (user_challenge_id,)
    )
    
    if not results:
        return 0
    
    streak = 0
    today = date.today()
    check_date = today
    
    for row in results:
        row_date = date.fromisoformat(row["date"])
        if row_date == check_date:
            streak += 1
            check_date = check_date - timedelta(days=1)
        elif row_date == check_date - timedelta(days=1):
            # Allow for checking yesterday if today not completed
            check_date = row_date
            streak += 1
            check_date = check_date - timedelta(days=1)
        else:
            break
    
    return streak


async def get_user_stats(user_id: int) -> dict:
    """
    Get overall statistics for a user across all challenges.
    
    Returns:
        Dictionary with stats.
    """
    from bot.database.db import fetch_one
    
    # Get total challenges joined
    total = await fetch_one(
        "SELECT COUNT(*) as count FROM user_challenges WHERE user_id = ? AND is_active = 1",
        (user_id,)
    )
    
    # Get total days completed across all challenges
    completed = await fetch_one(
        """
        SELECT COUNT(*) as count FROM user_challenge_progress ucp
        JOIN user_challenges uc ON ucp.user_challenge_id = uc.id
        WHERE uc.user_id = ? AND ucp.is_completed = 1
        """,
        (user_id,)
    )
    
    return {
        "active_challenges": total.get("count", 0) if total else 0,
        "total_completed_days": completed.get("count", 0) if completed else 0
    }


# ============== Quran Search Function ==============

def normalize_arabic(text: str) -> str:
    """
    Normalize Arabic text by removing diacritics and normalizing letters.
    This helps with search matching.
    """
    import unicodedata
    import re
    
    # Normalize unicode
    text = unicodedata.normalize('NFKD', text)
    
    # Remove Arabic diacritics (tashkeel)
    arabic_diacritics = re.compile(r'[\u064B-\u065F\u0670\u06D6-\u06ED]')
    text = arabic_diacritics.sub('', text)
    
    # Normalize alef variations to plain alef
    text = re.sub(r'[إأآٱا]', 'ا', text)
    
    # Normalize teh marbuta to heh
    text = text.replace('ة', 'ه')
    
    # Normalize alef maksura to yeh
    text = text.replace('ى', 'ي')
    
    return text


async def search_quran(query: str, limit: int = 10) -> list:
    """
    Search Quran verses by keyword in Arabic or English.
    Uses normalized Arabic search for better matching.
    
    Args:
        query: Search keyword.
        limit: Maximum results to return.
        
    Returns:
        List of matching ayahs.
    """
    from bot.database.db import fetch_all
    
    # Normalize the query for Arabic search
    normalized_query = normalize_arabic(query)
    search_pattern = f"%{query}%"
    normalized_pattern = f"%{normalized_query}%"
    
    # First try exact match
    results = await fetch_all(
        """
        SELECT id, surah_number, ayah_number, surah_name_ar, surah_name_en,
               arabic_text, translation_en, juz_number
        FROM quran_ayahs
        WHERE arabic_text LIKE ? OR translation_en LIKE ?
        ORDER BY surah_number, ayah_number
        LIMIT ?
        """,
        (search_pattern, search_pattern, limit)
    )
    
    # If no results, try with broader search using GLOB or iterate
    if not results:
        # Get all ayahs and search with normalization (slower but accurate)
        all_ayahs = await fetch_all(
            """
            SELECT id, surah_number, ayah_number, surah_name_ar, surah_name_en,
                   arabic_text, translation_en, juz_number
            FROM quran_ayahs
            """
        )
        
        matched = []
        for ayah in all_ayahs:
            arabic_normalized = normalize_arabic(ayah['arabic_text'])
            if normalized_query in arabic_normalized:
                matched.append(ayah)
                if len(matched) >= limit:
                    break
            elif query.lower() in (ayah.get('translation_en') or '').lower():
                matched.append(ayah)
                if len(matched) >= limit:
                    break
        
        results = matched
    
    return results


# ============== Favorites Functions ==============

async def add_favorite_ayah(user_id: int, surah: int, ayah: int) -> bool:
    """
    Add an ayah to user's favorites.
    
    Args:
        user_id: Telegram user ID.
        surah: Surah number.
        ayah: Ayah number.
        
    Returns:
        True if added, False if already exists.
    """
    from bot.database.db import get_connection, fetch_one
    
    # Check if already exists
    existing = await fetch_one(
        """
        SELECT id FROM user_favorites
        WHERE user_id = ? AND surah_number = ? AND ayah_number = ?
        """,
        (user_id, surah, ayah)
    )
    
    if existing:
        return False
    
    conn = await get_connection()
    await conn.execute(
        """
        INSERT INTO user_favorites (user_id, surah_number, ayah_number)
        VALUES (?, ?, ?)
        """,
        (user_id, surah, ayah)
    )
    await conn.commit()
    return True


async def remove_favorite_ayah(user_id: int, surah: int, ayah: int) -> bool:
    """
    Remove an ayah from user's favorites.
    
    Returns:
        True if removed, False if not found.
    """
    from bot.database.db import get_connection, fetch_one
    
    existing = await fetch_one(
        """
        SELECT id FROM user_favorites
        WHERE user_id = ? AND surah_number = ? AND ayah_number = ?
        """,
        (user_id, surah, ayah)
    )
    
    if not existing:
        return False
    
    conn = await get_connection()
    await conn.execute(
        """
        DELETE FROM user_favorites
        WHERE user_id = ? AND surah_number = ? AND ayah_number = ?
        """,
        (user_id, surah, ayah)
    )
    await conn.commit()
    return True


async def get_user_favorites(user_id: int, limit: int = 50) -> list:
    """
    Get user's favorite ayahs.
    
    Returns:
        List of favorite ayahs with full verse data.
    """
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT q.id, q.surah_number, q.ayah_number, q.surah_name_ar, q.surah_name_en,
               q.arabic_text, q.translation_en, uf.created_at as saved_at
        FROM user_favorites uf
        JOIN quran_ayahs q ON uf.surah_number = q.surah_number AND uf.ayah_number = q.ayah_number
        WHERE uf.user_id = ?
        ORDER BY uf.created_at DESC
        LIMIT ?
        """,
        (user_id, limit)
    )


async def is_favorite(user_id: int, surah: int, ayah: int) -> bool:
    """Check if an ayah is in user's favorites."""
    from bot.database.db import fetch_one
    
    result = await fetch_one(
        """
        SELECT id FROM user_favorites
        WHERE user_id = ? AND surah_number = ? AND ayah_number = ?
        """,
        (user_id, surah, ayah)
    )
    return result is not None


async def get_favorites_count(user_id: int) -> int:
    """Get the count of user's favorite ayahs."""
    from bot.database.db import fetch_one
    
    result = await fetch_one(
        "SELECT COUNT(*) as count FROM user_favorites WHERE user_id = ?",
        (user_id,)
    )
    return result.get("count", 0) if result else 0


# ============== Tafsir API Functions ==============

async def save_tafsir_from_api(
    surah: int,
    ayah: int,
    tafsir_text: str,
    source: str = "Ibn Kathir",
    tafsir_id: int = 1,
    language: str = "ar"
) -> int:
    """
    Save tafsir fetched from API to database.
    
    Args:
        surah: Surah number.
        ayah: Ayah number.
        tafsir_text: Tafsir text.
        source: Tafsir source name.
        tafsir_id: Tafsir source ID (1=Ibn Kathir, 2=Tabari, 3=Qurtubi).
        language: Language code.
        
    Returns:
        Tafsir ID.
    """
    from bot.database.db import get_connection, fetch_one
    
    # Get the ayah_id
    ayah_data = await fetch_one(
        "SELECT id FROM quran_ayahs WHERE surah_number = ? AND ayah_number = ?",
        (surah, ayah)
    )
    
    ayah_id = ayah_data.get("id") if ayah_data else 0
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT OR REPLACE INTO tafsir (ayah_id, surah_number, ayah_number, tafsir_text, source, tafsir_id, language)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (ayah_id, surah, ayah, tafsir_text, source, tafsir_id, language)
    )
    await conn.commit()
    return cursor.lastrowid


# ============== Group Functions ==============

async def add_or_update_group(
    chat_id: int,
    title: str = None,
    latitude: float = None,
    longitude: float = None,
    city: str = None,
    country: str = None,
    timezone: str = "Africa/Algiers",
    prayer_method: str = "MWL"
) -> int:
    """
    Add or update a group in the database.
    
    Args:
        chat_id: Telegram chat ID.
        title: Group title.
        latitude: Location latitude.
        longitude: Location longitude.
        city: City name.
        country: Country name.
        timezone: Timezone string.
        prayer_method: Prayer calculation method.
        
    Returns:
        Group ID.
    """
    from bot.database.db import get_connection
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT INTO bot_groups (chat_id, title, latitude, longitude, city, country, timezone, prayer_method)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(chat_id) DO UPDATE SET
            title = COALESCE(excluded.title, bot_groups.title),
            latitude = COALESCE(excluded.latitude, bot_groups.latitude),
            longitude = COALESCE(excluded.longitude, bot_groups.longitude),
            city = COALESCE(excluded.city, bot_groups.city),
            country = COALESCE(excluded.country, bot_groups.country),
            timezone = COALESCE(excluded.timezone, bot_groups.timezone),
            prayer_method = COALESCE(excluded.prayer_method, bot_groups.prayer_method),
            updated_at = CURRENT_TIMESTAMP
        """,
        (chat_id, title, latitude, longitude, city, country, timezone, prayer_method)
    )
    await conn.commit()
    return cursor.lastrowid


async def get_group(chat_id: int) -> dict:
    """Get group settings by chat ID."""
    from bot.database.db import fetch_one
    
    return await fetch_one(
        "SELECT * FROM bot_groups WHERE chat_id = ?",
        (chat_id,)
    )


async def get_all_active_groups() -> list:
    """Get all active groups."""
    from bot.database.db import fetch_all
    
    return await fetch_all(
        "SELECT * FROM bot_groups WHERE is_active = 1"
    )


async def update_group_settings(
    chat_id: int,
    prayers_enabled: bool = None,
    quran_enabled: bool = None,
    hadith_enabled: bool = None,
    adhkar_enabled: bool = None,
    jumuah_enabled: bool = None
) -> None:
    """Update group notification settings."""
    from bot.database.db import get_connection
    
    updates = []
    params = []
    
    if prayers_enabled is not None:
        updates.append("prayers_enabled = ?")
        params.append(1 if prayers_enabled else 0)
    if quran_enabled is not None:
        updates.append("quran_enabled = ?")
        params.append(1 if quran_enabled else 0)
    if hadith_enabled is not None:
        updates.append("hadith_enabled = ?")
        params.append(1 if hadith_enabled else 0)
    if adhkar_enabled is not None:
        updates.append("adhkar_enabled = ?")
        params.append(1 if adhkar_enabled else 0)
    if jumuah_enabled is not None:
        updates.append("jumuah_enabled = ?")
        params.append(1 if jumuah_enabled else 0)
    
    if not updates:
        return
    
    updates.append("updated_at = CURRENT_TIMESTAMP")
    params.append(chat_id)
    
    conn = await get_connection()
    await conn.execute(
        f"UPDATE bot_groups SET {', '.join(updates)} WHERE chat_id = ?",
        tuple(params)
    )
    await conn.commit()


async def update_group_location(
    chat_id: int,
    latitude: float,
    longitude: float,
    city: str = None,
    country: str = None,
    timezone: str = None
) -> None:
    """Update group location."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        """
        UPDATE bot_groups 
        SET latitude = ?, longitude = ?, city = ?, country = ?, 
            timezone = COALESCE(?, timezone), updated_at = CURRENT_TIMESTAMP
        WHERE chat_id = ?
        """,
        (latitude, longitude, city, country, timezone, chat_id)
    )
    await conn.commit()


async def deactivate_group(chat_id: int) -> None:
    """Mark a group as inactive."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    await conn.execute(
        "UPDATE bot_groups SET is_active = 0, updated_at = CURRENT_TIMESTAMP WHERE chat_id = ?",
        (chat_id,)
    )
    await conn.commit()


# ============== User Settings Functions ==============

async def get_user_settings(user_id: int) -> dict:
    """Get user settings."""
    from bot.database.db import fetch_one
    
    return await fetch_one(
        "SELECT * FROM user_settings WHERE user_id = ?",
        (user_id,)
    )


async def create_or_update_user_settings(
    user_id: int,
    latitude: float = None,
    longitude: float = None,
    city: str = None,
    country: str = None,
    timezone: str = None,
    prayer_method: str = None,
    notifications_enabled: bool = None
) -> int:
    """Create or update user settings."""
    from bot.database.db import get_connection
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT INTO user_settings (user_id, latitude, longitude, city, country, timezone, prayer_method, notifications_enabled)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            latitude = COALESCE(excluded.latitude, user_settings.latitude),
            longitude = COALESCE(excluded.longitude, user_settings.longitude),
            city = COALESCE(excluded.city, user_settings.city),
            country = COALESCE(excluded.country, user_settings.country),
            timezone = COALESCE(excluded.timezone, user_settings.timezone),
            prayer_method = COALESCE(excluded.prayer_method, user_settings.prayer_method),
            notifications_enabled = COALESCE(excluded.notifications_enabled, user_settings.notifications_enabled),
            updated_at = CURRENT_TIMESTAMP
        """,
        (user_id, latitude, longitude, city, country, timezone, prayer_method, 
         1 if notifications_enabled else (0 if notifications_enabled is not None else None))
    )
    await conn.commit()
    return cursor.lastrowid


async def update_user_notification_settings(
    user_id: int,
    notifications_enabled: bool = None,
    prayer_notifications: bool = None,
    quran_notifications: bool = None,
    hadith_notifications: bool = None,
    adhkar_notifications: bool = None,
    jumuah_notifications: bool = None
) -> None:
    """Update user notification preferences."""
    from bot.database.db import get_connection
    
    updates = []
    params = []
    
    if notifications_enabled is not None:
        updates.append("notifications_enabled = ?")
        params.append(1 if notifications_enabled else 0)
    if prayer_notifications is not None:
        updates.append("prayer_notifications = ?")
        params.append(1 if prayer_notifications else 0)
    if quran_notifications is not None:
        updates.append("quran_notifications = ?")
        params.append(1 if quran_notifications else 0)
    if hadith_notifications is not None:
        updates.append("hadith_notifications = ?")
        params.append(1 if hadith_notifications else 0)
    if adhkar_notifications is not None:
        updates.append("adhkar_notifications = ?")
        params.append(1 if adhkar_notifications else 0)
    if jumuah_notifications is not None:
        updates.append("jumuah_notifications = ?")
        params.append(1 if jumuah_notifications else 0)
    
    if not updates:
        return
    
    updates.append("updated_at = CURRENT_TIMESTAMP")
    params.append(user_id)
    
    conn = await get_connection()
    await conn.execute(
        f"UPDATE user_settings SET {', '.join(updates)} WHERE user_id = ?",
        tuple(params)
    )
    await conn.commit()


async def get_users_with_notifications_enabled() -> list:
    """Get all users who have notifications enabled."""
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT us.*, u.telegram_id, u.first_name, u.username
        FROM user_settings us
        JOIN users u ON us.user_id = u.telegram_id
        WHERE us.notifications_enabled = 1
        AND us.latitude IS NOT NULL AND us.longitude IS NOT NULL
        """
    )


async def get_users_for_prayer_notification() -> list:
    """Get users who want prayer notifications."""
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT us.*, u.telegram_id, u.first_name
        FROM user_settings us
        JOIN users u ON us.user_id = u.telegram_id
        WHERE us.notifications_enabled = 1 
        AND us.prayer_notifications = 1
        AND us.latitude IS NOT NULL AND us.longitude IS NOT NULL
        """
    )


# ============== Prayer Times Cache Functions ==============

async def cache_prayer_times(
    date_str: str,
    latitude: float,
    longitude: float,
    timings: dict,
    method: str,
    timezone: str,
    hijri_date: str = None,
    hijri_month: str = None,
    hijri_year: str = None
) -> int:
    """
    Cache prayer times from API.
    
    Args:
        date_str: Date in YYYY-MM-DD format.
        latitude: Location latitude.
        longitude: Location longitude.
        timings: Dictionary with prayer times.
        method: Calculation method.
        timezone: Timezone string.
        hijri_date: Hijri date.
        hijri_month: Hijri month name.
        hijri_year: Hijri year.
    """
    from bot.database.db import get_connection
    
    conn = await get_connection()
    cursor = await conn.execute(
        """
        INSERT OR REPLACE INTO prayer_times_cache 
        (date, latitude, longitude, fajr, sunrise, dhuhr, asr, maghrib, isha, 
         imsak, midnight, firstthird, lastthird, method, timezone, 
         hijri_date, hijri_month, hijri_year)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            date_str, latitude, longitude,
            timings.get('Fajr', ''), timings.get('Sunrise', ''),
            timings.get('Dhuhr', ''), timings.get('Asr', ''),
            timings.get('Maghrib', ''), timings.get('Isha', ''),
            timings.get('Imsak', ''), timings.get('Midnight', ''),
            timings.get('Firstthird', ''), timings.get('Lastthird', ''),
            method, timezone, hijri_date, hijri_month, hijri_year
        )
    )
    await conn.commit()
    return cursor.lastrowid


async def get_cached_prayer_times_new(
    date_str: str,
    latitude: float,
    longitude: float,
    method: str = None
) -> dict:
    """
    Get cached prayer times for a location.
    
    Args:
        date_str: Date in YYYY-MM-DD format.
        latitude: Location latitude (rounded to 2 decimals for caching).
        longitude: Location longitude (rounded to 2 decimals for caching).
        method: Optional calculation method filter.
    """
    from bot.database.db import fetch_one
    
    # Check for None values
    if latitude is None or longitude is None:
        return None
    
    # Round coordinates for cache lookup
    lat_rounded = round(latitude, 2)
    lon_rounded = round(longitude, 2)
    
    if method:
        return await fetch_one(
            """
            SELECT * FROM prayer_times_cache
            WHERE date = ? AND ABS(latitude - ?) < 0.01 AND ABS(longitude - ?) < 0.01 AND method = ?
            """,
            (date_str, lat_rounded, lon_rounded, method)
        )
    else:
        return await fetch_one(
            """
            SELECT * FROM prayer_times_cache
            WHERE date = ? AND ABS(latitude - ?) < 0.01 AND ABS(longitude - ?) < 0.01
            """,
            (date_str, lat_rounded, lon_rounded)
        )


# ============== Surah Lookup Functions ==============

async def get_surah_by_number(surah_number: int) -> dict:
    """
    Get surah information by surah number.
    
    Args:
        surah_number: The surah number (1-114).
        
    Returns:
        Dictionary with surah info or None.
    """
    from bot.database.db import fetch_one
    
    return await fetch_one(
        """
        SELECT DISTINCT surah_number, surah_name_ar, surah_name_en
        FROM quran_ayahs
        WHERE surah_number = ?
        LIMIT 1
        """,
        (surah_number,)
    )


async def search_surah_by_name(name: str) -> list:
    """
    Search for surah by Arabic or English name.
    
    Args:
        name: The surah name to search for.
        
    Returns:
        List of matching surahs.
    """
    from bot.database.db import fetch_all
    
    search_pattern = f"%{name}%"
    return await fetch_all(
        """
        SELECT DISTINCT surah_number, surah_name_ar, surah_name_en
        FROM quran_ayahs
        WHERE surah_name_ar LIKE ? OR surah_name_en LIKE ?
        ORDER BY surah_number
        """,
        (search_pattern, search_pattern)
    )


async def get_all_surahs() -> list:
    """
    Get all 114 surahs with their names.
    
    Returns:
        List of all surahs.
    """
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT DISTINCT surah_number, surah_name_ar, surah_name_en
        FROM quran_ayahs
        ORDER BY surah_number
        """
    )


# ============== Broadcast Functions ==============

async def get_all_users_for_broadcast() -> list:
    """
    Get all registered users for broadcast messages.
    
    Returns:
        List of all user telegram_ids.
    """
    from bot.database.db import fetch_all
    
    return await fetch_all(
        """
        SELECT telegram_id, first_name, username
        FROM users
        """
    )
