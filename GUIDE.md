# Complete Setup and Testing Guide

This guide walks you through setting up, populating data, and testing every feature of the Islamic Telegram Bot.

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Initial Setup](#2-initial-setup)
3. [Getting Your Bot Token](#3-getting-your-bot-token)
4. [Getting Your Chat IDs](#4-getting-your-chat-ids)
5. [Data Population](#5-data-population)
6. [Running the Bot](#6-running-the-bot)
7. [Testing All Features](#7-testing-all-features)
8. [Manual Tasks Checklist](#8-manual-tasks-checklist)
9. [Troubleshooting](#9-troubleshooting)
10. [Production Deployment](#10-production-deployment)

---

## 1. Prerequisites

### Software Required
```bash
# Check Python version (need 3.11+)
python --version

# On Windows
python -m pip install --upgrade pip

# On Linux
python3.11 -m pip install --upgrade pip
```

### Create Project Directory Structure
```bash
# These should already exist, but verify:
mkdir -p data
mkdir -p logs
mkdir -p data/quran
mkdir -p data/hadith
mkdir -p data/books
```

---

## 2. Initial Setup

### Step 1: Create Virtual Environment

**Windows:**
```powershell
cd C:\path\to\islamic_telegram_bot
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux:**
```bash
cd /opt/islamic_telegram_bot
python3.11 -m venv venv
source venv/bin/activate
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Create .env File
```bash
# Copy the example file
cp .env.example .env

# Edit the file (use notepad, nano, or any editor)
```

### Step 4: Configure .env
Edit `.env` with your values:
```env
# REQUIRED - Get from @BotFather
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

# REQUIRED - Your group chat ID (negative number for groups)
GROUP_CHAT_ID=-1001234567890

# REQUIRED - Your Telegram user ID (get from @userinfobot)
ADMIN_IDS=123456789

# Location settings for Algeria
TIMEZONE=Africa/Algiers
LATITUDE=36.7538
LONGITUDE=3.0588

# Prayer calculation method
PRAYER_METHOD=MWL

# Database
DATABASE_URL=sqlite:///data/bot.db

# Logging
LOG_LEVEL=INFO
```

---

## 3. Getting Your Bot Token

### Step-by-Step:

1. **Open Telegram** and search for `@BotFather`

2. **Start a chat** and send `/newbot`

3. **Choose a name** for your bot (e.g., "Islamic Community Bot")

4. **Choose a username** (must end in `bot`, e.g., `AlgeriaIslamicBot`)

5. **Copy the token** BotFather gives you - it looks like:
   ```
   1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
   ```

6. **Paste it** in your `.env` file as `TELEGRAM_BOT_TOKEN`

### Optional Bot Settings (in BotFather):

Send these commands to @BotFather:
```
/setdescription - Set bot description
/setabouttext - Set about text
/setuserpic - Set bot profile picture
/setcommands - Set command menu
```

For `/setcommands`, paste:
```
start - بدء / Start
help - مساعدة / Help
lang - تغيير اللغة / Change language
prayers - مواقيت الصلاة / Prayer times
nextprayer - الصلاة القادمة / Next prayer
quran - آية اليوم / Verse of the day
ayah - البحث عن آية / Lookup verse
hadith - حديث اليوم / Hadith of the day
library - المكتبة / Library
searchbook - البحث عن كتاب / Search books
challenges - التحديات / Challenges
myprogress - تقدمي / My progress
mystats - إحصائياتي / My statistics
```

---

## 4. Getting Your Chat IDs

### Get Your User ID (for ADMIN_IDS):

1. Search for `@userinfobot` on Telegram
2. Start the bot and send any message
3. It will reply with your User ID
4. Add this to `ADMIN_IDS` in `.env`

### Get Group Chat ID (for GROUP_CHAT_ID):

**Method 1: Using @RawDataBot**
1. Add `@RawDataBot` to your group
2. It will show the chat ID (negative number like `-1001234567890`)
3. Remove the bot after getting the ID

**Method 2: Using Web Telegram**
1. Open https://web.telegram.org
2. Open your group
3. Look at the URL: `https://web.telegram.org/k/#-1001234567890`
4. The number after `#` is your chat ID

**Important:** Group IDs start with `-100` for supergroups.

### Add Bot to Group:
1. Open your Telegram group
2. Click group name → Add members
3. Search for your bot's username
4. Add it to the group
5. **Make the bot an admin** (required for posting)

---

## 5. Data Population

### Option A: Use Sample Data (Quick Start)

The bot includes sample data for testing. After starting the bot:

1. Send `/loadsample` to the bot (admin only)
2. This loads:
   - 7 sample Quran verses
   - 5 sample Hadith
   - 5 sample books
   - 8 default challenges (auto-loaded)

### Option B: Import Real Data (Production)

#### Quran Data Sources:

**Option 1: Use the Fetch Script (Recommended)**

Run the included script to fetch all 6,236 verses from alquran.cloud API:

```bash
# Make sure bot is stopped first (Ctrl+C)
python scripts/fetch_quran.py
```

This will:
- Fetch Arabic text (quran-uthmani edition)
- Fetch English translation (Muhammad Asad)
- Populate your database with all verses
- Takes about 2-3 minutes

**Option 2: Manual JSON Import**

Free APIs and Datasets:
- https://alquran.cloud/api - Free Quran API
- https://quran.com/api - Quran.com API
- https://github.com/semarketir/quranjson - JSON dataset

**Download and format as JSON:**
```json
[
  {
    "surah_number": 1,
    "ayah_number": 1,
    "surah_name_ar": "الفاتحة",
    "surah_name_en": "Al-Fatiha",
    "arabic_text": "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
    "translation_en": "In the name of Allah, the Entirely Merciful...",
    "juz_number": 1
  }
]
```

Save to `data/quran/quran.json`

#### Hadith Data Sources:

**Free Datasets:**
- https://github.com/A7medAbdien/hadith-json - Hadith JSON
- https://sunnah.com/api - Sunnah.com API
- https://github.com/abdalrahman-ahmed/hadith-api

**Format as JSON:**
```json
[
  {
    "collection": "Bukhari",
    "book_name": "Book of Revelation",
    "hadith_number": "1",
    "arabic_text": "إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ...",
    "translation_en": "Actions are judged by intentions...",
    "narrator": "Umar ibn Al-Khattab",
    "grade": "Sahih",
    "source": "Sahih al-Bukhari"
  }
]
```

Save to `data/hadith/hadith.json`

#### Loading Custom Data:

Create a Python script `scripts/load_data.py`:
```python
import asyncio
import json
from bot.database.db import init_database
from bot.database import models as db

async def load_quran():
    with open('data/quran/quran.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    for verse in data:
        await db.add_quran_ayah(
            surah_number=verse['surah_number'],
            ayah_number=verse['ayah_number'],
            surah_name_ar=verse['surah_name_ar'],
            surah_name_en=verse['surah_name_en'],
            arabic_text=verse['arabic_text'],
            translation_en=verse.get('translation_en'),
            juz_number=verse.get('juz_number')
        )
    print(f"Loaded {len(data)} verses")

async def load_hadith():
    with open('data/hadith/hadith.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    count = 0
    for h in data:
        if h.get('grade', '').lower() in ['sahih', 'hasan']:
            await db.add_hadith(
                collection=h['collection'],
                arabic_text=h['arabic_text'],
                grade=h['grade'],
                source=h['source'],
                translation_en=h.get('translation_en'),
                narrator=h.get('narrator'),
                hadith_number=h.get('hadith_number')
            )
            count += 1
    print(f"Loaded {count} hadith")

async def main():
    await init_database('data/bot.db')
    await load_quran()
    await load_hadith()

asyncio.run(main())
```

Run it:
```bash
python scripts/load_data.py
```

#### Books (Manual Upload Required):

Books require manual uploading because Telegram needs file_id:

1. Start the bot
2. Send PDF files to the bot privately
3. Bot will save the file_id
4. Or manually add book metadata via database

---

## 6. Running the Bot

### Development Mode:
```bash
# Activate virtual environment first
# Windows:
.\venv\Scripts\Activate.ps1

# Linux:
source venv/bin/activate

# Run the bot
python -m bot.main
```

### Expected Output:
```
2026-01-07 12:00:00 INFO - Loading configuration...
2026-01-07 12:00:00 INFO - Configuration loaded successfully
2026-01-07 12:00:00 INFO - Initializing database...
2026-01-07 12:00:00 INFO - Database initialized
2026-01-07 12:00:00 INFO - Starting scheduler...
2026-01-07 12:00:00 INFO - Scheduled daily recalculation at 00:05
2026-01-07 12:00:00 INFO - Scheduled daily Quran at 08:00
2026-01-07 12:00:00 INFO - Scheduled daily Hadith at 20:00
2026-01-07 12:00:00 INFO - Bot started successfully
```

### Stop the Bot:
Press `Ctrl+C`

---

## 7. Testing All Features

### Test Sequence (Do This In Order):

#### 7.1 Basic Bot Test
```
1. Send /start to the bot
   Expected: Welcome message in Arabic

2. Send /help
   Expected: Command list

3. Send /lang
   Expected: Language selection buttons
   Click "English" to switch
```

#### 7.2 Prayer Times Test
```
4. Send /prayers
   Expected: Today's 5 prayer times + sunrise

5. Send /nextprayer
   Expected: Next prayer name, time, and countdown
```

#### 7.3 Admin Functions Test
```
6. Send /admin
   Expected: Admin command list

7. Send /status
   Expected: Bot status, scheduler status, scheduled jobs

8. Send /loadsample (if not done)
   Expected: "Sample data loaded successfully"

9. Send /contentstats
   Expected: Quran/Hadith/Books counts

10. Send /testprayer
    Expected: Test prayer reminder in the GROUP
```

#### 7.4 Quran Test
```
11. Send /quran
    Expected: A verse with Arabic text and translation

12. Send /ayah 1:1
    Expected: Al-Fatiha verse 1

13. Send /ayah 2:255
    Expected: Ayat al-Kursi (if loaded)

14. Click "Read Tafsir" button (if available)
    Expected: Tafsir explanation
```

#### 7.5 Hadith Test
```
15. Send /hadith
    Expected: A hadith with Arabic, translation, source, grade

16. Send /randomhadith
    Expected: Random hadith
```

#### 7.6 Library Test
```
17. Send /library
    Expected: Category buttons (Aqidah, Fiqh, etc.)

18. Click any category
    Expected: List of books (or "no books" message)

19. Send /searchbook القرآن
    Expected: Search results or no results
```

#### 7.7 Challenges Test
```
20. Send /challenges
    Expected: List of worship and physical challenges

21. Click any challenge name
    Expected: Challenge details with Join button

22. Click "Join"
    Expected: Success message with daily target

23. Send /myprogress
    Expected: Your enrolled challenges with today's progress

24. Click "Log Progress" for a challenge
    Expected: Progress input buttons (+1, +5, +10, Done)

25. Click "+1" multiple times or "Done"
    Expected: Progress recorded, encouragement message

26. Send /mystats
    Expected: Overall statistics and streaks
```

#### 7.8 Admin Content Controls
```
27. Send /testquran
    Expected: Quran verse sent to GROUP

28. Send /testhadith
    Expected: Hadith sent to GROUP

29. Send /pausequran then /resumequran
    Expected: Confirmation messages

30. Send /broadcast Test message
    Expected: Message appears in GROUP
```

---

## 8. Manual Tasks Checklist

### Before First Run:
- [ ] Create Telegram bot via @BotFather
- [ ] Get bot token
- [ ] Create/choose a Telegram group
- [ ] Get group chat ID
- [ ] Get your user ID for admin access
- [ ] Add bot to group
- [ ] Make bot admin in group
- [ ] Create `.env` file with all values
- [ ] Install Python dependencies

### After First Run:
- [ ] Run `/loadsample` to load test data
- [ ] Test `/prayers` command works
- [ ] Test `/quran` shows a verse
- [ ] Test `/hadith` shows a hadith
- [ ] Verify bot posts to group (use `/testprayer`)

### For Production:
- [ ] Get real Quran data (6236 verses)
- [ ] Get real Hadith data (Bukhari, Muslim, etc.)
- [ ] Upload PDF books and record file_ids
- [ ] Set up systemd service
- [ ] Configure log rotation
- [ ] Set up monitoring/alerts

### Data You Need to Provide:
| Data Type | Where to Get | Format | Quantity |
|-----------|--------------|--------|----------|
| Quran verses | alquran.cloud API | JSON | 6236 verses |
| Quran tafsir | quran.com or books | JSON | Optional |
| Hadith | sunnah.com API | JSON | 1000+ recommended |
| Books PDFs | Islamic libraries | PDF files | Your choice |
| Book metadata | Manual entry | Database | Per book |

---

## 9. Troubleshooting

### Bot doesn't start:
```bash
# Check for syntax errors
python -m py_compile bot/main.py

# Check .env file exists and has correct format
cat .env
```

### "Unauthorized" error:
- Bot token is wrong
- Check `.env` file for typos in token

### Bot doesn't post to group:
- Bot is not in the group
- Bot is not an admin in the group
- GROUP_CHAT_ID is wrong (should be negative)

### "Chat not found" error:
- GROUP_CHAT_ID is incorrect
- Bot was removed from the group

### Prayer times are wrong:
- Check LATITUDE and LONGITUDE in `.env`
- Check TIMEZONE setting
- Try different PRAYER_METHOD

### Database errors:
```bash
# Delete and recreate database
rm data/bot.db
python -m bot.main
```

### Commands don't respond:
- Check bot is running (no errors in console)
- Check you're messaging the right bot
- Check LOG_LEVEL=DEBUG for more info

---

## 10. Production Deployment

### Step 1: Transfer Files to VPS
```bash
# On your local machine
scp -r ./islamic_telegram_bot user@your-vps-ip:/opt/
```

### Step 2: Set Up on VPS
```bash
ssh user@your-vps-ip
cd /opt/islamic_telegram_bot

# Create venv
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Create .env
nano .env
# Paste your configuration

# Test run
python -m bot.main
# If it works, Ctrl+C to stop
```

### Step 3: Create Systemd Service
```bash
sudo nano /etc/systemd/system/islamic-bot.service
```

Paste:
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
StandardOutput=append:/opt/islamic_telegram_bot/logs/bot.log
StandardError=append:/opt/islamic_telegram_bot/logs/error.log

[Install]
WantedBy=multi-user.target
```

### Step 4: Enable and Start
```bash
sudo systemctl daemon-reload
sudo systemctl enable islamic-bot
sudo systemctl start islamic-bot
sudo systemctl status islamic-bot
```

### Step 5: Monitor
```bash
# View logs
journalctl -u islamic-bot -f

# Or
tail -f /opt/islamic_telegram_bot/logs/bot.log
```

### Step 6: Log Rotation (Optional)
```bash
sudo nano /etc/logrotate.d/islamic-bot
```

Paste:
```
/opt/islamic_telegram_bot/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
}
```

---

## Quick Start Summary

```bash
# 1. Set up environment
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows
pip install -r requirements.txt

# 2. Configure .env (edit with your values)
cp .env.example .env

# 3. Run the bot
python -m bot.main

# 4. In Telegram, send to your bot:
/loadsample    # Load test data (admin only)
/start         # Test welcome
/prayers       # Test prayer times
/quran         # Test Quran
/challenges    # Test challenges
```

---

## Need Help?

If something doesn't work:
1. Check the logs in `logs/bot.log`
2. Run with `LOG_LEVEL=DEBUG` in `.env`
3. Verify all `.env` values are correct
4. Make sure bot is admin in the group

---

بالتوفيق! Good luck!
