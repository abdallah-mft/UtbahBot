# Utbah Bot (عتبة) - Command Reference

## Prayer Commands
| Command | Description (EN) | الوصف (AR) |
|---------|------------------|------------|
| `/start` | Start the bot and show welcome message | بدء البوت وعرض رسالة الترحيب |
| `/help` | Show all available commands | عرض جميع الأوامر المتاحة |
| `/prayers` | View all prayer times for today | عرض مواقيت الصلاة اليوم |
| `/nextprayer` | View the next upcoming prayer | عرض الصلاة القادمة |
| `/setlocation` | Set your city for accurate prayer times | تعيين موقعك لمواقيت دقيقة |
| `/notifications` | Manage notification preferences | إدارة تفضيلات الإشعارات |
| `/mysettings` | View your current settings | عرض إعداداتك الحالية |

## Quran Commands
| Command | Description (EN) | الوصف (AR) |
|---------|------------------|------------|
| `/quran` | Get verse of the day (auto-cycles) | آية اليوم (تتغير تلقائياً) |
| `/randomayah` | Get a random Quran verse | آية عشوائية |
| `/ayah [surah:verse]` | Look up specific verse (e.g., `/ayah 2:255`) | البحث عن آية محددة |
| `/surah [number/name]` | Look up surah by number or name | البحث عن سورة بالرقم أو الاسم |
| `/searchquran [keyword]` | Search Quran by keyword | البحث في القرآن بكلمة |
| `/favorite [surah:verse]` | Add verse to favorites (e.g., `/favorite 2:255`) | إضافة آية للمفضلة |
| `/myfavorites` | View your saved favorite verses | عرض آياتي المفضلة |

## Hadith Commands
| Command | Description (EN) | الوصف (AR) |
|---------|------------------|------------|
| `/hadith` | Get hadith of the day | حديث اليوم |
| `/randomhadith` | Get a random hadith | حديث عشوائي |

## Library Commands
| Command | Description (EN) | الوصف (AR) |
|---------|------------------|------------|
| `/library` | Browse Islamic books by category | تصفح الكتب الإسلامية |
| `/searchbook [keyword]` | Search for a book | البحث عن كتاب |

## Challenge Commands
| Command | Description (EN) | الوصف (AR) |
|---------|------------------|------------|
| `/challenges` | View available challenges | عرض التحديات المتاحة |
| `/myprogress` | Track your daily progress | تتبع تقدمك اليومي |
| `/mystats` | View your statistics | عرض إحصائياتك |
| `/feedback [message]` | Send feedback to admins | إرسال ملاحظات للإدارة |

## Settings Commands
| Command | Description (EN) | الوصف (AR) |
|---------|------------------|------------|
| `/lang` | Change language (Arabic/English) | تغيير اللغة |
| `/setlocation` | Set your city and country | تعيين المدينة والبلد |
| `/notifications` | Toggle notification types | تشغيل/إيقاف الإشعارات |
| `/mysettings` | View all your settings | عرض جميع إعداداتك |

---

## Admin Commands (Admin Only)

### General
| Command | Description |
|---------|-------------|
| `/admin` | Show admin help |
| `/status` | Bot and scheduler status |
| `/getconfig` | View current configuration |

### Prayer Management
| Command | Description |
|---------|-------------|
| `/testprayer [HH:MM] [prayer]` | Send test prayer reminder (e.g., `/testprayer 15:30 Asr`) |
| `/recalculate` | Recalculate prayer times |
| `/pauseprayers` | Pause prayer reminders |
| `/resumeprayers` | Resume prayer reminders |

### Content Management
| Command | Description |
|---------|-------------|
| `/testquran [HH:MM]` | Send test Quran verse (e.g., `/testquran 10:00`) |
| `/testhadith [HH:MM]` | Send test Hadith |
| `/testadhkar [morning/evening] [HH:MM]` | Send test Adhkar (e.g., `/testadhkar evening 16:30`) |
| `/pausequran` | Pause Quran posting |
| `/resumequran` | Resume Quran posting |
| `/pausehadith` | Pause Hadith posting |
| `/resumehadith` | Resume Hadith posting |
| `/loadsample` | Load sample data |
| `/contentstats` | View content statistics |

### Library Management
| Command | Description |
|---------|-------------|
| `/uploadbook` | Start book upload process |
| `/savebook` | Save book metadata (reply to a PDF) |
| `/managebooks` | Delete books from library |

### Communication
| Command | Description |
|---------|-------------|
| `/broadcast [message]` | Send message to all users and groups |

---

## Auto Features (Scheduled Posts)

| Feature | Time | Description |
|---------|------|-------------|
| Prayer Reminders | At prayer times | Automatic reminders for Fajr, Dhuhr, Asr, Maghrib, Isha |
| Daily Quran Verse | 08:00 AM | Posts verse of the day to group |
| Daily Hadith | 08:00 PM | Posts hadith of the day to group |
| Morning Adhkar | 06:30 AM | Posts morning remembrance |
| Evening Adhkar | 04:30 PM | Posts evening remembrance |
| Jumuah Reminder | Friday 11:00 AM | Special Jumuah prayer reminder |

---

## Inline Buttons

When viewing a Quran verse, these buttons appear:
- **Tafsir** - View tafsir for the verse (Ibn Kathir, Tabari, Qurtubi, Baghawi)
- **Add to Favorites** - Save verse to your favorites
- **Remove from Favorites** - Remove from favorites
- **Another Verse** - Get a random verse
