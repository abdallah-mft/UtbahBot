
# Islamic Telegram Automation Bot — Full Technical Specification

## 1. Project Overview

### Project Name
Islamic Telegram Community Automation Bot (Algeria)

### Purpose
A Telegram bot designed to automate religious reminders, authentic Islamic content delivery, digital library access, and optional habit/challenge tracking for a private Algerian Muslim community group in telegram .

### Core Principles
- Accuracy in prayer times (astronomical correctness)
- Authenticity of Islamic sources
- Respectful, non-spammy communication
- Privacy-first user tracking
- Gradual feature rollout (tadarruj)

---

## 2. Target Platform

- Platform: Telegram
- Interaction Type:
  - Group messages (announcements, reminders)
  - Private chat with bot (tracking, downloads, settings)

---

## 3. Technology Stack

### Language
- Python 

### Telegram Framework
- aiogram (async) https://docs.aiogram.dev/en/latest/index.html#simple-usage

### Scheduling
- APScheduler

### Database
- SQLite (initial)
- PostgreSQL (optional upgrade)

### Hosting
- Linux VPS
- Systemd service
- Always-on execution required

---

## 4. System Architecture

### Components
1. Telegram Group
   - Human discussion
   - Bot posts announcements only

2. Telegram Bot
   - Handles all logic
   - Admin in group
   - Listens to commands, buttons, schedules

3. Backend Service
   - Runs continuously
   - Manages API calls and datasets

4. Database
   - Stores configuration, content, user progress

---

## 5. Directory Structure

islamic_telegram_bot/
├── bot/
│   ├── main.py              # Entry point
│   ├── config.py            # Configuration loader
│   ├── dispatcher.py        # Bot dispatcher setup
│   ├── handlers/
│   │   ├── admin.py         # Admin commands
│   │   ├── prayers.py       # Prayer commands
│   │   ├── quran.py         # Quran commands
│   │   ├── hadith.py        # Hadith commands
│   │   ├── library.py       # Library commands
│   │   ├── challenges.py    # Challenge commands
│   │   └── settings.py      # User settings
│   ├── services/
│   │   ├── aladhan_api.py   # Prayer times API
│   │   ├── scheduler_enhanced.py # APScheduler service
│   │   └── content_loader.py # Data import service
│   ├── database/
│   │   ├── db.py            # Database connection
│   │   └── models.py        # Database models
│   └── utils/
│       ├── formatting.py    # Message formatting
│       ├── localization.py  # Bilingual messages
│       ├── timezone.py      # Timezone utilities
│       └── validation.py    # Input validation
├── data/
│   ├── quran/
│   ├── hadith/
│   └── books/
├── scripts/
├── logs/
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── start.sh
└── README.md



---

## 6. Configuration Requirements

### Environment Variables
- TELEGRAM_BOT_TOKEN
- ADMIN_IDS (comma-separated)
- TIMEZONE=Africa/Algiers
- PRAYER_METHOD (configurable)
- DATABASE_URL

---

## 7. Prayer Time Module (Critical)

### Functional Requirements
- Daily prayer time calculation
- Algeria-based timezone
- Method configurable
- No hardcoded times

### Execution Rules
- Recalculate at 00:05 local time daily
- Store times for the day
- Schedule reminders for:
  - Fajr
  - Dhuhr
  - Asr
  - Maghrib
  - Isha

### Message Format
- Prayer name
- Time
- Short respectful reminder
- No emojis by default

---

## 8. Qur’an Content Module

### Data Sources
- CSV/JSON datasets
- Arabic text
- English translation
- Optional tafsir

### Storage
- Separate tables for:
  - Ayah text
  - Translation
  - Tafsir

### Delivery Rules
- Maximum 1 ayah per day
- Fixed scheduled time
- Optional inline button:
  - “Read Tafsir”

---

## 9. Hadith Module

### Data Sources
- JSON datasets

### Validation Rules
- Only Sahih or Hasan hadith
- Must include:
  - Arabic text
  - English translation
  - Source
  - Grade

### Delivery Rules
- Max 1 hadith per day
- Evening preferred
- No random spam posting

---

## 10. Tafsir Module

### Behavior
- Not auto-posted
- Retrieved on-demand
- Linked to ayah ID

### Output
- Short tafsir excerpt
- Source attribution

---

## 11. Digital Islamic Library

### Book Metadata
- Title
- Author
- Category
- Language
- Telegram File ID

### Categories
- Aqidah
- Fiqh
- Hadith
- Seerah
- Tafsir
- General

### User Flow
- Button-based navigation
- Category → Book → Download
- No free-text commands required

---

## 12. Challenge & Tracking Module

### Principles
- Opt-in only
- Private tracking
- No public leaderboards by default

### Supported Challenges
- Physical (e.g., push-ups)
- Worship (Qur’an pages, adhkar)

### Data Model
- user_id
- challenge_id
- date
- target
- completed_value

### Interaction
- Button: “Completed”
- Private confirmation
- Encouragement message

---

## 13. Admin Controls

### Admin Permissions
- Enable/disable modules
- Change prayer calculation method
- Pause all content
- Reset challenges
- Force content post

### Admin Commands
- Restricted to ADMIN_IDS
- Not visible to normal users

---

## 14. Scheduling Rules

### Fixed Schedules
- Prayer calculation: daily
- Qur’an post: daily
- Hadith post: daily or configurable

### Scheduler Behavior
- Persistent across restarts
- Rebuild schedule on startup

---

## 15. Database Schema (High-Level)

### Tables
- users
- prayer_times
- quran_ayahs
- tafsir
- hadith
- books
- challenges
- user_challenge_progress
- settings

---

## 16. Logging & Error Handling

### Logging
- Log all scheduled jobs
- Log API failures
- Log admin actions

### Failure Behavior
- Prayer reminders must retry
- Content posting can skip if dataset empty
- Bot must not crash on bad data

---

## 17. Security & Privacy

- No public user data exposure
- User progress private
- No tracking without explicit opt-in
- Admin actions logged

---

## 18. Development Phases

### Phase 1
- Bot setup
- Prayer reminders only

### Phase 2
- Qur’an and Hadith delivery

### Phase 3
- Digital library

### Phase 4
- Challenges and tracking

---

## 19. Non-Goals

- No ads
- No monetization
- No political content
- No debates moderation logic

---

## 20. Deliverables

- Fully functional Telegram bot
- Configurable without code edits
- Ready for VPS deployment
- Dataset-driven content

---
