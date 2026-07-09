# Islamic Telegram Community Automation Bot

A Telegram bot for Muslim communities that automates prayer times, Quran/Hadith delivery, adhkar, digital library, and habit tracking. Features bilingual Arabic/English support and works for any country or city with configurable location.

## Features

### Phase 1: Prayer Times
- Telegram bot setup with aiogram
- Configuration loading from environment variables
- Prayer time calculation via MuslimSalat + AlAdhan APIs
- Daily prayer reminder scheduling with APScheduler
- Africa/Algiers timezone support
- Configurable prayer calculation methods
- Bilingual Arabic/English interface

### Phase 2: Quran and Hadith
- Daily Quran verse posting (configurable time)
- Verse lookup by surah:ayah (e.g., `/ayah 2:255`)
- Surah lookup by number or name
- Random verse and keyword search
- Tafsir (exegesis) on-demand via inline buttons (Ibn Kathir, Tabari, Qurtubi, Baghawi)
- Favorite verses with save/remove
- Daily Hadith posting (evening, configurable)
- Only Sahih/Hasan grade hadith
- Sequential content delivery

### Phase 3: Digital Library
- Button-based book navigation
- 6 Categories: Aqidah, Fiqh, Hadith, Seerah, Tafsir, General
- Book details and download via Telegram file_id
- Download tracking
- Search functionality

### Phase 4: Challenges and Tracking
- Opt-in personal challenges
- Worship challenges (Quran reading, adhkar, prayers)
- Physical challenges (exercise, walking)
- Daily progress tracking
- Streak calculation
- Private tracking (no public leaderboards)
- Encouragement messages

### Phase 5: Adhkar and Automation
- Automatic morning/evening adhkar posting
- Jumuah reminder
- Multi-group support
- User notification preferences
- Location-based custom prayer times

## Requirements

- Python 3.11+
- Linux VPS (for production)
- Telegram Bot Token (from @BotFather)

## Installation

1. Clone or copy the project to your server:
```bash
cd /opt
git clone <repository-url> islamic_telegram_bot
cd islamic_telegram_bot
```

2. Create a virtual environment:
```bash
python3.11 -m venv venv
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create configuration file:
```bash
cp .env.example .env
nano .env
```

5. Configure your `.env` file:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
GROUP_CHAT_ID=-1001234567890
ADMIN_IDS=123456789,987654321
TIMEZONE=Africa/Algiers
PRAYER_METHOD=MWL
DATABASE_URL=sqlite:///data/bot.db
LATITUDE=36.7538
LONGITUDE=3.0588
```

## Commands

### User Commands

| Command | Description (EN) | Description (AR) |
|---------|------------------|------------------|
| `/start` | Welcome message | رسالة الترحيب |
| `/help` | Show help | عرض المساعدة |
| `/lang` | Change language | تغيير اللغة |
| `/prayers` | Today's prayer times | مواقيت الصلاة |
| `/nextprayer` | Next prayer time | الصلاة القادمة |
| `/quran` | Verse of the day | آية اليوم |
| `/ayah [surah:verse]` | Lookup verse | البحث عن آية |
| `/surah [number/name]` | Lookup surah | البحث عن سورة |
| `/randomayah` | Random verse | آية عشوائية |
| `/searchquran [keyword]` | Search Quran | البحث في القرآن |
| `/favorite [surah:verse]` | Add to favorites | إضافة للمفضلة |
| `/myfavorites` | View favorites | المفضلة |
| `/hadith` | Hadith of the day | حديث اليوم |
| `/randomhadith` | Random hadith | حديث عشوائي |
| `/library` | Browse books | تصفح المكتبة |
| `/searchbook [query]` | Search books | البحث عن كتاب |
| `/challenges` | Browse challenges | استعراض التحديات |
| `/myprogress` | View my progress | عرض تقدمي |
| `/mystats` | View my statistics | إحصائياتي |
| `/setlocation` | Set your location | تعيين الموقع |
| `/notifications` | Manage notifications | إدارة الإشعارات |
| `/mysettings` | View settings | إعداداتي |
| `/feedback [msg]` | Send feedback | إرسال ملاحظات |

### Admin Commands

| Command | Description |
|---------|-------------|
| `/admin` | Show admin help |
| `/status` | Bot and scheduler status |
| `/getconfig` | View configuration |
| `/testprayer` | Send test prayer reminder |
| `/recalculate` | Recalculate prayer times |
| `/pauseprayers` | Pause prayer reminders |
| `/resumeprayers` | Resume prayer reminders |
| `/testquran` | Send test Quran verse |
| `/testhadith` | Send test Hadith |
| `/testadhkar` | Send test Adhkar |
| `/pausequran` | Pause Quran posting |
| `/resumequran` | Resume Quran posting |
| `/pausehadith` | Pause Hadith posting |
| `/resumehadith` | Resume Hadith posting |
| `/uploadbook` | Upload a book (send PDF then /savebook) |
| `/savebook` | Save book metadata (reply to PDF) |
| `/managebooks` | Manage/delete books |
| `/loadsample` | Load sample data |
| `/contentstats` | View content statistics |
| `/broadcast [msg]` | Broadcast to all users |

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather | Required |
| `GROUP_CHAT_ID` | Target group chat ID | Required |
| `ADMIN_IDS` | Comma-separated admin user IDs | Required |
| `TIMEZONE` | Timezone for prayer calculations | `Africa/Algiers` |
| `PRAYER_METHOD` | Prayer calculation method | `MWL` |
| `DATABASE_URL` | SQLite database path | `sqlite:///data/bot.db` |
| `LATITUDE` | Location latitude | `36.7538` (Algiers) |
| `LONGITUDE` | Location longitude | `3.0588` (Algiers) |
| `LOG_LEVEL` | Logging level | `INFO` |
| `MUSLIM_SALAT_API` | MuslimSalat API key | Optional |
| `HADITH_API_KEY` | Hadith API key | Optional |

### Prayer Calculation Methods

- `MWL` - Muslim World League
- `ISNA` - Islamic Society of North America
- `Egypt` - Egyptian General Authority of Survey
- `Makkah` - Umm al-Qura University, Makkah
- `Karachi` - University of Islamic Sciences, Karachi
- `Tehran` - Institute of Geophysics, University of Tehran
- `Jafari` - Shia Ithna Ashari (Jafari)
- `Algeria` - Algerian Ministry of Religious Affairs

## Running the Bot

### Development
```bash
python -m bot.main
```

### Load Sample Data (First Run)
```bash
# From within the bot using admin command:
/loadsample
```

### Reset Database
To clear all user data and start fresh while keeping Quran, Hadith, Tafsir, and challenges:

```bash
python scripts/reset_db.py
```

This removes users, settings, progress, favorites, groups, books, logs, and cached prayer times.

### Production (Systemd)

1. Create systemd service file:
```bash
sudo nano /etc/systemd/system/islamic-bot.service
```

2. Add the following content:
```ini
[Unit]
Description=Islamic Telegram Bot
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/islamic_telegram_bot
Environment=PATH=/opt/islamic_telegram_bot/venv/bin
ExecStart=/opt/islamic_telegram_bot/venv/bin/python -m bot.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

3. Enable and start the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable islamic-bot
sudo systemctl start islamic-bot
```

4. Check status:
```bash
sudo systemctl status islamic-bot
journalctl -u islamic-bot -f
```

## Project Structure

```
islamic_telegram_bot/
├── bot/
│   ├── __init__.py
│   ├── main.py              # Entry point
│   ├── config.py            # Configuration loader
│   ├── dispatcher.py        # Bot dispatcher setup
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── admin.py         # Admin commands
│   │   ├── prayers.py       # Prayer commands
│   │   ├── quran.py         # Quran commands
│   │   ├── hadith.py        # Hadith commands
│   │   ├── library.py       # Library commands
│   │   ├── challenges.py    # Challenge commands
│   │   └── settings.py      # User settings
│   ├── services/
│   │   ├── __init__.py
│   │   ├── aladhan_api.py   # Prayer times API
│   │   ├── scheduler_enhanced.py # APScheduler service
│   │   └── content_loader.py # Data import service
│   ├── database/
│   │   ├── __init__.py
│   │   ├── db.py            # Database connection
│   │   └── models.py        # Database models
│   └── utils/
│       ├── __init__.py
│       ├── formatting.py    # Message formatting
│       ├── localization.py  # Bilingual messages
│       ├── timezone.py      # Timezone utilities
│       └── validation.py    # Input validation
├── data/                    # Data files and SQLite DB
├── logs/                    # Log files
├── scripts/                 # Utility scripts
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── start.sh
└── README.md
```

## Database Tables

| Table | Purpose |
|-------|---------|
| `users` | User info and language preference |
| `prayer_times` | Legacy cached prayer times |
| `prayer_times_cache` | Current cached prayer times with Hijri |
| `settings` | Bot configuration and feature toggles |
| `quran_ayahs` | Quran verses with translations |
| `tafsir` | Quran exegesis (multiple sources) |
| `hadith` | Hadith collection |
| `books` | Library book metadata |
| `user_favorites` | User favorite Quran verses |
| `challenges` | Available challenge definitions |
| `user_challenges` | User challenge enrollments |
| `user_challenge_progress` | Daily progress per challenge |
| `user_settings` | User location and notification prefs |
| `bot_groups` | Multi-group registration |
| `daily_content` | Content posting tracker |
| `admin_log` | Admin action audit log |
| `feedback` | User feedback messages |

## Logs

Logs are stored in the `logs/` directory:
- `bot.log` - General bot logs
- `scheduler.log` - Scheduler-specific logs

## License

Private use only. Not for redistribution.

## Phase Roadmap

- [x] Phase 1: Bot setup + Prayer reminders
- [x] Phase 2: Qur'an and Hadith delivery
- [x] Phase 3: Digital library
- [x] Phase 4: Challenges and tracking
- [x] Phase 5: Adhkar, Jumuah, multi-group, user settings

---

May Allah bless you | بارك الله فيكم
